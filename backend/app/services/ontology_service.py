import logging
from typing import Any, Dict, List, Optional

from app.db.neo4j_client import neo4j_client

logger = logging.getLogger(__name__)

# Idempotent (MERGE tabanlı) Pediatrik Klinik Ontoloji Seed Verisi
DISEASES_SEED: List[Dict[str, Any]] = [
    {
        "id": "bronchiolitis",
        "name": "Akut Bronşiyolit",
        "icd10": "J21",
        "urgency": "Medium",
        "age_group": "0-24 ay",
    },
    {
        "id": "croup",
        "name": "Krup (Laringotrakeit)",
        "icd10": "J05.0",
        "urgency": "Medium-High",
        "age_group": "6-36 ay",
    },
    {
        "id": "pneumonia",
        "name": "Toplum Kökenli Pnömoni",
        "icd10": "J18.9",
        "urgency": "High",
        "age_group": "2-216 ay",
    },
    {
        "id": "febrile_seizure",
        "name": "Febril Konvülsiyon",
        "icd10": "R56.0",
        "urgency": "High",
        "age_group": "6-60 ay",
    },
    {
        "id": "dehydration",
        "name": "Akut Gastroenterit ve Dehidratasyon",
        "icd10": "E86",
        "urgency": "Medium-High",
        "age_group": "0-216 ay",
    },
    {
        "id": "pharyngitis",
        "name": "Bakteriyel (GAS) Farenjit",
        "icd10": "J02.0",
        "urgency": "Low-Medium",
        "age_group": "36-216 ay",
    },
    {
        "id": "otitis_media",
        "name": "Akut Otitis Media",
        "icd10": "H66.9",
        "urgency": "Low-Medium",
        "age_group": "6-144 ay",
    },
]

SYMPTOM_RELATIONS_SEED: List[Dict[str, Any]] = [
    {"disease_id": "bronchiolitis", "symptom": "Hışıltı (Wheezing)", "weight": 0.92},
    {"disease_id": "bronchiolitis", "symptom": "Takipne (Hızlı Solunum)", "weight": 0.85},
    {"disease_id": "bronchiolitis", "symptom": "Göğüs Çekilmesi", "weight": 0.80},
    {"disease_id": "bronchiolitis", "symptom": "Burun Akıntısı", "weight": 0.70},
    {"disease_id": "croup", "symptom": "Havlar Tarzda Öksürük", "weight": 0.96},
    {"disease_id": "croup", "symptom": "Stridor", "weight": 0.90},
    {"disease_id": "croup", "symptom": "Ses Kısıklığı", "weight": 0.80},
    {"disease_id": "croup", "symptom": "Yüksek Ateş", "weight": 0.55},
    {"disease_id": "pneumonia", "symptom": "Yüksek Ateş", "weight": 0.90},
    {"disease_id": "pneumonia", "symptom": "Takipne (Hızlı Solunum)", "weight": 0.88},
    {"disease_id": "pneumonia", "symptom": "Öksürük", "weight": 0.85},
    {"disease_id": "pneumonia", "symptom": "Göğüs Çekilmesi", "weight": 0.78},
    {"disease_id": "febrile_seizure", "symptom": "Yüksek Ateş", "weight": 0.98},
    {"disease_id": "febrile_seizure", "symptom": "Nöbet (Konvülsiyon)", "weight": 0.99},
    {"disease_id": "febrile_seizure", "symptom": "Bilinç Bulanıklığı", "weight": 0.82},
    {"disease_id": "dehydration", "symptom": "Sulu İshal", "weight": 0.92},
    {"disease_id": "dehydration", "symptom": "Kusma", "weight": 0.88},
    {"disease_id": "dehydration", "symptom": "Mukozal Kuruluk", "weight": 0.85},
    {"disease_id": "pharyngitis", "symptom": "Boğaz Ağrısı", "weight": 0.95},
    {"disease_id": "pharyngitis", "symptom": "Tonsiller Eksüda", "weight": 0.88},
    {"disease_id": "pharyngitis", "symptom": "Yüksek Ateş", "weight": 0.80},
    {"disease_id": "otitis_media", "symptom": "Kulak Ağrısı", "weight": 0.96},
    {"disease_id": "otitis_media", "symptom": "Yüksek Ateş", "weight": 0.75},
    {"disease_id": "otitis_media", "symptom": "Huzursuzluk", "weight": 0.70},
]

