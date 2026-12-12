import logging
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.triage import compute_pews_score
from app.models.cds_report import CDSReport
from app.models.consultation import Consultation
from app.models.multimodal_analysis import MultimodalAnalysis
from app.models.patient import Patient
from app.schemas.cds_schema import CDSEvaluateRequest
from app.schemas.pews_schema import PEWSCalculationRequest
from app.services.ontology_service import ontology_service
from app.services.rag_service import rag_service

logger = logging.getLogger(__name__)

# Serbest klinik metinden Neo4j Symptom düğümlerine eşleme için pediatrik anahtar kelime haritası
SYMPTOM_KEYWORD_MAP: List[Tuple[str, str]] = [
    ("havlar", "havlar"),
    ("barking", "havlar"),
    ("stridor", "stridor"),
    ("ses kısıklığı", "ses kısıklığı"),
    ("hışıltı", "hışıltı"),
    ("hırıltı", "hışıltı"),
    ("wheezing", "hışıltı"),
    ("takipne", "takipne"),
    ("hızlı solunum", "takipne"),
    ("nefes darlığı", "takipne"),
    ("çekilme", "çekilme"),
    ("ateş", "ateş"),
    ("öksürük", "öksürük"),
    ("nöbet", "nöbet"),
    ("konvülsiyon", "nöbet"),
    ("havale", "nöbet"),
    ("bilinç", "bilinç"),
    ("letarji", "bilinç"),
    ("ishal", "ishal"),
    ("kusma", "kusma"),
    ("kuruluk", "kuruluk"),
    ("dehidratasyon", "kuruluk"),
    ("boğaz", "boğaz"),
    ("eksüda", "eksüda"),
    ("kulak", "kulak"),
    ("burun akıntısı", "burun"),
    ("huzursuzluk", "huzursuzluk"),
]

CLINICAL_DISCLAIMER = (
    "Bu rapor kanıta dayalı pediatrik kılavuzlar (ChromaDB) ve tıbbi ontoloji (Neo4j) "
    "destekli bir Klinik Karar Destek (CDS) özetidir. Kesin tanı, tedavi ve reçete "
    "sorumluluğu muayeneyi yapan hekime aittir."
)


def _parse_allergies(raw_allergies: Optional[str]) -> List[str]:
    if not raw_allergies:
        return []
    result: List[str] = []
    for part in raw_allergies.replace(";", ",").split(","):
        cleaned = part.strip()
        if cleaned and cleaned.lower() not in {"yok", "none", "bilinmiyor", "-"}:
            result.append(cleaned)
    return result


def _triage_from_pews_score(score: int) -> Tuple[str, str, str]:
    if score <= 2:
        return (
            "Yeşil",
            "Düşük Risk",
            "Rutin klinik izlem ve poliklinik takibi yeterli.",
        )
    if 3 <= score <= 5:
        return (
            "Sarı",
            "Orta Risk",
            "Kıdemli hekim değerlendirmesi gerekir. 30-60 dakikada bir vital bulgu takibi önerilir.",
        )
    return (
        "Kırmızı",
        "Yüksek / Kritik Risk",
        "Acil resüsitasyon/yoğun bakım konsültasyonu. Sürekli monitörizasyon ve acil müdahale.",
    )


