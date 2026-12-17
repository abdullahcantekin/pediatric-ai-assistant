from typing import Any, Dict, List, Optional, Tuple

# WHO / Neyzi Türk Çocukları Referans Ağırlık (kg) ve Boy (cm) Tabloları
# Format: age_months: (p3, p15, p50, p85, p97)
WEIGHT_REF_MALE: Dict[int, Tuple[float, float, float, float, float]] = {
    0: (2.5, 2.9, 3.3, 3.9, 4.3),
    3: (5.1, 5.7, 6.4, 7.2, 7.9),
    6: (6.4, 7.1, 7.9, 8.8, 9.7),
    9: (7.2, 8.0, 8.9, 9.9, 10.9),
    12: (7.8, 8.6, 9.6, 10.8, 11.8),
    18: (8.9, 9.8, 10.9, 12.2, 13.5),
    24: (9.8, 10.8, 12.2, 13.6, 15.1),
    36: (11.4, 12.7, 14.3, 16.2, 18.0),
    48: (12.9, 14.4, 16.3, 18.6, 20.9),
    60: (14.3, 16.0, 18.3, 21.0, 23.8),
    84: (17.7, 20.0, 22.9, 26.8, 31.2),
    120: (23.5, 27.0, 31.4, 37.5, 44.5),
    156: (32.0, 37.5, 45.0, 54.5, 65.0),
    192: (46.0, 53.0, 61.5, 72.0, 83.0),
    216: (52.0, 59.0, 67.5, 78.0, 89.0),
}

WEIGHT_REF_FEMALE: Dict[int, Tuple[float, float, float, float, float]] = {
    0: (2.4, 2.8, 3.2, 3.7, 4.2),
    3: (4.6, 5.2, 5.8, 6.6, 7.4),
    6: (5.8, 6.5, 7.3, 8.2, 9.2),
    9: (6.6, 7.3, 8.2, 9.3, 10.4),
    12: (7.1, 7.9, 8.9, 10.1, 11.3),
    18: (8.2, 9.1, 10.2, 11.6, 13.0),
    24: (9.2, 10.2, 11.5, 13.0, 14.6),
    36: (11.0, 12.2, 13.9, 15.8, 17.8),
    48: (12.5, 14.0, 16.1, 18.5, 21.1),
    60: (14.0, 15.8, 18.2, 21.2, 24.4),
    84: (17.2, 19.6, 22.4, 26.5, 31.0),
    120: (23.0, 26.8, 31.9, 38.5, 46.0),
    156: (34.0, 39.5, 46.5, 56.0, 66.0),
    192: (43.0, 48.0, 54.5, 63.0, 72.0),
    216: (45.0, 50.0, 56.5, 65.0, 74.0),
}

HEIGHT_REF_MALE: Dict[int, Tuple[float, float, float, float, float]] = {
    0: (46.3, 48.0, 49.9, 51.8, 53.4),
    3: (57.6, 59.4, 61.4, 63.5, 65.3),
    6: (63.6, 65.5, 67.6, 69.8, 71.6),
    9: (68.0, 69.9, 72.0, 74.2, 76.2),
    12: (71.3, 73.4, 75.7, 78.1, 80.2),
    18: (77.2, 79.6, 82.3, 85.0, 87.3),
    24: (82.1, 84.8, 87.8, 90.9, 93.6),
    36: (89.1, 92.4, 96.1, 99.8, 103.1),
    48: (95.4, 99.1, 103.3, 107.5, 111.2),
    60: (101.2, 105.3, 110.0, 114.6, 118.7),
    84: (112.0, 116.8, 121.8, 127.0, 131.6),
    120: (127.0, 132.5, 138.4, 144.5, 150.0),
    156: (143.0, 149.5, 156.5, 164.0, 170.5),
    192: (161.0, 167.0, 173.5, 180.0, 185.5),
    216: (164.0, 170.0, 176.0, 182.5, 188.0),
}

HEIGHT_REF_FEMALE: Dict[int, Tuple[float, float, float, float, float]] = {
    0: (45.6, 47.2, 49.1, 51.1, 52.7),
    3: (55.8, 57.7, 59.8, 61.9, 63.8),
    6: (61.5, 63.5, 65.7, 68.0, 70.0),
    9: (65.6, 67.7, 70.1, 72.6, 74.7),
    12: (69.2, 71.4, 74.0, 76.6, 78.9),
    18: (75.2, 77.8, 80.7, 83.6, 86.2),
    24: (80.3, 83.2, 86.4, 89.6, 92.5),
    36: (87.9, 91.2, 95.1, 98.9, 102.2),
    48: (94.6, 98.4, 102.7, 107.0, 110.8),
    60: (100.5, 104.7, 109.4, 114.2, 118.4),
    84: (111.2, 115.8, 120.8, 126.0, 130.6),
    120: (126.5, 132.0, 138.6, 145.0, 150.5),
    156: (145.0, 151.0, 157.0, 163.0, 168.5),
    192: (152.0, 157.0, 162.5, 168.0, 173.0),
    216: (153.0, 158.0, 163.2, 168.5, 173.5),
}