ACTIVE_INGREDIENTS_SEED: List[Dict[str, Any]] = [
    {"id": "paracetamol", "name": "Parasetamol (Asetaminofen)", "drug_class": "Analjezik / Antipiretik"},
    {"id": "ibuprofen", "name": "İbuprofen", "drug_class": "NSAİİ / Antipiretik"},
    {"id": "dexamethasone", "name": "Deksametazon", "drug_class": "Sistemik Kortikosteroid"},
    {"id": "budesonide", "name": "Nebülize Budesonid", "drug_class": "İnhale Kortikosteroid"},
    {"id": "amoxicillin", "name": "Amoksisilin", "drug_class": "Penisilin / Beta-Laktam Antibiyotik"},
    {"id": "amoxicillin_clavulanate", "name": "Amoksisilin-Klavulanat", "drug_class": "Beta-Laktam / Beta-Laktamaz İnhibitörü"},
    {"id": "azithromycin", "name": "Azitromisin", "drug_class": "Makrolid Antibiyotik"},
    {"id": "diazepam_rectal", "name": "Rektal Diazepam", "drug_class": "Benzodiazepin (Antikonvülzan)"},
    {"id": "ondansetron", "name": "Ondansetron", "drug_class": "5-HT3 Antagonisti (Antiemetik)"},
    {"id": "ors", "name": "Oral Rehidratasyon Sıvısı (ORS)", "drug_class": "Elektrolit / Sıvı Replasmanı"},
    {"id": "saline_nasal", "name": "Serum Fizyolojik (%0.9 NaCl Nazal)", "drug_class": "Destekleyici Hava Yolu Temizliği"},
    {"id": "aspirin", "name": "Asetilsalisilik Asit (Aspirin)", "drug_class": "Salisilat / NSAİİ"},
]