def _extract_symptom_terms(
    chief_complaint: Optional[str],
    clinical_notes: Optional[str],
    additional_symptoms: Optional[List[str]],
    multimodal_record: Optional[MultimodalAnalysis],
) -> Tuple[str, List[str], List[str]]:
    """
    Şikayet, klinik notlar, ek semptomlar ve multimodal bulgulardan:
    - ChromaDB RAG arama metnini
    - Neo4j semptom eşleşme terimlerini
    - Multimodal öne çıkan özetleri üretir.
    """
    text_parts: List[str] = []
    if chief_complaint:
        text_parts.append(chief_complaint.strip())
    if clinical_notes:
        text_parts.append(clinical_notes.strip())
    if additional_symptoms:
        text_parts.extend(s.strip() for s in additional_symptoms if s and s.strip())

    mm_highlights: List[str] = []
    if multimodal_record:
        for audio in multimodal_record.audio_findings or []:
            profile = audio.get("acoustic_profile")
            dom_hz = (audio.get("metrics") or {}).get("dominant_frequency_hz")
            if profile == "high_pitched_tonal_respiratory":
                mm_highlights.append(
                    f"Ses ({audio.get('filename')}): Yüksek frekanslı tonal profil ({dom_hz} Hz — hışıltı/stridor açısından değerlendirilmeli)"
                )
                text_parts.append("hışıltı wheezing stridor")
            elif profile == "low_mid_cough_or_barking":
                mm_highlights.append(
                    f"Ses ({audio.get('filename')}): Düşük-orta frekanslı öksürük profili ({dom_hz} Hz — havlar tarzda öksürük olabilir)"
                )
                text_parts.append("havlar tarzda öksürük")
            elif profile and profile != "analysis_error":
                mm_highlights.append(
                    f"Ses ({audio.get('filename')}): {profile}"
                )

        for img in multimodal_record.image_findings or []:
            subtype = img.get("modality_subtype", "clinical_photo")
            if subtype == "radiology":
                rad = img.get("radiology_metrics") or {}
                op_level = rad.get("opacity_level", "low")
                op_pct = rad.get("opacity_area_percent", 0.0)
                region = rad.get("dominant_region", "akciğer alanında")
                if op_level in ("high", "moderate"):
                    mm_highlights.append(
                        f"Radyoloji ({img.get('filename')}): {region.capitalize()} opasite artışı saptandı (opasite %{op_pct})"
                    )
                    text_parts.append("pnömoni infiltrasyon opasite akciğer röntgeni öksürük takipne")
                else:
                    mm_highlights.append(
                        f"Radyoloji ({img.get('filename')}): Belirgin fokal opasite saptanmadı (opasite %{op_pct})"
                    )
                continue

            level = img.get("erythema_level")
            area = (img.get("metrics") or {}).get("erythema_area_percent")
            if level in ("high", "moderate"):
                mm_highlights.append(
                    f"Görsel ({img.get('filename')}): {level.upper()} eritem/kızarıklık (alan %{area})"
                )
                text_parts.append("eritem kızarıklık döküntü faringeal hiperemi")
            elif level and level != "error":
                mm_highlights.append(
                    f"Görsel ({img.get('filename')}): Düşük eritem profili (alan %{area})"
                )

    combined_query = " ".join(text_parts).strip() or "pediatrik genel klinik değerlendirme"
    combined_lower = combined_query.lower()

    neo4j_terms: List[str] = []
    for keyword, mapped_term in SYMPTOM_KEYWORD_MAP:
        if keyword in combined_lower and mapped_term not in neo4j_terms:
            neo4j_terms.append(mapped_term)

    if additional_symptoms:
        for s in additional_symptoms:
            cleaned = s.strip().lower()
            if cleaned and cleaned not in neo4j_terms:
                neo4j_terms.append(cleaned)

    return combined_query, neo4j_terms, mm_highlights


