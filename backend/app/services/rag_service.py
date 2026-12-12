import asyncio
import logging
from typing import Any, Dict, List, Optional

from app.db.chroma_client import COLLECTION_NAME, get_guidelines_collection

logger = logging.getLogger(__name__)

# Kanıta dayalı pediatrik klinik kılavuz parçaları (ChromaDB seed veri seti)
PEDIATRIC_GUIDELINES_SEED: List[Dict[str, Any]] = [
    # --- 1. AKUT BRONŞİYOLİT ---
    {
        "id": "bronchiolitis_diagnosis_01",
        "document": (
            "Akut Bronşiyolit Tanı ve Klinik Değerlendirme: Genellikle 2 yaş altı (en sık 2-6 ay) "
            "bebeklerde RSV başta olmak üzere viral etkenlerle gelişen alt solunum yolu enfeksiyonudur. "
            "Burun akıntısı ve hafif ateş gibi üst solunum yolu prodromunu takiben takipne, ekspiratuar "
            "hışıltı (wheezing), ince raller, burun kanadı solunumu ve interkostal/subkostal çekilmeler "
            "görülür. Tanı kliniktir; rutin akciğer grafisi veya laboratuvar tetkiki önerilmez."
        ),
        "metadata": {
            "disease_id": "bronchiolitis",
            "disease_name": "Akut Bronşiyolit",
            "section": "diagnosis",
            "source": "AAP Bronchiolitis Guideline / NICE NG9",
            "age_group": "0-24 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "bronchiolitis_treatment_01",
        "document": (
            "Akut Bronşiyolit Tedavi ve Destek Bakımı: Temel tedavi destekleyicidir; yeterli hidrasyonun "
            "sağlanması, nazal sekresyonların serum fizyolojik ile nazikçe aspirasyonu ve SpO2 < %90-92 "
            "ise nemlendirilmiş oksijen desteği verilir. Rutin bronkodilatör (salbutamol), sistemik "
            "kortikosteroid veya bakteriyel ko-enfeksiyon kanıtı olmadıkça antibiyotik kullanımı önerilmez."
        ),
        "metadata": {
            "disease_id": "bronchiolitis",
            "disease_name": "Akut Bronşiyolit",
            "section": "treatment",
            "source": "AAP Bronchiolitis Guideline / NICE NG9",
            "age_group": "0-24 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "bronchiolitis_redflags_01",
        "document": (
            "Akut Bronşiyolit Kırmızı Bayraklar ve Yatış Endikasyonları: Apne öyküsü veya gözlenen apne, "
            "SpO2 < %92 (oda havasında), belirgin solunum sıkıntısı (dakikada >60-70 solunum, şiddetli "
            "çekilmeler, inleme), oral alımın normalin %50'sinin altına düşmesi, dehidratasyon bulguları, "
            "3 aydan küçük yaş, prematürite (<35 hafta) veya konjenital kalp/akciğer hastalığı varlığında "
            "hastaneye yatış ve yakın monitörizasyon gereklidir."
        ),
        "metadata": {
            "disease_id": "bronchiolitis",
            "disease_name": "Akut Bronşiyolit",
            "section": "red_flags",
            "source": "NICE NG9 / Türk Pediatri Kurumu",
            "age_group": "0-24 ay",
            "evidence_level": "A",
        },
    },
    # --- 2. KRUP (LARİNGOTRAKEOBRONŞİT) ---
    {
        "id": "croup_diagnosis_01",
        "document": (
            "Krup (Akut Laringotrakeobronşit) Tanı ve Şiddet Değerlendirmesi: En sık 6 ay - 3 yaş arası "
            "çocuklarda Parainfluenza virüslerine bağlı gelişir. Gece aniden başlayan karakteristik havlar "
            "tarzda öksürük (barking cough), ses kısıklığı ve inspiratuar stridor tipiktir. Şiddet "
            "Westley Krup Skoru ile değerlendirilir; istirahatte stridor ve belirgin suprasternal çekilme "
            "orta-ağır krup göstergesidir."
        ),
        "metadata": {
            "disease_id": "croup",
            "disease_name": "Krup (Laringotrakeit)",
            "section": "diagnosis",
            "source": "NICE Croup CKS / AAP",
            "age_group": "6-36 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "croup_treatment_01",
        "document": (
            "Krup Tedavi Protokolü: Şiddetinden bağımsız olarak tüm krup hastalarına tek doz oral "
            "deksametazon (0.15 - 0.6 mg/kg, maksimum 10-16 mg) birinci basamak tedavidir. Oral alım "
            "tolere edilemiyorsa nebülize budesonid (2 mg tek doz) alternatiftir. Orta-ağır krupta "
            "(istirahatte stridor ve çekilme) nebülize rasemik epinefrin veya L-adrenalin (0.5 mL/kg "
            "1:1000, maks 5 mL) eklenir ve hasta rebound stridor açısından en az 2-4 saat gözlenir. "
            "Çocuğu ajite edecek gereksiz muayenelerden kaçınılmalıdır."
        ),
        "metadata": {
            "disease_id": "croup",
            "disease_name": "Krup (Laringotrakeit)",
            "section": "treatment",
            "source": "NICE Croup CKS / Canadian Paediatric Society",
            "age_group": "6-36 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "croup_redflags_01",
        "document": (
            "Krup Kırmızı Bayraklar ve Ayırıcı Tanı: Salya akması (drooling), yutma güçlüğü, toksik "
            "görünüm, yüksek ateş ve tripod pozisyonu varsa akut epiglottit veya bakteriyel trakeit "
            "açısından acil hava yolu güvenliği sağlanmalı, boğaz muayenesi yapılmamalıdır. Siyanoz, "
            "letarji, ajitasyondan uykululuğa geçiş ve tekrarlayan adrenalin ihtiyacı yoğun bakım "
            "endikasyonudur."
        ),
        "metadata": {
            "disease_id": "croup",
            "disease_name": "Krup (Laringotrakeit)",
            "section": "red_flags",
            "source": "NICE Croup CKS / PALS",
            "age_group": "6-36 ay",
            "evidence_level": "A",
        },
    },
    # --- 3. TOPLUM KÖKENLİ PNÖMONİ ---
    {
        "id": "pneumonia_diagnosis_01",
        "document": (
            "Pediatrik Toplum Kökenli Pnömoni (TKP) Tanısı: Ateş, öksürük, yaşa göre takipne "
            "(2-11 ay >=50/dk, 1-5 yaş >=40/dk), göğüs duvarı çekilmeleri, oskültasyonda lokalize "
            "ince krepitan raller veya solunum seslerinde azalma ile karakterizedir. 5 yaş altında "
            "viral etkenler ve Streptococcus pneumoniae sıkken, 5 yaş üstünde Mycoplasma pneumoniae "
            "gibi atipik etkenlerin sıklığı artar."
        ),
        "metadata": {
            "disease_id": "pneumonia",
            "disease_name": "Toplum Kökenli Pnömoni",
            "section": "diagnosis",
            "source": "IDSA/PIDS Pediatric CAP Guideline / WHO",
            "age_group": "2-216 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "pneumonia_treatment_01",
        "document": (
            "Pediatrik Toplum Kökenli Pnömoni Ampirik Tedavisi: Ayaktan tedavi edilebilen, aşılı ve "
            "tipik bakteriyel pnömoni düşünülen çocuklarda birinci basamak ajan yüksek doz oral "
            "amoksisilindir (80-90 mg/kg/gün, 2-3 doza bölünerek, maks 4000 mg/gün, 5-7 gün). "
            "Penisilin alerjisi veya 5 yaş üstü atipik pnömoni şüphesinde azitromisin (1. gün 10 mg/kg, "
            "2-5. gün 5 mg/kg/gün) tercih edilir. Ateş ve ağrı için kilo bazlı parasetamol verilebilir."
        ),
        "metadata": {
            "disease_id": "pneumonia",
            "disease_name": "Toplum Kökenli Pnömoni",
            "section": "treatment",
            "source": "IDSA/PIDS Pediatric CAP Guideline / Türk Toraks Derneği",
            "age_group": "2-216 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "pneumonia_redflags_01",
        "document": (
            "Pediatrik Pnömoni Kırmızı Bayraklar: SpO2 < %90-92, inleme (grunting), şiddetli "
            "suprasternal/interkostal çekilme, siyanoz, beslenememe/kusma, kapiller dolum >3 sn, "
            "3-6 aydan küçük bebekte bakteriyel pnömoni şüphesi veya 48-72 saatlik oral tedaviye "
            "yanıtsızlık (plevral efüzyon/ampiyem şüphesi) acil yatış ve IV tedavi gerektirir."
        ),
        "metadata": {
            "disease_id": "pneumonia",
            "disease_name": "Toplum Kökenli Pnömoni",
            "section": "red_flags",
            "source": "IDSA/PIDS / WHO",
            "age_group": "2-216 ay",
            "evidence_level": "A",
        },
    },
    # --- 4. FEBRİL KONVÜLSİYON ---
    {
        "id": "febrile_seizure_diagnosis_01",
        "document": (
            "Febril Konvülsiyon Değerlendirmesi: 6 ay - 5 yaş arası çocuklarda santral sinir sistemi "
            "enfeksiyonu veya metabolik bozukluk olmaksızın ateş (>=38°C) eşliğinde gelişen nöbetlerdir. "
            "Basit febril konvülsiyon: jeneralize, <15 dakika süren ve 24 saatte tekrarlamayan nöbettir. "
            "Komplike febril konvülsiyon: fokal başlangıçlı, >=15 dakika süren veya 24 saat içinde "
            "tekrarlayan nöbettir; ileri nörolojik değerlendirme gerektirir."
        ),
        "metadata": {
            "disease_id": "febrile_seizure",
            "disease_name": "Febril Konvülsiyon",
            "section": "diagnosis",
            "source": "AAP Febrile Seizures Guideline / Türk Pediatri Kurumu",
            "age_group": "6-60 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "febrile_seizure_treatment_01",
        "document": (
            "Febril Konvülsiyon Akut Yönetimi: Öncelik hava yolu güvenliği (yan yatırma), oksijen "
            "desteği ve ateş kaynağının araştırılmasıdır. Nöbet 5 dakikadan uzun sürüyorsa kurtarma "
            "tedavisi olarak rektal diazepam (0.5 mg/kg, maks 10 mg) veya bukkal/intranazal midazolam "
            "(0.2-0.3 mg/kg) uygulanır. Antipiretikler (parasetamol veya >=6 ay ise ibuprofen) çocuğun "
            "konforunu artırır ancak nöbet tekrarını kesin olarak önlemez. Aspirin Reye sendromu riski "
            "nedeniyle kesinlikle kontrendikedir."
        ),
        "metadata": {
            "disease_id": "febrile_seizure",
            "disease_name": "Febril Konvülsiyon",
            "section": "treatment",
            "source": "AAP / NICE / Türk Pediatri Kurumu",
            "age_group": "6-60 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "febrile_seizure_redflags_01",
        "document": (
            "Febril Konvülsiyon Kırmızı Bayraklar: Ense sertliği, peteşiyal/purpurik döküntü, "
            "fontanel kabarıklığı, uzamış postiktal bilinç bulanıklığı (>1 saat), fokal nörolojik "
            "defisit, 6 aydan küçük veya 5 yaştan büyük çocukta ilk ateşli nöbet ve 5 dakikayı aşan "
            "status epileptikus durumunda menenjit/ensefalit dışlanmalı ve acil müdahale edilmelidir."
        ),
        "metadata": {
            "disease_id": "febrile_seizure",
            "disease_name": "Febril Konvülsiyon",
            "section": "red_flags",
            "source": "AAP / PALS",
            "age_group": "6-60 ay",
            "evidence_level": "A",
        },
    },
    # --- 5. AKUT GASTROENTERİT & DEHİDRATASYON ---
    {
        "id": "dehydration_diagnosis_01",
        "document": (
            "Pediatrik Akut Gastroenterit ve Dehidratasyon Değerlendirmesi: İshal ve kusma ile "
            "başvuran çocukta ağırlık kaybı, mukozal kuruluk, gözyaşı azalması, çökük göz küreleri, "
            "cilt turgorunda azalma, kapiller dolum zamanı (>2-3 sn), idrar çıkışı azalması ve "
            "bilinç durumu (huzursuzluk veya letarji) ile hafif (<%5), orta (%5-10) ve ağır (>%10) "
            "dehidratasyon sınıflandırılır."
        ),
        "metadata": {
            "disease_id": "dehydration",
            "disease_name": "Akut Gastroenterit ve Dehidratasyon",
            "section": "diagnosis",
            "source": "WHO Diarrhoea Guideline / ESPGHAN",
            "age_group": "0-216 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "dehydration_treatment_01",
        "document": (
            "Pediatrik Dehidratasyon Tedavisi: Hafif-orta dehidratasyonda birinci basamak tedavi düşük "
            "ozmolariteli Oral Rehidratasyon Sıvısıdır (ORS): ilk 4 saatte 50-75 mL/kg, sık ve küçük "
            "yudumlarla verilir; her sulu dışkı sonrası 10 mL/kg eklenir. İnatçı kusmada oral/IV "
            "ondansetron (0.15 mg/kg, tek doz) ORS toleransını artırır. Anne sütü kesilmemeli, "
            "rehidratasyon sonrası erken beslenmeye geçilmelidir. Dehidrate çocukta NSAİİ (ibuprofen) "
            "akut böbrek hasarı riski nedeniyle kullanılmamalıdır."
        ),
        "metadata": {
            "disease_id": "dehydration",
            "disease_name": "Akut Gastroenterit ve Dehidratasyon",
            "section": "treatment",
            "source": "WHO / ESPGHAN 2024",
            "age_group": "0-216 ay",
            "evidence_level": "A",
        },
    },
    # --- 6. BAKTERİYEL (GAS) / VİRAL FARENJİT ---
    {
        "id": "pharyngitis_diagnosis_01",
        "document": (
            "Pediatrik Bakteriyel (GAS) ve Viral Farenjit Ayrımı: Öksürük, burun akıntısı, ses "
            "kısıklığı ve konjonktivit eşlik ediyorsa etken yüksek olasılıkla viraldir ve antibiyotik "
            "gerekmez. 3-15 yaş arası çocuklarda ani başlayan boğaz ağrısı, ateş (>38°C), tonsiller "
            "eksüda, hassas ön servikal lenfadenopati, damakta peteşi ve öksürük yokluğu (McIsaac "
            "skoru >=3) Grup A Beta Hemolitik Streptokok (GAS) farenjitini düşündürür; hızlı antijen "
            "testi veya boğaz kültürü ile doğrulanmalıdır."
        ),
        "metadata": {
            "disease_id": "pharyngitis",
            "disease_name": "Bakteriyel / Viral Farenjit",
            "section": "diagnosis",
            "source": "IDSA GAS Pharyngitis Guideline / NICE NG84",
            "age_group": "36-216 ay",
            "evidence_level": "A",
        },
    },
    {
        "id": "pharyngitis_treatment_01",
        "document": (
            "GAS Farenjiti Tedavisi: Kanıtlanmış GAS farenjitinde akut romatizmal ateşi önlemek için "
            "10 günlük oral amoksisilin (50 mg/kg/gün tek doz, maks 1000 mg/gün veya 25 mg/kg günde 2 kez) "
            "veya penisilin V birinci basamaktır. Ciddi penisilin alerjisinde (anafilaksi öyküsü) "
            "azitromisin (12 mg/kg/gün 5 gün, maks 500 mg/gün) veya klaritromisin tercih edilir. "
            "Semptomatik ağrı/ateş kontrolünde parasetamol veya >=6 ay ise ibuprofen kullanılabilir."
        ),
        "metadata": {
            "disease_id": "pharyngitis",
            "disease_name": "Bakteriyel / Viral Farenjit",
            "section": "treatment",
            "source": "IDSA GAS Pharyngitis Guideline / Türk Pediatri Kurumu",
            "age_group": "36-216 ay",
            "evidence_level": "A",
        },
    },
    # --- 7. AKUT OTİTİS MEDİA ---
    {
        "id": "otitis_media_treatment_01",
        "document": (
            "Akut Otitis Media (AOM) Tanı ve Yönetimi: Kulak ağrısı, ateş, huzursuzluk ve otoskopide "
            "bombeleşmiş, eritemli timpanik membran ile tanı konur. 6 aydan küçük tüm bebeklerde, "
            "6-23 ay arası bilateral AOM veya şiddetli bulgularda (ateş >=39°C, orta-ağır otalji >48 saat) "
            "birinci basamak antibiyotik yüksek doz amoksisilindir (80-90 mg/kg/gün, 2 doza bölünerek). "
            "Son 30 günde amoksisilin kullanımı veya pürülan konjonktivit eşlik ediyorsa amoksisilin-"
            "klavulanat tercih edilir. Penisilin alerjisinde azitromisin değerlendirilir; analjezi "
            "(parasetamol/ibuprofen) her hastada tedavinin parçasıdır."
        ),
        "metadata": {
            "disease_id": "otitis_media",
            "disease_name": "Akut Otitis Media",
            "section": "treatment",
            "source": "AAP Acute Otitis Media Guideline",
            "age_group": "6-144 ay",
            "evidence_level": "A",
        },
    },
]


class PediatricRAGService:
    """ChromaDB tabanlı pediatrik klinik kılavuz seed ve anlamsal arama servisi."""

    def __init__(self, collection_name: str = COLLECTION_NAME) -> None:
        self.collection_name = collection_name

    def _seed_sync(self, force: bool = False) -> Dict[str, Any]:
        collection = get_guidelines_collection(self.collection_name)
        existing_count = collection.count()

        if existing_count > 0 and not force:
            logger.info(
                "ChromaDB '%s' koleksiyonu zaten %d kılavuz kaydı içeriyor; seed atlandı.",
                self.collection_name,
                existing_count,
            )
            return {
                "seeded": False,
                "collection": self.collection_name,
                "count": existing_count,
            }

        ids = [item["id"] for item in PEDIATRIC_GUIDELINES_SEED]
        documents = [item["document"] for item in PEDIATRIC_GUIDELINES_SEED]
        metadatas = [item["metadata"] for item in PEDIATRIC_GUIDELINES_SEED]

        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        new_count = collection.count()
        logger.info(
            "ChromaDB '%s' koleksiyonuna %d pediatrik kılavuz parçası indekslendi.",
            self.collection_name,
            new_count,
        )
        return {
            "seeded": True,
            "collection": self.collection_name,
            "count": new_count,
        }

    async def seed_guidelines_if_empty(self, force: bool = False) -> Dict[str, Any]:
        """Uygulama başlangıcında koleksiyon boşsa idempotent olarak kılavuzları yükler."""
        return await asyncio.to_thread(self._seed_sync, force)

    def _search_sync(
        self,
        query: str,
        top_k: int = 5,
        disease_id: Optional[str] = None,
        section: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        collection = get_guidelines_collection(self.collection_name)
        total = collection.count()
        if total == 0:
            self._seed_sync(force=False)
            total = collection.count()
            if total == 0:
                return []

        filters: List[Dict[str, Any]] = []
        if disease_id:
            filters.append({"disease_id": disease_id.strip().lower()})
        if section:
            filters.append({"section": section.strip().lower()})

        where_clause: Optional[Dict[str, Any]] = None
        if len(filters) == 1:
            where_clause = filters[0]
        elif len(filters) > 1:
            where_clause = {"$and": filters}

        query_kwargs: Dict[str, Any] = {
            "query_texts": [query],
            "n_results": min(max(top_k, 1), total),
            "include": ["documents", "metadatas", "distances"],
        }
        if where_clause:
            query_kwargs["where"] = where_clause

        raw = collection.query(**query_kwargs)

        ids_list = (raw.get("ids") or [[]])[0]
        docs_list = (raw.get("documents") or [[]])[0]
        metas_list = (raw.get("metadatas") or [[]])[0]
        dists_list = (raw.get("distances") or [[]])[0]

        results: List[Dict[str, Any]] = []
        for doc_id, doc_text, meta, dist in zip(ids_list, docs_list, metas_list, dists_list):
            meta = meta or {}
            distance_val = float(dist) if dist is not None else 1.0
            relevance_score = round(max(0.0, min(1.0, 1.0 - distance_val)), 4)
            results.append(
                {
                    "id": doc_id,
                    "content": doc_text,
                    "relevance_score": relevance_score,
                    "disease_id": meta.get("disease_id"),
                    "disease_name": meta.get("disease_name"),
                    "section": meta.get("section"),
                    "source": meta.get("source"),
                    "age_group": meta.get("age_group"),
                    "evidence_level": meta.get("evidence_level"),
                }
            )
        return results

    async def search_guidelines(
        self,
        query: str,
        top_k: int = 5,
        disease_id: Optional[str] = None,
        section: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Semptom veya ön tanı metnine göre en alakalı pediatrik kılavuz parçalarını döndürür."""
        return await asyncio.to_thread(
            self._search_sync,
            query,
            top_k,
            disease_id,
            section,
        )

    async def get_collection_count(self) -> int:
        def _count() -> int:
            return get_guidelines_collection(self.collection_name).count()

        return await asyncio.to_thread(_count)


rag_service = PediatricRAGService()