TREATMENTS_SEED: List[Dict[str, Any]] = [
    # Akut Bronşiyolit
    {
        "disease_id": "bronchiolitis",
        "drug_id": "saline_nasal",
        "line": "1st_line",
        "mg_per_kg_day_min": 0.0,
        "mg_per_kg_day_max": 0.0,
        "fixed_dose_text": "Her burun deliğine 1-2 mL serum fizyolojik, beslenme öncesi nazik aspirasyon",
        "max_daily_mg": 0.0,
        "max_single_mg": 0.0,
        "doses_per_day": 4,
        "unit": "mL",
        "route": "İntranazal",
        "min_age_months": 0,
        "duration_days": "Semptom süresince",
        "notes": "Bronşiyolitte rutin antibiyotik, bronkodilatör ve steroid önerilmez; temel tedavi destekleyicidir.",
    },
    {
        "disease_id": "bronchiolitis",
        "drug_id": "paracetamol",
        "line": "supportive",
        "mg_per_kg_day_min": 40.0,
        "mg_per_kg_day_max": 60.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 4,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 0,
        "duration_days": "Ateş/huzursuzluk süresince",
        "notes": "10-15 mg/kg/doz, 4-6 saatte bir (günde en fazla 4-5 doz).",
    },
    # Krup
    {
        "disease_id": "croup",
        "drug_id": "dexamethasone",
        "line": "1st_line",
        "mg_per_kg_day_min": 0.15,
        "mg_per_kg_day_max": 0.6,
        "fixed_dose_text": None,
        "max_daily_mg": 16.0,
        "max_single_mg": 16.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Oral / IM",
        "min_age_months": 3,
        "duration_days": "Tek doz",
        "notes": "Tüm krup şiddetlerinde birinci basamak tedavidir.",
    },
    {
        "disease_id": "croup",
        "drug_id": "budesonide",
        "line": "2nd_line",
        "mg_per_kg_day_min": 0.0,
        "mg_per_kg_day_max": 0.0,
        "fixed_dose_text": "2 mg tek doz nebülize (oral deksametazon tolere edilemiyorsa)",
        "max_daily_mg": 2.0,
        "max_single_mg": 2.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Nebülizasyon",
        "min_age_months": 6,
        "duration_days": "Tek doz",
        "notes": "Kusma nedeniyle oral steroid alamayan çocuklarda alternatiftir.",
    },
    # Toplum Kökenli Pnömoni
    {
        "disease_id": "pneumonia",
        "drug_id": "amoxicillin",
        "line": "1st_line",
        "mg_per_kg_day_min": 80.0,
        "mg_per_kg_day_max": 90.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 2000.0,
        "doses_per_day": 2,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 2,
        "duration_days": "5-7 gün",
        "notes": "Ayaktan tipik bakteriyel pnömonide birinci basamak yüksek doz amoksisilin.",
    },
    {
        "disease_id": "pneumonia",
        "drug_id": "azithromycin",
        "line": "2nd_line",
        "mg_per_kg_day_min": 10.0,
        "mg_per_kg_day_max": 10.0,
        "fixed_dose_text": None,
        "max_daily_mg": 500.0,
        "max_single_mg": 500.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "5 gün (1. gün 10 mg/kg, 2-5. gün 5 mg/kg)",
        "notes": "Penisilin alerjisinde veya >=5 yaş atipik pnömoni şüphesinde tercih edilir.",
    },
    {
        "disease_id": "pneumonia",
        "drug_id": "paracetamol",
        "line": "supportive",
        "mg_per_kg_day_min": 40.0,
        "mg_per_kg_day_max": 60.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 4,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 0,
        "duration_days": "Ateş/ağrı süresince",
        "notes": "10-15 mg/kg/doz, 4-6 saatte bir.",
    },
    # Febril Konvülsiyon
    {
        "disease_id": "febrile_seizure",
        "drug_id": "diazepam_rectal",
        "line": "rescue",
        "mg_per_kg_day_min": 0.5,
        "mg_per_kg_day_max": 0.5,
        "fixed_dose_text": None,
        "max_daily_mg": 10.0,
        "max_single_mg": 10.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Rektal",
        "min_age_months": 6,
        "duration_days": "Yalnızca >5 dk süren aktif nöbette",
        "notes": "Akut nöbet durdurucu kurtarma tedavisi; hava yolu güvenliği önceliklidir.",
    },
    {
        "disease_id": "febrile_seizure",
        "drug_id": "paracetamol",
        "line": "supportive",
        "mg_per_kg_day_min": 40.0,
        "mg_per_kg_day_max": 60.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 4,
        "unit": "mg",
        "route": "Oral / Rektal",
        "min_age_months": 0,
        "duration_days": "Ateş kontrolü için",
        "notes": "Ateş konforu sağlar; nöbet tekrarını kesin önlemez.",
    },
    {
        "disease_id": "febrile_seizure",
        "drug_id": "ibuprofen",
        "line": "supportive",
        "mg_per_kg_day_min": 20.0,
        "mg_per_kg_day_max": 30.0,
        "fixed_dose_text": None,
        "max_daily_mg": 1200.0,
        "max_single_mg": 400.0,
        "doses_per_day": 3,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "Ateş kontrolü için",
        "notes": "5-10 mg/kg/doz, 6-8 saatte bir; 6 aydan küçük bebeklerde kullanılmaz.",
    },
    # Akut Gastroenterit & Dehidratasyon
    {
        "disease_id": "dehydration",
        "drug_id": "ors",
        "line": "1st_line",
        "mg_per_kg_day_min": 50.0,
        "mg_per_kg_day_max": 75.0,
        "fixed_dose_text": None,
        "max_daily_mg": 2500.0,
        "max_single_mg": 2500.0,
        "doses_per_day": 1,
        "unit": "mL",
        "route": "Oral (4 saatlik rehidratasyon)",
        "min_age_months": 0,
        "duration_days": "İlk 4 saat + her sulu dışkı sonrası 10 mL/kg",
        "notes": "Düşük ozmolariteli ORS; küçük ve sık yudumlarla uygulanır.",
    },
    {
        "disease_id": "dehydration",
        "drug_id": "ondansetron",
        "line": "2nd_line",
        "mg_per_kg_day_min": 0.15,
        "mg_per_kg_day_max": 0.15,
        "fixed_dose_text": None,
        "max_daily_mg": 8.0,
        "max_single_mg": 8.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Oral / IV",
        "min_age_months": 6,
        "duration_days": "Tek doz",
        "notes": "İnatçı kusmada ORS toleransını artırmak için tek doz verilebilir.",
    },
    {
        "disease_id": "dehydration",
        "drug_id": "ibuprofen",
        "line": "supportive",
        "mg_per_kg_day_min": 20.0,
        "mg_per_kg_day_max": 30.0,
        "fixed_dose_text": None,
        "max_daily_mg": 1200.0,
        "max_single_mg": 400.0,
        "doses_per_day": 3,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "Kontrendike",
        "notes": "Dehidratasyon varlığında akut böbrek hasarı riski nedeniyle kontrendikedir.",
    },
    # Bakteriyel (GAS) Farenjit
    {
        "disease_id": "pharyngitis",
        "drug_id": "amoxicillin",
        "line": "1st_line",
        "mg_per_kg_day_min": 50.0,
        "mg_per_kg_day_max": 50.0,
        "fixed_dose_text": None,
        "max_daily_mg": 1000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 2,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "10 gün",
        "notes": "Kanıtlanmış GAS farenjitinde 1. basamak tedavi (50 mg/kg/gün tek doz veya 2 doza bölünerek).",
    },
    {
        "disease_id": "pharyngitis",
        "drug_id": "azithromycin",
        "line": "2nd_line",
        "mg_per_kg_day_min": 12.0,
        "mg_per_kg_day_max": 12.0,
        "fixed_dose_text": None,
        "max_daily_mg": 500.0,
        "max_single_mg": 500.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "5 gün",
        "notes": "Ciddi penisilin alerjisi (anafilaksi öyküsü) durumunda alternatif tedavi.",
    },
    {
        "disease_id": "pharyngitis",
        "drug_id": "paracetamol",
        "line": "supportive",
        "mg_per_kg_day_min": 40.0,
        "mg_per_kg_day_max": 60.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 4,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 0,
        "duration_days": "Ağrı/ateş süresince",
        "notes": "Semptomatik analjezi ve ateş kontrolü.",
    },
    {
        "disease_id": "pharyngitis",
        "drug_id": "ibuprofen",
        "line": "supportive",
        "mg_per_kg_day_min": 20.0,
        "mg_per_kg_day_max": 30.0,
        "fixed_dose_text": None,
        "max_daily_mg": 1200.0,
        "max_single_mg": 400.0,
        "doses_per_day": 3,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "Ağrı/ateş süresince",
        "notes": "Boğaz ağrısı ve ateş için antiinflamatuar destek.",
    },
    # Akut Otitis Media
    {
        "disease_id": "otitis_media",
        "drug_id": "amoxicillin",
        "line": "1st_line",
        "mg_per_kg_day_min": 80.0,
        "mg_per_kg_day_max": 90.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 2000.0,
        "doses_per_day": 2,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 2,
        "duration_days": "7-10 gün",
        "notes": "Birinci basamak yüksek doz amoksisilin.",
    },
    {
        "disease_id": "otitis_media",
        "drug_id": "amoxicillin_clavulanate",
        "line": "2nd_line",
        "mg_per_kg_day_min": 80.0,
        "mg_per_kg_day_max": 90.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 2000.0,
        "doses_per_day": 2,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 3,
        "duration_days": "7-10 gün",
        "notes": "Son 30 günde amoksisilin öyküsü veya pürülan konjonktivit varsa amoksisilin bileşeni baz alınarak hesaplanır.",
    },
    {
        "disease_id": "otitis_media",
        "drug_id": "azithromycin",
        "line": "2nd_line",
        "mg_per_kg_day_min": 10.0,
        "mg_per_kg_day_max": 10.0,
        "fixed_dose_text": None,
        "max_daily_mg": 500.0,
        "max_single_mg": 500.0,
        "doses_per_day": 1,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 6,
        "duration_days": "5 gün",
        "notes": "Ciddi penisilin alerjisinde alternatif.",
    },
    {
        "disease_id": "otitis_media",
        "drug_id": "paracetamol",
        "line": "supportive",
        "mg_per_kg_day_min": 40.0,
        "mg_per_kg_day_max": 60.0,
        "fixed_dose_text": None,
        "max_daily_mg": 4000.0,
        "max_single_mg": 1000.0,
        "doses_per_day": 4,
        "unit": "mg",
        "route": "Oral",
        "min_age_months": 0,
        "duration_days": "Kulak ağrısı süresince",
        "notes": "AOM'de analjezi tedavinin temel parçasıdır.",
    },
]