def _build_soap_note(
    patient: Patient,
    consultation: Consultation,
    req: CDSEvaluateRequest,
    known_allergies: List[str],
    pews_score: int,
    triage_color: str,
    clinical_risk: str,
    action_rec: str,
    mm_highlights: List[str],
    differentials: List[Dict[str, Any]],
    dosage_recommendations: List[Dict[str, Any]],
    guideline_refs: List[Dict[str, Any]],
    red_flags: List[Dict[str, str]],
) -> Dict[str, str]:
    """Klinik Karar Destek verilerinden yapılandırılmış SOAP epikriz notu üretir."""
    age_years, rem_months = divmod(patient.age_months, 12)
    age_str = f"{age_years} yaş {rem_months} ay ({patient.age_months} ay)" if age_years > 0 else f"{patient.age_months} ay"
    weight_str = f"{patient.weight_kg} kg" if patient.weight_kg is not None else "Belirtilmemiş"
    allergy_str = ", ".join(known_allergies) if known_allergies else "Bilinen alerji yok"

    # S (Subjective)
    s_parts = [
        f"Hasta: {patient.first_name} {patient.last_name} ({age_str}, {patient.gender}, {weight_str}).",
        f"Ana Şikayet: {consultation.chief_complaint or 'Belirtilmemiş'}.",
    ]
    if req.additional_symptoms:
        s_parts.append(f"Ek Semptomlar: {', '.join(req.additional_symptoms)}.")
    if consultation.clinical_notes:
        s_parts.append(f"Klinik Öykü / Muayene Notu: {consultation.clinical_notes}.")
    s_parts.append(f"Bilinen Alerjiler: {allergy_str}.")
    subjective = " ".join(s_parts)

    # O (Objective)
    o_parts = [f"PEWS Skoru: {pews_score} — Triyaj: {triage_color} ({clinical_risk})."]
    if req.vitals:
        v = req.vitals
        o_parts.append(
            f"Vital Bulgular: Nabız {v.heart_rate}/dk, Solunum {v.respiratory_rate}/dk "
            f"(efor: {v.respiratory_effort}), SpO2 %{v.oxygen_saturation}, "
            f"Kapiller Dolum {v.capillary_refill_seconds} sn, Davranış: {v.behavior}, "
            f"O2 Desteği: {'Evet' if v.requires_oxygen else 'Hayır'}."
        )
    if mm_highlights:
        o_parts.append("Çok Modlu Bulgular: " + " | ".join(mm_highlights) + ".")
    else:
        o_parts.append("Çok Modlu Bulgular: Kayıtlı ses/görsel analizi yok.")
    objective = " ".join(o_parts)

    # A (Assessment)
    if differentials:
        diff_lines = [
            f"{idx + 1}. {d['disease_name']}"
            + (f" ({d['icd10']})" if d.get("icd10") else "")
            + f" [Güven: %{int(round(d['confidence_score'] * 100))}]"
            for idx, d in enumerate(differentials)
        ]
        a_parts = ["Öne Çıkan Ayırıcı Tanılar: " + "; ".join(diff_lines) + "."]
    else:
        a_parts = ["Öne Çıkan Ayırıcı Tanılar: Mevcut bulgularla spesifik ontoloji eşleşmesi oluşmadı."]

    critical_flags = [rf for rf in red_flags if rf.get("severity") in ("CRITICAL", "HIGH")]
    if critical_flags:
        flag_titles = "; ".join(f"[{rf['severity']}] {rf['title']}" for rf in critical_flags[:5])
        a_parts.append(f"Kırmızı Bayrak Uyarıları: {flag_titles}.")
    else:
        a_parts.append("Kırmızı Bayrak Uyarıları: Kritik uyarı saptanmadı.")
    assessment = " ".join(a_parts)

    # P (Plan)
    p_parts = [f"Triyaj Aksiyonu: {action_rec}"]
    safe_meds: List[str] = []
    contra_meds: List[str] = []

    for d_rec in dosage_recommendations:
        d_name = d_rec.get("disease_name", "")
        for tr in d_rec.get("recommended_treatments") or []:
            dos = tr.get("dosage") or {}
            if dos.get("calculation_type") == "fixed":
                dose_txt = dos.get("fixed_instruction") or "Sabit doz"
            else:
                unit = dos.get("unit", "mg")
                d_min, d_max = dos.get("daily_dose_min"), dos.get("daily_dose_max")
                s_min, s_max = dos.get("single_dose_min"), dos.get("single_dose_max")
                freq = dos.get("doses_per_day", 1)
                daily_str = f"{d_min:g}-{d_max:g} {unit}/gün" if d_min != d_max else f"{d_min:g} {unit}/gün"
                single_str = f"{s_min:g}-{s_max:g} {unit}/doz" if s_min != s_max else f"{s_min:g} {unit}/doz"
                dose_txt = f"{daily_str} ({freq}x {single_str})"
            safe_meds.append(f"{tr['drug_name']} ({d_name}): {dose_txt} [{tr.get('route', '')}]")

        for ctr in d_rec.get("contraindicated_treatments") or []:
            reasons = ", ".join(a.get("title", "") for a in (ctr.get("contraindication_alerts") or []))
            contra_meds.append(f"{ctr['drug_name']} ({reasons})")

    if safe_meds:
        p_parts.append("Kilo/Yaş Bazlı Güvenli Dozaj Önerileri: " + "; ".join(safe_meds[:6]) + ".")
    if contra_meds:
        p_parts.append("KAÇINILMASI GEREKEN (Kontrendike) Etken Maddeler: " + "; ".join(contra_meds) + ".")

    unique_sources: List[str] = []
    for g in guideline_refs:
        src = g.get("source")
        if src and src not in unique_sources:
            unique_sources.append(src)
    if unique_sources:
        p_parts.append(f"Kılavuz Kaynakları: {', '.join(unique_sources)}.")

    plan = " ".join(p_parts)

    soap_plain_text = (
        f"=== PEDİATRİK KLİNİK KARAR DESTEK — SOAP EPİKRİZ NOTU ===\n"
        f"S (Subjective / Öykü):\n{subjective}\n\n"
        f"O (Objective / Bulgular):\n{objective}\n\n"
        f"A (Assessment / Değerlendirme):\n{assessment}\n\n"
        f"P (Plan / Tedavi ve İzlem):\n{plan}\n"
    )

    return {
        "subjective": subjective,
        "objective": objective,
        "assessment": assessment,
        "plan": plan,
        "soap_plain_text": soap_plain_text,
    }