# T.C. Sağlık Bakanlığı Pediatrik Aşı Takvimi
TR_VACCINE_SCHEDULE: List[Dict[str, Any]] = [
    {"code": "HepB-1", "name": "Hepatit B (1. Doz)", "due_month": 0, "notes": "Doğumda (ilk 72 saat içinde)"},
    {"code": "HepB-2", "name": "Hepatit B (2. Doz)", "due_month": 1, "notes": "1. ayın sonunda"},
    {"code": "BCG", "name": "BCG (Verem Aşısı)", "due_month": 2, "notes": "2. ayın sonunda tek doz"},
    {"code": "DaBT-İPA-Hib-1", "name": "5'li Karma (1. Doz)", "due_month": 2, "notes": "Difteri, Aselüler Boğmaca, Tetanoz, İnaktif Polio, Hib"},
    {"code": "KPA-1", "name": "KPA — Konjuge Pnömokok (1. Doz)", "due_month": 2, "notes": "2. ayın sonunda"},
    {"code": "DaBT-İPA-Hib-2", "name": "5'li Karma (2. Doz)", "due_month": 4, "notes": "4. ayın sonunda"},
    {"code": "KPA-2", "name": "KPA — Konjuge Pnömokok (2. Doz)", "due_month": 4, "notes": "4. ayın sonunda"},
    {"code": "HepB-3", "name": "Hepatit B (3. Doz)", "due_month": 6, "notes": "6. ayın sonunda"},
    {"code": "DaBT-İPA-Hib-3", "name": "5'li Karma (3. Doz)", "due_month": 6, "notes": "6. ayın sonunda"},
    {"code": "OPA-1", "name": "OPA — Oral Polio (1. Doz)", "due_month": 6, "notes": "6. ayın sonunda"},
    {"code": "KKK-1", "name": "KKK — Kızamık, Kızamıkçık, Kabakulak (1. Doz)", "due_month": 12, "notes": "12. ayın sonunda"},
    {"code": "KPA-R", "name": "KPA — Konjuge Pnömokok (Pekiştirme)", "due_month": 12, "notes": "12. ayın sonunda"},
    {"code": "Suçiçeği", "name": "Suçiçeği (Varisella)", "due_month": 12, "notes": "12. ayın sonunda"},
    {"code": "DaBT-İPA-Hib-R", "name": "5'li Karma (Pekiştirme)", "due_month": 18, "notes": "18. ayın sonunda"},
    {"code": "OPA-2", "name": "OPA — Oral Polio (2. Doz)", "due_month": 18, "notes": "18. ayın sonunda"},
    {"code": "HepA-1", "name": "Hepatit A (1. Doz)", "due_month": 18, "notes": "18. ayın sonunda"},
    {"code": "HepA-2", "name": "Hepatit A (2. Doz)", "due_month": 24, "notes": "24. ayın sonunda"},
    {"code": "KKK-2", "name": "KKK (2. Doz / Pekiştirme)", "due_month": 48, "notes": "48. ay (4 yaş)"},
    {"code": "DaBT-İPA", "name": "4'lü Karma (Pekiştirme)", "due_month": 48, "notes": "48. ay (4 yaş)"},
    {"code": "Td", "name": "Td — Erişkin Tipi Difteri-Tetanoz", "due_month": 156, "notes": "13 yaş (156. ay)"},
]


def _interpolate_reference(
    table: Dict[int, Tuple[float, float, float, float, float]],
    age_months: int,
) -> Tuple[float, float, float, float, float]:
    keys = sorted(table.keys())
    if age_months <= keys[0]:
        return table[keys[0]]
    if age_months >= keys[-1]:
        return table[keys[-1]]

    for i in range(len(keys) - 1):
        k0, k1 = keys[i], keys[i + 1]
        if k0 <= age_months <= k1:
            t = (age_months - k0) / float(k1 - k0)
            v0, v1 = table[k0], table[k1]
            return tuple(round(v0[j] + t * (v1[j] - v0[j]), 2) for j in range(5))  # type: ignore
    return table[keys[-1]]