CONTRAINDICATIONS_SEED: List[Dict[str, Any]] = [
    {
        "drug_id": "amoxicillin",
        "contra_id": "penicillin_allergy",
        "name": "Penisilin / Beta-Laktam Alerjisi",
        "reason": "Tip-1 hipersensitivite / anafilaksi riski nedeniyle beta-laktam grubu kontrendikedir.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": None,
        "allergy_keywords": ["penisilin", "penicillin", "amoksisilin", "amoxicillin", "beta-laktam", "beta laktam"],
    },
    {
        "drug_id": "amoxicillin_clavulanate",
        "contra_id": "penicillin_allergy",
        "name": "Penisilin / Beta-Laktam Alerjisi",
        "reason": "Penisilin alerjisi olan hastada amoksisilin-klavulanat anafilaksi riski taşır.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": None,
        "allergy_keywords": ["penisilin", "penicillin", "amoksisilin", "amoxicillin", "klavulanat", "beta-laktam"],
    },
    {
        "drug_id": "azithromycin",
        "contra_id": "macrolide_allergy",
        "name": "Makrolid Alerjisi",
        "reason": "Makrolid grubu antibiyotiklere bilinen aşırı duyarlılık.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": None,
        "allergy_keywords": ["makrolid", "macrolide", "azitromisin", "azithromycin", "klaritromisin"],
    },
    {
        "drug_id": "ibuprofen",
        "contra_id": "age_under_6_months_nsaid",
        "name": "6 Aydan Küçük Yaş Kısıtı (NSAİİ)",
        "reason": "6 aydan küçük bebeklerde renal ve gastrointestinal toksisite riski nedeniyle ibuprofen önerilmez.",
        "severity": "CRITICAL",
        "max_age_months": 6,
        "disease_id": None,
        "allergy_keywords": [],
    },
    {
        "drug_id": "ibuprofen",
        "contra_id": "dehydration_nsaid_risk",
        "name": "Dehidratasyonda NSAİİ Nefrotoksisite Riski",
        "reason": "Dehidrate pediatrik hastalarda NSAİİ kullanımı akut böbrek hasarı (AKI) riskini belirgin artırır.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": "dehydration",
        "allergy_keywords": [],
    },
    {
        "drug_id": "ibuprofen",
        "contra_id": "nsaid_allergy",
        "name": "NSAİİ / İbuprofen Alerjisi",
        "reason": "NSAİİ aşırı duyarlılığı veya aspirinle tetiklenen bronkospazm öyküsü.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": None,
        "allergy_keywords": ["ibuprofen", "nsaii", "nsaid", "aspirin"],
    },
    {
        "drug_id": "paracetamol",
        "contra_id": "paracetamol_allergy",
        "name": "Parasetamol / Asetaminofen Aşırı Duyarlılığı",
        "reason": "Parasetamole bilinen alerji veya ağır akut karaciğer yetmezliği.",
        "severity": "CRITICAL",
        "max_age_months": None,
        "disease_id": None,
        "allergy_keywords": ["parasetamol", "paracetamol", "asetaminofen", "acetaminophen"],
    },
    {
        "drug_id": "ondansetron",
        "contra_id": "age_under_6_months_ondansetron",
        "name": "6 Aydan Küçük Yaş Kısıtı (Ondansetron)",
        "reason": "6 aydan küçük bebeklerde rutin ondansetron güvenliği sınırlıdır; pediatrik uzman onayı gerekir.",
        "severity": "HIGH",
        "max_age_months": 6,
        "disease_id": None,
        "allergy_keywords": ["ondansetron"],
    },
    {
        "drug_id": "aspirin",
        "contra_id": "reye_syndrome_risk",
        "name": "Reye Sendromu Riski (<18 Yaş)",
        "reason": "18 yaş altı çocuk ve ergenlerde viral enfeksiyonlarda aspirin kullanımı fatal Reye Sendromu riski nedeniyle kesinlikle kontrendikedir.",
        "severity": "CRITICAL",
        "max_age_months": 216,
        "disease_id": None,
        "allergy_keywords": ["aspirin", "salisilat"],
    },
]