class ClinicalDecisionSupportEngine:
    """
    5 veri kaynağını (PostgreSQL, PEWS Triyaj, Multimodal Analiz, ChromaDB RAG, Neo4j Ontoloji)
    tek bir deterministik + hibrit RAG karar hattında birleştiren sentez motoru.
    """

    async def evaluate_consultation(
        self,
        consultation_id: int,
        db: AsyncSession,
        payload: Optional[CDSEvaluateRequest] = None,
    ) -> Optional[Dict[str, Any]]:
        req = payload or CDSEvaluateRequest()

        # 1. PostgreSQL: Konsültasyon, Hasta ve en son Multimodal Analiz kaydını çek
        c_res = await db.execute(select(Consultation).where(Consultation.id == consultation_id))
        consultation = c_res.scalar_one_or_none()
        if not consultation:
            return None

        p_res = await db.execute(select(Patient).where(Patient.id == consultation.patient_id))
        patient = p_res.scalar_one_or_none()
        if not patient:
            return None

        mm_res = await db.execute(
            select(MultimodalAnalysis)
            .where(MultimodalAnalysis.consultation_id == consultation_id)
            .order_by(MultimodalAnalysis.created_at.desc())
            .limit(1)
        )
        multimodal_record = mm_res.scalar_one_or_none()

        known_allergies = _parse_allergies(patient.known_allergies)

        # 2. PEWS Triyaj Değerlendirmesi
        computed_from_live_vitals = False
        if req.vitals is not None:
            pews_req = PEWSCalculationRequest(
                patient_id=patient.id,
                heart_rate=req.vitals.heart_rate,
                respiratory_rate=req.vitals.respiratory_rate,
                respiratory_effort=req.vitals.respiratory_effort,
                capillary_refill_seconds=req.vitals.capillary_refill_seconds,
                behavior=req.vitals.behavior,
                oxygen_saturation=req.vitals.oxygen_saturation,
                requires_oxygen=req.vitals.requires_oxygen,
            )
            pews_score = compute_pews_score(patient.age_months, pews_req)
            triage_color, clinical_risk, action_rec = _triage_from_pews_score(pews_score)
            consultation.pews_score = pews_score
            consultation.triage_color = triage_color
            computed_from_live_vitals = True
        else:
            pews_score = consultation.pews_score if consultation.pews_score is not None else 0
            triage_color, clinical_risk, action_rec = _triage_from_pews_score(pews_score)

        # 3. Klinik Sorgu & Multimodal Özellik Birleştirme
        rag_query, symptom_terms, mm_highlights = _extract_symptom_terms(
            chief_complaint=consultation.chief_complaint,
            clinical_notes=consultation.clinical_notes,
            additional_symptoms=req.additional_symptoms,
            multimodal_record=multimodal_record,
        )

        # 4. ChromaDB RAG Kılavuz Araması
        guideline_refs: List[Dict[str, Any]] = []
        try:
            guideline_refs = await rag_service.search_guidelines(
                query=rag_query,
                top_k=req.top_k_guidelines,
            )
        except Exception as exc:
            logger.warning("CDS ChromaDB RAG araması başarısız: %s", exc)

        # 5. Neo4j Ontoloji Semptom Eşleştirme & Hibrit Ayırıcı Tanı Sentezi
        neo4j_matches: List[Dict[str, Any]] = []
        neo4j_available = True
        try:
            if symptom_terms:
                neo4j_matches = await ontology_service.match_diseases_by_symptoms(
                    symptoms=symptom_terms,
                    limit=max(req.max_differentials, 5),
                )
        except Exception as exc:
            neo4j_available = False
            logger.warning("CDS Neo4j semptom eşleştirmesi başarısız: %s", exc)

        candidates: Dict[str, Dict[str, Any]] = {}

        # Neo4j adaylarını ekle (en yüksek semptom skoruna göre normalize ederek sıralama farkını koru)
        max_neo_score = max((float(m.get("match_score") or 0.0) for m in neo4j_matches), default=0.0)
        denom_neo = max(max_neo_score, 2.5)
        for m in neo4j_matches:
            did = m["disease_id"]
            norm_neo = min(1.0, float(m.get("match_score") or 0.0) / denom_neo)
            candidates[did] = {
                "disease_id": did,
                "disease_name": m["disease_name"],
                "icd10": m.get("icd10"),
                "urgency": m.get("urgency"),
                "age_group": m.get("age_group"),
                "neo4j_score": norm_neo,
                "rag_score": 0.0,
                "matched_symptoms": list(m.get("matched_symptoms") or []),
                "supporting_sources": ["Neo4j Pediatrik Ontoloji"],
            }

        # ChromaDB kılavuz adaylarını birleştir
        for g in guideline_refs:
            did = g.get("disease_id")
            if not did:
                continue
            rel = float(g.get("relevance_score") or 0.0)
            src = g.get("source")
            if did not in candidates:
                candidates[did] = {
                    "disease_id": did,
                    "disease_name": g.get("disease_name") or did,
                    "icd10": None,
                    "urgency": None,
                    "age_group": g.get("age_group"),
                    "neo4j_score": 0.0,
                    "rag_score": rel,
                    "matched_symptoms": [],
                    "supporting_sources": [src] if src else ["ChromaDB Kılavuz"],
                }
            else:
                candidates[did]["rag_score"] = max(candidates[did]["rag_score"], rel)
                if src and src not in candidates[did]["supporting_sources"]:
                    candidates[did]["supporting_sources"].append(src)

        differentials: List[Dict[str, Any]] = []
        for item in candidates.values():
            # Hibrit güven skoru: her iki kaynak da destekliyorsa ağırlıklı ortalama
            if item["neo4j_score"] > 0 and item["rag_score"] > 0:
                conf = 0.6 * item["neo4j_score"] + 0.4 * item["rag_score"]
            else:
                conf = max(item["neo4j_score"] * 0.85, item["rag_score"] * 0.80)
            differentials.append(
                {
                    "disease_id": item["disease_id"],
                    "disease_name": item["disease_name"],
                    "icd10": item["icd10"],
                    "urgency": item["urgency"],
                    "age_group": item["age_group"],
                    "confidence_score": round(min(1.0, conf), 3),
                    "matched_symptoms": item["matched_symptoms"],
                    "supporting_sources": item["supporting_sources"],
                }
            )

        differentials.sort(key=lambda x: x["confidence_score"], reverse=True)
        top_differentials = differentials[: req.max_differentials]

        # 6. Neo4j Kilo/Yaş Bazlı Güvenli İlaç Dozajı ve Kontrendikasyon Filtreleme
        dosage_recommendations: List[Dict[str, Any]] = []
        red_flags: List[Dict[str, str]] = []

        if patient.weight_kg is None:
            red_flags.append(
                {
                    "severity": "WARNING",
                    "category": "DATA_MISSING",
                    "title": "Hasta Kilosu Eksik (weight_kg)",
                    "detail": (
                        "Hasta kaydında kilo bilgisi bulunmadığı için mg/kg/gün bazlı pediatrik "
                        "ilaç dozajı hesaplanamadı. Reçete öncesi güncel tartı girilmelidir."
                    ),
                }
            )
        elif neo4j_available:
            for diff in top_differentials:
                try:
                    dosage_res = await ontology_service.calculate_safe_dosage(
                        disease=diff["disease_id"],
                        weight_kg=patient.weight_kg,
                        age_months=patient.age_months,
                        known_allergies=known_allergies,
                    )
                    if dosage_res:
                        # ICD-10 / urgency bilgisi eksikse Neo4j'den tamamla
                        if not diff.get("icd10"):
                            diff["icd10"] = dosage_res.get("icd10")
                        if not diff.get("urgency"):
                            diff["urgency"] = dosage_res.get("urgency")
                        dosage_recommendations.append(dosage_res)

                        # Kontrendike ilaç uyarılarını kırmızı bayraklara ekle
                        for contra_drug in dosage_res.get("contraindicated_treatments") or []:
                            for alert in contra_drug.get("contraindication_alerts") or []:
                                red_flags.append(
                                    {
                                        "severity": alert.get("severity", "CRITICAL"),
                                        "category": "CONTRAINDICATION",
                                        "title": f"{contra_drug['drug_name']} Kontrendike ({dosage_res['disease_name']})",
                                        "detail": f"{alert['title']}: {alert['reason']}",
                                    }
                                )
                except Exception as exc:
                    logger.warning("Dozaj hesabı başarısız (%s): %s", diff["disease_id"], exc)

        # 7. Kırmızı Bayrak (Red Flag) Kuralları
        if triage_color == "Kırmızı":
            red_flags.insert(
                0,
                {
                    "severity": "CRITICAL",
                    "category": "TRIAGE",
                    "title": f"KRİTİK TRİYAJ (PEWS: {pews_score} — Kırmızı Kod)",
                    "detail": action_rec,
                },
            )
        elif triage_color == "Sarı":
            red_flags.insert(
                0,
                {
                    "severity": "HIGH",
                    "category": "TRIAGE",
                    "title": f"ORTA RİSK TRİYAJ (PEWS: {pews_score} — Sarı Kod)",
                    "detail": action_rec,
                },
            )

        if req.vitals and (
            req.vitals.requires_oxygen
            or (req.vitals.oxygen_saturation is not None and req.vitals.oxygen_saturation < 92)
        ):
            red_flags.insert(
                0,
                {
                    "severity": "CRITICAL",
                    "category": "HYPOXIA",
                    "title": f"Hipoksi / Oksijen İhtiyacı (SpO2: %{req.vitals.oxygen_saturation})",
                    "detail": "SpO2 < %92 veya oksijen desteği gereksinimi acil solunum stabilizasyonu ve yakın monitörizasyon gerektirir.",
                },
            )

        if patient.age_months < 3 and "ateş" in rag_query.lower():
            red_flags.insert(
                0,
                {
                    "severity": "CRITICAL",
                    "category": "AGE_SEPSIS_RISK",
                    "title": f"3 Aydan Küçük Ateşli Bebek ({patient.age_months} ay)",
                    "detail": "3 aydan küçük bebeklerde ateş ciddi bakteriyel enfeksiyon/sepsis açısından yüksek risklidir; acil pediatri değerlendirmesi gerekir.",
                },
            )

        for g in guideline_refs:
            if g.get("section") == "red_flags":
                red_flags.append(
                    {
                        "severity": "HIGH",
                        "category": "GUIDELINE",
                        "title": f"Kılavuz Kırmızı Bayrak — {g.get('disease_name')} ({g.get('source')})",
                        "detail": g.get("content", ""),
                    }
                )

        # 8. SOAP Epikriz Notu ve Yapılandırılmış Karar Raporu Oluşturma
        soap_note = _build_soap_note(
            patient=patient,
            consultation=consultation,
            req=req,
            known_allergies=known_allergies,
            pews_score=pews_score,
            triage_color=triage_color,
            clinical_risk=clinical_risk,
            action_rec=action_rec,
            mm_highlights=mm_highlights,
            differentials=top_differentials,
            dosage_recommendations=dosage_recommendations,
            guideline_refs=guideline_refs,
            red_flags=red_flags,
        )

        report_payload: Dict[str, Any] = {
            "patient_summary": {
                "patient_id": patient.id,
                "full_name": f"{patient.first_name} {patient.last_name}",
                "age_months": patient.age_months,
                "gender": patient.gender,
                "weight_kg": patient.weight_kg,
                "height_cm": patient.height_cm,
                "known_allergies": known_allergies,
                "chronic_conditions": patient.chronic_conditions,
            },
            "triage_summary": {
                "pews_score": pews_score,
                "triage_color": triage_color,
                "clinical_risk": clinical_risk,
                "action_recommendation": action_rec,
                "computed_from_live_vitals": computed_from_live_vitals,
            },
            "multimodal_summary": {
                "available": multimodal_record is not None,
                "analysis_id": multimodal_record.id if multimodal_record else None,
                "audio_files_count": multimodal_record.audio_files_count if multimodal_record else 0,
                "image_files_count": multimodal_record.image_files_count if multimodal_record else 0,
                "highlights": mm_highlights,
                "clinical_summary": (multimodal_record.clinical_summary or "")
                if multimodal_record
                else "Bu konsültasyon için kaydedilmiş ses/görsel analizi bulunmuyor.",
            },
            "differential_diagnoses": top_differentials,
            "guideline_references": guideline_refs,
            "dosage_recommendations": dosage_recommendations,
            "red_flags": red_flags,
            "soap_note": soap_note,
            "disclaimer": CLINICAL_DISCLAIMER,
        }

        cds_record = CDSReport(
            consultation_id=consultation.id,
            patient_id=patient.id,
            pews_score=pews_score,
            triage_color=triage_color,
            clinical_risk=clinical_risk,
            report_payload=report_payload,
        )
        db.add(cds_record)
        await db.commit()
        await db.refresh(cds_record)

        return {
            "report_id": cds_record.id,
            "consultation_id": consultation.id,
            **report_payload,
            "created_at": cds_record.created_at,
        }


cds_engine = ClinicalDecisionSupportEngine()
