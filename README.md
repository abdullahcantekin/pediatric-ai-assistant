# 🩺 Pediatrik AI Klinik Karar Destek Asistanı (Pediatric AI CDSS)

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Async_REST-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-7_Tables-4169E1?logo=postgresql&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-Ontology_Graph-008CC1?logo=neo4j&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG_Guidelines-FF6F00)
![HL7 FHIR](https://img.shields.io/badge/HL7_FHIR-R4_Bundle-E11D48)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Pediatrik acil ve poliklinik süreçleri için geliştirilmiş; **Hibrit Neuro-Symbolic Yapay Zeka**, **çoklu veritabanı mimarisi (PostgreSQL + ChromaDB + Neo4j)** ve **rol tabanlı çift taraflı arayüz (Hekim Kokpiti + Hasta/Ebeveyn Portalı)** sunan uçtan uca bir Klinik Karar Destek Sistemi (CDSS).

---

## 🎯 Mimari Yaklaşım: Neden Hibrit & Çoklu Veritabanı?

Tıbbi karar süreçlerinde tek başına bir Büyük Dil Modeli (LLM) kullanmak halüsinasyon (yanlış doz veya uydurma tanı) riski taşır. Bu projede verinin doğasına göre **3 farklı veritabanı** ve **deterministik + yapay zeka hibrit karar motoru** birlikte kullanılmıştır:

| Veritabanı | Türü | Sistemdeki Görevi |
| :--- | :--- | :--- |
| **PostgreSQL** *(Async SQLAlchemy)* | İlişkisel DB | 7 ana tabloyu tutar: `patients`, `consultations`, `multimodal_analyses`, `cds_reports`, `approved_care_plans`, `home_care_logs`, `portal_messages`. |
| **ChromaDB** | Vektör DB *(RAG)* | Pediatrik klinik kılavuzları (AAP, NICE, PIDS/IDSA, WHO) vektör olarak saklar; bulgularla anlamsal olarak örtüşen kanıt düzeyli pasajları ve kırmızı bayrak uyarılarını getirir. |
| **Neo4j** | Graf DB *(Ontoloji)* | `Hastalık → Semptom → İlaç → Alerji / Yaş / mg-kg Dozaj` ilişkilerini modeller. Kilo bazlı güvenli dozaj hesaplar ve alerji/çapraz reaksiyon kontrendikasyonlarını bloke eder. |

---

## ✨ Öne Çıkan Özellikler

### 1. Hekim Kokpiti (Calm Clinical UI — Koyu Tema)
* **Canlı PEWS Triyaj Motoru:** Yaşa duyarlı vital bulgularla (nabız, solunum, SpO₂, kapiller dolum, solunum çabası, bilinç) anlık Pediatrik Erken Uyarı Skoru ve trend takibi.
* **3 Slotlu Çok Modlu (Multimodal) Analiz:**
  * **Solunum / Öksürük Sesi (`WAV/MP3`):** Süre, RMS enerji, baskın frekans (Hz) ve akustik sınıflandırma.
  * **Döküntü / Boğaz Klinik Fotoğrafı (`JPEG/PNG`):** Eritem (kızarıklık) oranı ve lezyon kontrast analizi.
  * **Radyoloji (`Akciğer Röntgeni / MR`):** Ortalama yoğunluk, opasite/infiltrasyon oranı (%) ve sağ/sol akciğer lateralite asimetrisi.
* **Açıklanabilir Yapay Zeka (XAI — Grad-CAM Overlay):** Radyoloji ve klinik fotoğraflarda odaklanılan opasite/eritem bölgelerini OpenCV `COLORMAP_JET` ısı haritası olarak görüntünün üzerinde şeffaf katman halinde görselleştirir (`focus_regions`).
* **ONNX Çıkarım Altyapısı:** `ml_models/` dizininde ONNX modelleri bulunduğunda `onnxruntime` ile çıkarım yapar; model bulunmadığında deterministik sinyal/görüntü metrikleriyle `hybrid_signal_fallback` modunda kesintisiz çalışır.
* **5 Kaynaklı Karar Raporu & SOAP Epikriz:** Ayırıcı tanı olasılıkları, Neo4j kilo bazlı dozaj ve alerji engelleme tablosu, ChromaDB kılavuz atıfları ve tek tıkla kopyalanabilir SOAP epikriz metni.
* **HL7 FHIR R4 Dışa Aktarım (HBYS Entegrasyonu):** `Patient`, LOINC kodlu `Observation` ve `MedicationRequest` kaynaklarını uluslararası HL7 FHIR R4 `Bundle` JSON formatında dışa aktarır (Kopyala / `.json` İndir).
* **Büyüme Eğrisi (WHO / Neyzi) & Aşı Takvimi:** Yaşa ve cinsiyete göre ağırlık/boy persentil bantları, VKİ değerlendirmesi ve T.C. Sağlık Bakanlığı pediatrik aşı takvimi hatırlatıcısı.

### 2. Hasta & Ebeveyn Portalı (Etkileşimli & İzole)
* **Rol Tabanlı Güvenlik (RBAC + JWT):** Ebeveynler kendilerine tanımlı erişim koduyla (`DENIZ-18`, `ALİ-18` vb.) yalnızca kendi çocuğunun verilerine erişebilir; hekim ekranı ve diğer hastalar tamamen kilitlidir.
* **Doktor Onaylı Reçete & İlaç Takvimi:** Ebeveyn diline sadeleştirilmiş kullanım talimatları, kırmızı alerji uyarıları ve etkileşimli `✓ İçirildi` doz onay butonları.
* **Evde Takip & Acil Uyarı Bildirimi:** Ateş günlüğü (`°C`), genel durum takibi, kırmızı bayrak belirti kontrolü ve hekim panelinde anlık kırmızı uyarı yakan `Evde Acil Belirti Var` bildirimi.
* **Ön Muayene Medya Yükleme & Mesajlaşma:** Ebeveynin evden öksürük sesi, döküntü fotoğrafı veya dış merkez röntgen göndermesi ve hekimle kısa soru-yanıt mesajlaşması.

---

## 🚀 Hızlı Başlangıç

### 1. Docker Servislerini Başlat (PostgreSQL & Neo4j)
```bash
docker compose up -d