def _normalize_allergies(known_allergies: Optional[List[str]]) -> List[str]:
    if not known_allergies:
        return []
    tokens: List[str] = []
    for item in known_allergies:
        if not item:
            continue
        for part in item.replace(";", ",").split(","):
            cleaned = part.strip().lower()
            if cleaned and cleaned not in {"yok", "none", "bilinmiyor", "-"}:
                tokens.append(cleaned)
    return tokens


class PediatricOntologyService:
    """Neo4j tabanlı pediatrik klinik ontoloji, ilaç dozaj ve kontrendikasyon servisi."""

    async def seed_ontology_if_empty(self, force: bool = False) -> Dict[str, Any]:
        """Graf veritabanında ilaç/dozaj ontolojisi yoksa idempotent olarak yükler."""
        check = await neo4j_client.execute_query(
            "MATCH (a:ActiveIngredient) RETURN count(a) AS cnt"
        )
        existing_drugs = check[0]["cnt"] if check else 0

        if existing_drugs > 0 and not force:
            logger.info(
                "Neo4j ontolojisi zaten %d etken madde içeriyor; seed atlandı.",
                existing_drugs,
            )
            return {"seeded": False, "active_ingredients": existing_drugs}

        # 1. Hastalık düğümleri
        await neo4j_client.execute_query(
            """
            UNWIND $rows AS row
            MERGE (d:Disease {id: row.id})
            SET d.name = row.name,
                d.icd10 = row.icd10,
                d.urgency = row.urgency,
                d.age_group = row.age_group
            """,
            {"rows": DISEASES_SEED},
        )

        # 2. Semptom düğümleri ve HAS_SYMPTOM ilişkileri
        await neo4j_client.execute_query(
            """
            UNWIND $rows AS row
            MATCH (d:Disease {id: row.disease_id})
            MERGE (s:Symptom {name: row.symptom})
            MERGE (d)-[r:HAS_SYMPTOM]->(s)
            SET r.weight = row.weight
            """,
            {"rows": SYMPTOM_RELATIONS_SEED},
        )

        # 3. Etken Madde düğümleri
        await neo4j_client.execute_query(
            """
            UNWIND $rows AS row
            MERGE (a:ActiveIngredient {id: row.id})
            SET a.name = row.name,
                a.drug_class = row.drug_class
            """,
            {"rows": ACTIVE_INGREDIENTS_SEED},
        )

        # 4. TREATED_WITH ilişkileri (mg/kg/gün dozaj kuralları)
        await neo4j_client.execute_query(
            """
            UNWIND $rows AS row
            MATCH (d:Disease {id: row.disease_id})
            MATCH (a:ActiveIngredient {id: row.drug_id})
            MERGE (d)-[r:TREATED_WITH]->(a)
            SET r.line = row.line,
                r.mg_per_kg_day_min = row.mg_per_kg_day_min,
                r.mg_per_kg_day_max = row.mg_per_kg_day_max,
                r.fixed_dose_text = row.fixed_dose_text,
                r.max_daily_mg = row.max_daily_mg,
                r.max_single_mg = row.max_single_mg,
                r.doses_per_day = row.doses_per_day,
                r.unit = row.unit,
                r.route = row.route,
                r.min_age_months = row.min_age_months,
                r.duration_days = row.duration_days,
                r.notes = row.notes
            """,
            {"rows": TREATMENTS_SEED},
        )

        # 5. Contraindication düğümleri ve CONTRAINDICATED_IN ilişkileri
        await neo4j_client.execute_query(
            """
            UNWIND $rows AS row
            MATCH (a:ActiveIngredient {id: row.drug_id})
            MERGE (c:Contraindication {id: row.contra_id})
            SET c.name = row.name
            MERGE (a)-[r:CONTRAINDICATED_IN]->(c)
            SET r.reason = row.reason,
                r.severity = row.severity,
                r.max_age_months = row.max_age_months,
                r.disease_id = row.disease_id,
                r.allergy_keywords = row.allergy_keywords
            """,
            {"rows": CONTRAINDICATIONS_SEED},
        )

        logger.info(
            "Neo4j pediatrik ontolojisi yüklendi: %d hastalık, %d etken madde, %d tedavi ilişkisi.",
            len(DISEASES_SEED),
            len(ACTIVE_INGREDIENTS_SEED),
            len(TREATMENTS_SEED),
        )
        return {
            "seeded": True,
            "diseases": len(DISEASES_SEED),
            "active_ingredients": len(ACTIVE_INGREDIENTS_SEED),
            "treatments": len(TREATMENTS_SEED),
        }

    async def get_graph_summary(self) -> Dict[str, int]:
        rows = await neo4j_client.execute_query(
            """
            OPTIONAL MATCH (d:Disease) WITH count(DISTINCT d) AS diseases
            OPTIONAL MATCH (s:Symptom) WITH diseases, count(DISTINCT s) AS symptoms
            OPTIONAL MATCH (a:ActiveIngredient) WITH diseases, symptoms, count(DISTINCT a) AS active_ingredients
            OPTIONAL MATCH (c:Contraindication)
            RETURN diseases, symptoms, active_ingredients, count(DISTINCT c) AS contraindications
            """
        )
        if not rows:
            return {"diseases": 0, "symptoms": 0, "active_ingredients": 0, "contraindications": 0}
        return rows[0]

    async def match_diseases_by_symptoms(self, symptoms: List[str], limit: int = 5) -> List[Dict[str, Any]]:
        """Verilen semptom listesine göre Neo4j'den en olası pediatrik hastalıkları döndürür."""
        cleaned = [s.strip().lower() for s in symptoms if s and s.strip()]
        if not cleaned:
            return []

        query = """
        MATCH (d:Disease)-[r:HAS_SYMPTOM]->(s:Symptom)
        WHERE ANY(term IN $terms WHERE toLower(s.name) CONTAINS term)
        WITH d, collect(DISTINCT s.name) AS matched_symptoms, sum(r.weight) AS score
        RETURN d.id AS disease_id,
               d.name AS disease_name,
               d.icd10 AS icd10,
               d.urgency AS urgency,
               d.age_group AS age_group,
               matched_symptoms,
               round(score * 100) / 100.0 AS match_score
        ORDER BY match_score DESC
        LIMIT $limit
        """
        return await neo4j_client.execute_query(query, {"terms": cleaned, "limit": limit})

    async def calculate_safe_dosage(
        self,
        disease: str,
        weight_kg: float,
        age_months: int,
        known_allergies: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Hastanın kilosuna (weight_kg), yaşına (age_months) ve alerjilerine göre
        Neo4j'den güvenli pediatrik ilaç dozajlarını hesaplar ve kontrendikasyonları ayırır.
        """
        query = """
        MATCH (d:Disease)
        WHERE toLower(d.id) = toLower($disease)
           OR toLower(d.name) CONTAINS toLower($disease)
        WITH d LIMIT 1
        OPTIONAL MATCH (d)-[t:TREATED_WITH]->(a:ActiveIngredient)
        OPTIONAL MATCH (a)-[cr:CONTRAINDICATED_IN]->(c:Contraindication)
        WITH d, a, t,
             collect(
                CASE WHEN c IS NOT NULL THEN {
                    id: c.id,
                    name: c.name,
                    reason: cr.reason,
                    severity: cr.severity,
                    max_age_months: cr.max_age_months,
                    disease_id: cr.disease_id,
                    allergy_keywords: cr.allergy_keywords
                } ELSE NULL END
             ) AS raw_contras
        RETURN d.id AS disease_id,
               d.name AS disease_name,
               d.icd10 AS icd10,
               d.urgency AS urgency,
               d.age_group AS age_group,
               a.id AS drug_id,
               a.name AS drug_name,
               a.drug_class AS drug_class,
               t.line AS line,
               t.mg_per_kg_day_min AS mg_per_kg_day_min,
               t.mg_per_kg_day_max AS mg_per_kg_day_max,
               t.fixed_dose_text AS fixed_dose_text,
               t.max_daily_mg AS max_daily_mg,
               t.max_single_mg AS max_single_mg,
               t.doses_per_day AS doses_per_day,
               t.unit AS unit,
               t.route AS route,
               t.min_age_months AS min_age_months,
               t.duration_days AS duration_days,
               t.notes AS notes,
               [x IN raw_contras WHERE x IS NOT NULL] AS contraindications
        """
        rows = await neo4j_client.execute_query(query, {"disease": disease.strip()})
        if not rows or rows[0].get("disease_id") is None:
            return None

        disease_info = {
            "disease_id": rows[0]["disease_id"],
            "disease_name": rows[0]["disease_name"],
            "icd10": rows[0]["icd10"],
            "urgency": rows[0]["urgency"],
            "age_group": rows[0]["age_group"],
        }

        allergy_tokens = _normalize_allergies(known_allergies)
        recommended: List[Dict[str, Any]] = []
        contraindicated: List[Dict[str, Any]] = []
        line_order = {"rescue": 0, "1st_line": 1, "2nd_line": 2, "supportive": 3}

        for row in rows:
            if not row.get("drug_id"):
                continue

            triggered_alerts: List[Dict[str, str]] = []

            # 1. Tedavi ilişkisi minimum yaş kontrolü
            min_age = row.get("min_age_months") or 0
            if age_months < min_age:
                triggered_alerts.append(
                    {
                        "type": "AGE_RESTRICTION",
                        "severity": "CRITICAL",
                        "title": f"Minimum Yaş Sınırı ({min_age} ay)",
                        "reason": f"Hasta yaşı ({age_months} ay), bu etken madde için minimum önerilen yaşın ({min_age} ay) altındadır.",
                    }
                )

            # 2. Graf üzerindeki CONTRAINDICATED_IN düğümlerini kontrol et
            for c in row.get("contraindications") or []:
                c_max_age = c.get("max_age_months")
                c_disease = c.get("disease_id")
                c_keywords = [kw.lower() for kw in (c.get("allergy_keywords") or [])]

                if c_max_age is not None and age_months < c_max_age:
                    triggered_alerts.append(
                        {
                            "type": "AGE_CONTRAINDICATION",
                            "severity": c.get("severity") or "CRITICAL",
                            "title": c.get("name") or "Yaş Kontrendikasyonu",
                            "reason": c.get("reason") or "Yaş grubu için kontrendike.",
                        }
                    )

                if c_disease and c_disease.lower() == disease_info["disease_id"].lower():
                    triggered_alerts.append(
                        {
                            "type": "DISEASE_CONTRAINDICATION",
                            "severity": c.get("severity") or "CRITICAL",
                            "title": c.get("name") or "Klinik Durum Kontrendikasyonu",
                            "reason": c.get("reason") or "Mevcut klinik tabloda kontrendike.",
                        }
                    )

                if c_keywords and allergy_tokens:
                    matched_kw = [
                        tok
                        for tok in allergy_tokens
                        if any(kw in tok or tok in kw for kw in c_keywords)
                    ]
                    if matched_kw:
                        triggered_alerts.append(
                            {
                                "type": "ALLERGY_CONTRAINDICATION",
                                "severity": c.get("severity") or "CRITICAL",
                                "title": c.get("name") or "İlaç Alerjisi",
                                "reason": f"{c.get('reason')} (Eşleşen hasta alerjisi: {', '.join(matched_kw)})",
                            }
                        )

            # 3. Kilo bazlı dozaj hesabı (mg/kg/gün + tavan doz koruması)
            unit = row.get("unit") or "mg"
            doses_per_day = max(int(row.get("doses_per_day") or 1), 1)
            min_rate = float(row.get("mg_per_kg_day_min") or 0.0)
            max_rate = float(row.get("mg_per_kg_day_max") or 0.0)
            max_daily = float(row.get("max_daily_mg") or 0.0)
            max_single = float(row.get("max_single_mg") or 0.0)
            fixed_text = row.get("fixed_dose_text")

            dosage_calc: Dict[str, Any]
            if fixed_text:
                dosage_calc = {
                    "calculation_type": "fixed",
                    "unit": unit,
                    "fixed_instruction": fixed_text,
                    "daily_dose_min": None,
                    "daily_dose_max": None,
                    "single_dose_min": None,
                    "single_dose_max": None,
                    "doses_per_day": doses_per_day,
                    "max_dose_capped": False,
                }
            else:
                raw_daily_min = weight_kg * min_rate
                raw_daily_max = weight_kg * max_rate
                capped = False

                if max_daily > 0:
                    if raw_daily_min > max_daily:
                        raw_daily_min = max_daily
                        capped = True
                    if raw_daily_max > max_daily:
                        raw_daily_max = max_daily
                        capped = True

                single_min = raw_daily_min / doses_per_day
                single_max = raw_daily_max / doses_per_day

                if max_single > 0:
                    if single_min > max_single:
                        single_min = max_single
                        capped = True
                    if single_max > max_single:
                        single_max = max_single
                        capped = True

                dosage_calc = {
                    "calculation_type": "weight_based",
                    "unit": unit,
                    "rate_per_kg_day": f"{min_rate:g}-{max_rate:g} {unit}/kg/gün"
                    if min_rate != max_rate
                    else f"{min_rate:g} {unit}/kg/gün",
                    "daily_dose_min": round(raw_daily_min, 2),
                    "daily_dose_max": round(raw_daily_max, 2),
                    "single_dose_min": round(single_min, 2),
                    "single_dose_max": round(single_max, 2),
                    "doses_per_day": doses_per_day,
                    "max_daily_cap": max_daily if max_daily > 0 else None,
                    "max_dose_capped": capped,
                }

            entry = {
                "drug_id": row["drug_id"],
                "drug_name": row["drug_name"],
                "drug_class": row["drug_class"],
                "line": row.get("line") or "supportive",
                "route": row.get("route"),
                "duration_days": row.get("duration_days"),
                "notes": row.get("notes"),
                "dosage": dosage_calc,
                "is_safe": len(triggered_alerts) == 0,
                "contraindication_alerts": triggered_alerts,
            }

            if triggered_alerts:
                contraindicated.append(entry)
            else:
                recommended.append(entry)

        recommended.sort(key=lambda item: line_order.get(item["line"], 99))

        return {
            **disease_info,
            "patient_context": {
                "weight_kg": weight_kg,
                "age_months": age_months,
                "evaluated_allergies": allergy_tokens,
            },
            "recommended_treatments": recommended,
            "contraindicated_treatments": contraindicated,
        }


ontology_service = PediatricOntologyService()