def _classify_percentile(
    value: Optional[float],
    ref: Tuple[float, float, float, float, float],
    metric_type: str,
) -> Tuple[str, Optional[str], Optional[str]]:
    if value is None:
        return ("Ölçüm Eksik", None, None)

    p3, p15, p50, p85, p97 = ref
    if value < p3:
        if metric_type == "weight":
            return ("<3. persentil (Malnütrisyon Riski)", "<3", "Düşük ağırlık / malnütrisyon riski açısından beslenme ve büyüme takibi önerilir.")
        return ("<3. persentil (Boy Kısalığı Riski)", "<3", "Yaşa göre boy kısalığı (stunting) açısından endokrin/büyüme değerlendirmesi önerilir.")
    if value < p15:
        return ("3-15. persentil (Alt Normal)", "3-15", None)
    if value <= p85:
        return ("15-85. persentil (Normal)", "15-85", None)
    if value <= p97:
        return ("85-97. persentil (Üst Normal)", "85-97", None)
    if metric_type == "weight":
        return (">97. persentil (Fazla Kilo Riski)", ">97", "Yaşa göre yüksek ağırlık / fazla kilo riski; beslenme alışkanlıkları gözden geçirilmelidir.")
    return (">97. persentil (Uzun Boy)", ">97", None)


def evaluate_growth_and_vaccines(
    age_months: int,
    gender: str,
    weight_kg: Optional[float],
    height_cm: Optional[float],
) -> Dict[str, Any]:
    is_female = (gender or "").strip().lower() in {"kız", "kiz", "female", "f", "kadın"}
    w_ref = _interpolate_reference(WEIGHT_REF_FEMALE if is_female else WEIGHT_REF_MALE, age_months)
    h_ref = _interpolate_reference(HEIGHT_REF_FEMALE if is_female else HEIGHT_REF_MALE, age_months)

    w_band, w_short, w_alert = _classify_percentile(weight_kg, w_ref, "weight")
    h_band, h_short, h_alert = _classify_percentile(height_cm, h_ref, "height")

    bmi: Optional[float] = None
    if weight_kg and height_cm and height_cm > 0:
        h_m = height_cm / 100.0
        bmi = round(weight_kg / (h_m * h_m), 2)

    alerts = [a for a in (w_alert, h_alert) if a]
    if not alerts:
        if weight_kg is None or height_cm is None:
            growth_alert = "Tam büyüme eğrisi değerlendirmesi için eksik antropometrik ölçüm (kilo/boy) tamamlanmalıdır."
        else:
            growth_alert = "Yaşa göre ağırlık ve boy ölçümleri WHO / Neyzi normal referans aralığındadır."
    else:
        growth_alert = " ".join(alerts)

    # T.C. Sağlık Bakanlığı Aşı Takvimi Sınıflandırması
    vaccines_due_now: List[Dict[str, Any]] = []
    vaccines_upcoming: List[Dict[str, Any]] = []
    vaccines_completed_expected: List[Dict[str, Any]] = []

    for v in TR_VACCINE_SCHEDULE:
        due = v["due_month"]
        item = {**v}
        if due < age_months - 1:
            item["status"] = "completed_expected"
            item["status_label"] = "Tamamlanmış Olmalı (Aşı Kartından Doğrulayın)"
            vaccines_completed_expected.append(item)
        elif age_months - 1 <= due <= age_months + 1:
            item["status"] = "due_now"
            item["status_label"] = "Bu Dönem Yapılmalı / Kontrol Edilmeli"
            vaccines_due_now.append(item)
        else:
            item["status"] = "upcoming"
            item["status_label"] = f"Yaklaşan ({due}. ay)"
            vaccines_upcoming.append(item)

    return {
        "reference_standard": "WHO Child Growth Standards / Neyzi Türk Çocukları Referansı",
        "age_months": age_months,
        "gender": gender,
        "measurements": {
            "weight_kg": weight_kg,
            "height_cm": height_cm,
            "bmi": bmi,
        },
        "percentiles": {
            "weight_percentile_band": w_band,
            "weight_percentile_short": w_short,
            "weight_reference_p50_kg": w_ref[2],
            "height_percentile_band": h_band,
            "height_percentile_short": h_short,
            "height_reference_p50_cm": h_ref[2],
        },
        "growth_alert": growth_alert,
        "vaccine_schedule_standard": "T.C. Sağlık Bakanlığı Pediatrik Bağışıklama Takvimi",
        "vaccines": {
            "due_now": vaccines_due_now,
            "upcoming": vaccines_upcoming[:5],
            "completed_expected": vaccines_completed_expected,
        },
    }
