import asyncio
import logging
import math
import shutil
import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.fft import rfft, rfftfreq
from scipy.io import wavfile

from app.services.onnx_inference import run_audio_inference, run_image_inference
from app.services.xai_service import generate_xai_heatmap

logger = logging.getLogger(__name__)

# Varsayılan yükleme dizinleri (multimodal.py ile uyumlu)
DEFAULT_UPLOAD_DIR = Path("uploads")
AUDIO_EXTENSIONS = {".wav", ".mp3"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class BaseVisionProvider(ABC):
    """İleride harici Vision-LLM veya yerel ViT modeli bağlamak için soyut arayüz."""

    provider_name: str = "base"

    @abstractmethod
    async def analyze_image(
        self,
        image_path: Path,
        clinical_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Görseli analiz edip yapılandırılmış klinik gözlem sözlüğü döndürür."""


class DefaultLocalVisionProvider(BaseVisionProvider):
    """Vision-LLM aktif değilken yerel CV özellik çıkarımının aktif olduğunu bildirir."""

    provider_name: str = "local_cv_only"

    async def analyze_image(
        self,
        image_path: Path,
        clinical_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "enabled": False,
            "summary": (
                "Harici Vision-LLM bağlı değil; sonuçlar yerel renk/eritem ve doku "
                "özellik çıkarım motoru ile üretildi."
            ),
        }


# MPEG1 Layer III (MP3) bitrate ve sample rate tabloları (pure-Python fallback)
_MPEG1_L3_BITRATES = [
    0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0
]
_MPEG2_L3_BITRATES = [
    0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0
]
_MPEG1_SAMPLERATES = [44100, 48000, 32000, 0]
_MPEG2_SAMPLERATES = [22050, 24000, 16000, 0]


def _parse_mp3_frames(file_path: Path) -> Dict[str, Any]:
    """Harici decoder olmadığında MP3 başlıklarını okuyarak süre, bitrate ve frame profili çıkarır."""
    data = file_path.read_bytes()
    size_bytes = len(data)
    offset = 0

    # ID3v2 etiketi varsa atla
    if size_bytes >= 10 and data[:3] == b"ID3":
        tag_size = (
            ((data[6] & 0x7F) << 21)
            | ((data[7] & 0x7F) << 14)
            | ((data[8] & 0x7F) << 7)
            | (data[9] & 0x7F)
        )
        offset = 10 + tag_size

    frame_count = 0
    total_duration = 0.0
    bitrates: List[int] = []
    sample_rate = 0
    channels = 1

    while offset + 4 <= size_bytes:
        b0, b1, b2, b3 = data[offset], data[offset + 1], data[offset + 2], data[offset + 3]
        if b0 == 0xFF and (b1 & 0xE0) == 0xE0:
            version_bits = (b1 >> 3) & 0x03
            layer_bits = (b1 >> 1) & 0x03
            bitrate_idx = (b2 >> 4) & 0x0F
            sr_idx = (b2 >> 2) & 0x03
            padding = (b2 >> 1) & 0x01
            channel_mode = (b3 >> 6) & 0x03

            if layer_bits == 1 and bitrate_idx not in (0, 15) and sr_idx != 3:
                if version_bits == 3:  # MPEG 1
                    br = _MPEG1_L3_BITRATES[bitrate_idx]
                    sr = _MPEG1_SAMPLERATES[sr_idx]
                    samples_per_frame = 1152
                else:  # MPEG 2 / 2.5
                    br = _MPEG2_L3_BITRATES[bitrate_idx]
                    sr = _MPEG2_SAMPLERATES[sr_idx]
                    samples_per_frame = 576

                if br > 0 and sr > 0:
                    frame_len = int((samples_per_frame / 8.0) * (br * 1000) / sr) + padding
                    if frame_len >= 4 and offset + frame_len <= size_bytes:
                        frame_count += 1
                        total_duration += samples_per_frame / float(sr)
                        bitrates.append(br)
                        sample_rate = sr
                        channels = 1 if channel_mode == 3 else 2
                        offset += frame_len
                        continue
        offset += 1

    avg_bitrate = round(float(np.mean(bitrates)), 1) if bitrates else 128.0
    if total_duration <= 0.0 and size_bytes > 0:
        total_duration = (size_bytes * 8.0) / (avg_bitrate * 1000.0)

    # Bayt entropisi / dinamik yoğunluk göstergesi (PCM olmadan kaba akustik aktivite tahmini)
    sample_slice = np.frombuffer(data[min(offset, size_bytes) - min(size_bytes, 65536):], dtype=np.uint8)
    byte_std = float(np.std(sample_slice) / 128.0) if sample_slice.size > 0 else 0.0

    return {
        "duration_seconds": round(total_duration, 2),
        "sample_rate_hz": sample_rate or 44100,
        "channels": channels,
        "bitrate_kbps": avg_bitrate,
        "frame_count": frame_count,
        "estimated_activity": round(min(1.0, byte_std), 4),
    }


def _decode_mp3_with_ffmpeg(file_path: Path) -> Optional[Tuple[int, np.ndarray]]:
    """Sistemde ffmpeg kuruluysa MP3'ü geçici WAV'a çevirip PCM sinyali döndürür."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
            tmp_path = tmp.name
        proc = subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(file_path), "-ac", "1", "-ar", "16000", tmp_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0 and Path(tmp_path).exists():
            sr, samples = wavfile.read(tmp_path)
            Path(tmp_path).unlink(missing_ok=True)
            return sr, samples
        Path(tmp_path).unlink(missing_ok=True)
    except Exception as exc:
        logger.debug("ffmpeg ile MP3 çözümlenemedi (%s): %s", file_path.name, exc)
    return None


def _normalize_pcm(samples: np.ndarray) -> Tuple[np.ndarray, int]:
    """PCM dizisini mono float64 [-1.0, 1.0] aralığına dönüştürür."""
    channels = 1 if samples.ndim == 1 else samples.shape[1]
    if samples.ndim > 1:
        mono = samples.mean(axis=1)
    else:
        mono = samples.astype(np.float64)

    if np.issubdtype(samples.dtype, np.integer):
        info = np.iinfo(samples.dtype)
        max_abs = float(max(abs(info.min), info.max))
        mono = mono / max_abs if max_abs > 0 else mono
    else:
        mono = mono.astype(np.float64)
        peak = float(np.max(np.abs(mono))) if mono.size > 0 else 1.0
        if peak > 1.0:
            mono = mono / peak

    return mono, channels


def _classify_audio_profile(
    dominant_hz: Optional[float],
    zcr: Optional[float],
    rms: Optional[float],
    band_ratios: Dict[str, float],
) -> Dict[str, Any]:
    """Akustik özelliklere göre pediatrik solunum/öksürük ön değerlendirme etiketi üretir."""
    if dominant_hz is None or rms is None:
        return {
            "acoustic_profile": "mp3_metadata_only",
            "clinical_note": (
                "MP3 dosyası başlık/süre seviyesinde işlendi (tam spektral PCM analizi için "
                "WAV formatı veya sistemde ffmpeg önerilir). Hekim oskültasyon doğrulaması gereklidir."
            ),
            "possible_patterns": ["Solunum / öksürük kaydı mevcut — spektral analiz için WAV önerilir"],
            "signal_quality": "limited",
        }

    if rms < 0.005:
        return {
            "acoustic_profile": "low_signal_or_silence",
            "clinical_note": "Ses kaydı enerji seviyesi çok düşük; steteskop/mikrofon teması kontrol edilmelidir.",
            "possible_patterns": ["Yetersiz akustik sinyal"],
            "signal_quality": "poor",
        }

    patterns: List[str] = []
    low_ratio = band_ratios.get("low_under_300hz", 0.0)
    mid_ratio = band_ratios.get("mid_300_1000hz", 0.0)
    high_ratio = band_ratios.get("high_over_1000hz", 0.0)

    if 400 <= dominant_hz <= 1600 and (mid_ratio + high_ratio) >= 0.55:
        patterns.append("Orta-yüksek frekanslı tonal bileşen (hışıltı/wheezing veya stridor açısından değerlendirilmeli)")
        profile = "high_pitched_tonal_respiratory"
    elif 120 <= dominant_hz < 400 and low_ratio >= 0.40:
        patterns.append("Düşük-orta frekanslı patlayıcı/rezonan profil (havlar tarzda öksürük veya kalın sekresyon ile uyumlu olabilir)")
        profile = "low_mid_cough_or_barking"
    elif (zcr or 0.0) > 0.15 and high_ratio >= 0.45:
        patterns.append("Yüksek sıfır geçişli geniş bant gürültü/ince ral veya ağlama profili")
        profile = "broadband_high_zcr"
    else:
        patterns.append("Standart solunum/ortam akustik profili (belirgin patolojik tonal pik saptanmadı)")
        profile = "non_specific_respiratory"

    return {
        "acoustic_profile": profile,
        "clinical_note": (
            f"Baskın frekans {dominant_hz:.1f} Hz, RMS enerji {rms:.4f}. "
            "Bu çıktı ön akustik tarama niteliğindedir; kesin tanı için fizik muayene ve oskültasyon esastır."
        ),
        "possible_patterns": patterns,
        "signal_quality": "good" if rms >= 0.02 else "moderate",
    }


def _analyze_audio_sync(file_path: Path) -> Dict[str, Any]:
    ext = file_path.suffix.lower()
    file_size_kb = round(file_path.stat().st_size / 1024.0, 2)

    pcm_data: Optional[Tuple[int, np.ndarray]] = None
    decoder_mode = "wav_pcm"

    if ext == ".wav":
        sr, samples = wavfile.read(str(file_path))
        pcm_data = (int(sr), samples)
    elif ext == ".mp3":
        pcm_data = _decode_mp3_with_ffmpeg(file_path)
        decoder_mode = "mp3_ffmpeg_pcm" if pcm_data else "mp3_header_fallback"

    if pcm_data is not None:
        sr, raw_samples = pcm_data
        mono, channels = _normalize_pcm(raw_samples)
        n = mono.size
        duration_sec = round(n / float(sr), 2) if sr > 0 else 0.0

        rms_energy = round(float(np.sqrt(np.mean(mono ** 2))), 5) if n > 0 else 0.0
        zero_crossings = int(np.sum(np.abs(np.diff(np.signbit(mono))))) if n > 1 else 0
        zcr = round(zero_crossings / float(max(n - 1, 1)), 5)

        # FFT spektral analiz (en fazla ilk 30 saniyeyi analiz et)
        max_samples = min(n, sr * 30)
        segment = mono[:max_samples]
        if segment.size > 0:
            window = np.hanning(segment.size)
            spectrum = np.abs(rfft(segment * window))
            freqs = rfftfreq(segment.size, d=1.0 / sr)

            # DC bileşeni (<30 Hz) dışla
            valid_mask = freqs >= 30.0
            valid_freqs = freqs[valid_mask]
            valid_spec = spectrum[valid_mask]

            if valid_spec.size > 0 and float(np.sum(valid_spec)) > 0:
                dominant_hz = round(float(valid_freqs[int(np.argmax(valid_spec))]), 2)
                spectral_centroid_hz = round(
                    float(np.sum(valid_freqs * valid_spec) / np.sum(valid_spec)), 2
                )
                power = valid_spec ** 2
                total_power = float(np.sum(power)) + 1e-12
                band_ratios = {
                    "low_under_300hz": round(float(np.sum(power[valid_freqs < 300.0]) / total_power), 4),
                    "mid_300_1000hz": round(
                        float(np.sum(power[(valid_freqs >= 300.0) & (valid_freqs < 1000.0)]) / total_power),
                        4,
                    ),
                    "high_over_1000hz": round(float(np.sum(power[valid_freqs >= 1000.0]) / total_power), 4),
                }
            else:
                dominant_hz = 0.0
                spectral_centroid_hz = 0.0
                band_ratios = {"low_under_300hz": 0.0, "mid_300_1000hz": 0.0, "high_over_1000hz": 0.0}
        else:
            dominant_hz = 0.0
            spectral_centroid_hz = 0.0
            band_ratios = {"low_under_300hz": 0.0, "mid_300_1000hz": 0.0, "high_over_1000hz": 0.0}

        assessment = _classify_audio_profile(dominant_hz, zcr, rms_energy, band_ratios)
        return {
            "filename": file_path.name,
            "file_path": str(file_path),
            "file_size_kb": file_size_kb,
            "decoder_mode": decoder_mode,
            "metrics": {
                "duration_seconds": duration_sec,
                "sample_rate_hz": sr,
                "channels": channels,
                "rms_energy": rms_energy,
                "zero_crossing_rate": zcr,
                "dominant_frequency_hz": dominant_hz,
                "spectral_centroid_hz": spectral_centroid_hz,
                "band_energy_ratio": band_ratios,
            },
            **assessment,
        }

    # MP3 fallback (ffmpeg yokken)
    mp3_info = _parse_mp3_frames(file_path)
    assessment = _classify_audio_profile(None, None, None, {})
    return {
        "filename": file_path.name,
        "file_path": str(file_path),
        "file_size_kb": file_size_kb,
        "decoder_mode": decoder_mode,
        "metrics": {
            "duration_seconds": mp3_info["duration_seconds"],
            "sample_rate_hz": mp3_info["sample_rate_hz"],
            "channels": mp3_info["channels"],
            "rms_energy": None,
            "zero_crossing_rate": None,
            "dominant_frequency_hz": None,
            "spectral_centroid_hz": None,
            "band_energy_ratio": {},
        },
        **assessment,
    }


def _infer_image_subtype(file_path: Path, explicit_subtype: Optional[str] = None) -> str:
    if explicit_subtype in {"clinical_photo", "radiology"}:
        return explicit_subtype
    name_lower = file_path.name.lower()
    if any(tok in name_lower for tok in ("_radiology_", "radiology", "xray", "x-ray", "rontgen", "röntgen", "mri", "ct_")):
        return "radiology"
    return "clinical_photo"


def _analyze_radiology_sync(file_path: Path) -> Dict[str, Any]:
    """Akciğer röntgeni / MR görüntüleri için opasite, yoğunluk ve sol-sağ asimetri ön analizi."""
    file_size_kb = round(file_path.stat().st_size / 1024.0, 2)

    with Image.open(file_path) as img:
        orig_mode = img.mode
        width, height = img.size
        gray_img = img.convert("L")
        max_dim = 512
        if max(width, height) > max_dim:
            scale = max_dim / float(max(width, height))
            resized = gray_img.resize((int(width * scale), int(height * scale)))
        else:
            resized = gray_img

        gray = np.asarray(resized, dtype=np.float32)

    h, w = gray.shape
    brightness_mean = round(float(np.mean(gray)), 2)
    contrast_score = round(float(np.std(gray) / 128.0), 4)

    gray_u8 = np.clip(gray, 0, 255).astype(np.uint8)
    edges = cv2.Canny(gray_u8, 50, 140)
    edge_density = round(float(np.mean(edges > 0)), 4)

    # Merkezi akciğer/göğüs ROI (üst/alt %15 ve kenar %10 dışlanarak)
    y1, y2 = int(h * 0.15), int(h * 0.85)
    x1, x2 = int(w * 0.10), int(w * 0.90)
    roi = gray[y1:y2, x1:x2] if (y2 > y1 and x2 > x1) else gray
    mid_x = roi.shape[1] // 2

    # Radyolojik bakışta görüntünün sol yarısı hastanın sağ akciğeri, sağ yarısı sol akciğeridir
    right_lung = roi[:, :mid_x] if mid_x > 0 else roi
    left_lung = roi[:, mid_x:] if mid_x > 0 else roi

    right_mean = float(np.mean(right_lung))
    left_mean = float(np.mean(left_lung))
    asymmetry = round(abs(right_mean - left_mean) / 255.0, 4)

    # Opasite / infiltrasyon eşiği (parlak/yoğun alanlar)
    opacity_threshold = max(145.0, brightness_mean + 22.0)
    opacity_area_pct = round(float(np.mean(roi >= opacity_threshold) * 100.0), 2)
    right_opacity_pct = round(float(np.mean(right_lung >= opacity_threshold) * 100.0), 2)
    left_opacity_pct = round(float(np.mean(left_lung >= opacity_threshold) * 100.0), 2)

    if right_opacity_pct - left_opacity_pct >= 6.0:
        dominant_side = "sağ akciğer alanında"
    elif left_opacity_pct - right_opacity_pct >= 6.0:
        dominant_side = "sol akciğer alanında"
    else:
        dominant_side = "bilateral akciğer alanlarında"

    patterns: List[str] = []
    if opacity_area_pct >= 18.0 or asymmetry >= 0.08:
        opacity_level = "high"
        finding_headline = f"Radyoloji Ön Analizi: {dominant_side.capitalize()} opasite artışı saptandı"
        patterns.append(f"{finding_headline} (opasite alanı %{opacity_area_pct}, sol/sağ asimetri {asymmetry:.2f}).")
        patterns.append("Pnömoni/infiltrasyon veya plevral efüzyon açısından radyoloji ve hekim doğrulaması önerilir.")
    elif opacity_area_pct >= 8.0:
        opacity_level = "moderate"
        finding_headline = f"Radyoloji Ön Analizi: {dominant_side.capitalize()} hafif-orta düzeyde yoğunluk artışı izlendi"
        patterns.append(f"{finding_headline} (opasite alanı %{opacity_area_pct}).")
    else:
        opacity_level = "low"
        finding_headline = "Radyoloji Ön Analizi: Belirgin fokal opasite/infiltrasyon artışı saptanmadı"
        patterns.append(finding_headline)

    clinical_note = (
        f"{finding_headline}. Ortalama yoğunluk: {brightness_mean:.1f}/255, kontrast: {contrast_score:.2f}, "
        f"sağ/sol opasite: %{right_opacity_pct} / %{left_opacity_pct}. "
        "Bu çıktı otomatik görüntü ön işleme özetidir; kesin radyolojik yorum hekim/radyolog tarafından yapılmalıdır."
    )

    return {
        "filename": file_path.name,
        "file_path": str(file_path),
        "file_size_kb": file_size_kb,
        "modality_subtype": "radiology",
        "metrics": {
            "width": width,
            "height": height,
            "aspect_ratio": round(width / float(max(height, 1)), 2),
            "color_mode": orig_mode,
            "brightness_mean": brightness_mean,
            "contrast_score": contrast_score,
            "erythema_index": 0.0,
            "erythema_area_percent": 0.0,
            "texture_edge_density": edge_density,
        },
        "radiology_metrics": {
            "mean_density": brightness_mean,
            "opacity_area_percent": opacity_area_pct,
            "right_field_opacity_percent": right_opacity_pct,
            "left_field_opacity_percent": left_opacity_pct,
            "laterality_asymmetry": asymmetry,
            "opacity_level": opacity_level,
            "dominant_region": dominant_side,
        },
        "erythema_level": f"radiology_opacity_{opacity_level}",
        "possible_patterns": patterns,
        "clinical_note": clinical_note,
    }


def _analyze_image_sync(file_path: Path, modality_subtype: Optional[str] = None) -> Dict[str, Any]:
    subtype = _infer_image_subtype(file_path, modality_subtype)
    if subtype == "radiology":
        return _analyze_radiology_sync(file_path)

    file_size_kb = round(file_path.stat().st_size / 1024.0, 2)

    with Image.open(file_path) as img:
        orig_mode = img.mode
        width, height = img.size
        rgb_img = img.convert("RGB")
        # Hızlı ve tutarlı analiz için çok büyük görselleri küçült
        max_dim = 512
        if max(width, height) > max_dim:
            scale = max_dim / float(max(width, height))
            resized = rgb_img.resize((int(width * scale), int(height * scale)))
        else:
            resized = rgb_img

        rgb_arr = np.asarray(resized, dtype=np.float32)

    r = rgb_arr[:, :, 0]
    g = rgb_arr[:, :, 1]
    b = rgb_arr[:, :, 2]

    # 1. Kızarıklık / Eritem İndeksi: normal cilt bazalının üzerindeki kırmızı baskınlığı
    denom = r + g + b + 1e-6
    redness_map = (r - g) / denom
    erythema_index = round(float(np.clip(np.mean(np.maximum(redness_map - 0.06, 0.0)), 0.0, 1.0)), 4)

    # Belirgin eritemli piksel alanı (%) — normal cilt tonunu dışlayacak eşikler
    erythema_mask = (r > 120.0) & ((r - g) > 45.0) & ((r - b) > 40.0)
    erythema_area_pct = round(float(np.mean(erythema_mask) * 100.0), 2)

    # 2. Parlaklık ve RMS Kontrast (lezyon sınır/kontrast profili)
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    brightness_mean = round(float(np.mean(gray)), 2)
    contrast_score = round(float(np.std(gray) / 128.0), 4)

    # 3. Doku / Kenar Yoğunluğu (OpenCV Canny)
    gray_u8 = np.clip(gray, 0, 255).astype(np.uint8)
    edges = cv2.Canny(gray_u8, 60, 150)
    edge_density = round(float(np.mean(edges > 0)), 4)

    # Klinik ön değerlendirme (deterministik ön tarama)
    patterns: List[str] = []
    if erythema_area_pct >= 18.0 or erythema_index >= 0.12:
        erythema_level = "high"
        patterns.append("Belirgin eritem/kızarıklık yoğunluğu (makülopapüler döküntü, eksantem veya faringeal hiperemi açısından değerlendirilmeli)")
    elif erythema_area_pct >= 5.0 or erythema_index >= 0.06:
        erythema_level = "moderate"
        patterns.append("Orta düzeyde lokal kızarıklık/eritem profili")
    else:
        erythema_level = "low"
        patterns.append("Belirgin yaygın eritem saptanmadı")

    if contrast_score >= 0.45 and edge_density >= 0.08:
        patterns.append("Yüksek lezyon/doku kontrastı (sınırları belirgin lezyon, kabuklanma veya papüler yapı açısından incelenmeli)")

    clinical_note = (
        f"Görsel çözünürlüğü {width}x{height}, eritem alanı %{erythema_area_pct}, "
        f"kontrast skoru {contrast_score:.2f}. Bu analiz ön görsel özellik çıkarımıdır; "
        "dermatolojik/orofaringeal kesin değerlendirme hekim muayenesi ile yapılmalıdır."
    )

    return {
        "filename": file_path.name,
        "file_path": str(file_path),
        "file_size_kb": file_size_kb,
        "modality_subtype": "clinical_photo",
        "metrics": {
            "width": width,
            "height": height,
            "aspect_ratio": round(width / float(max(height, 1)), 2),
            "color_mode": orig_mode,
            "brightness_mean": brightness_mean,
            "contrast_score": contrast_score,
            "erythema_index": erythema_index,
            "erythema_area_percent": erythema_area_pct,
            "texture_edge_density": edge_density,
        },
        "radiology_metrics": None,
        "erythema_level": erythema_level,
        "possible_patterns": patterns,
        "clinical_note": clinical_note,
    }


class MultimodalAnalyzerService:
    """Yüklenen ses ve klinik görselleri analiz eden modüler çok modlu servis."""

    def __init__(
        self,
        upload_dir: Path = DEFAULT_UPLOAD_DIR,
        vision_provider: Optional[BaseVisionProvider] = None,
    ) -> None:
        self.upload_dir = upload_dir
        self.audio_dir = upload_dir / "audio"
        self.image_dir = upload_dir / "images"
        self.vision_provider = vision_provider or DefaultLocalVisionProvider()

    def _discover_files(self, consultation_id: int) -> Tuple[List[Path], List[Path]]:
        prefix = f"consultation_{consultation_id}_"
        audio_files: List[Path] = []
        image_files: List[Path] = []

        if self.audio_dir.exists():
            audio_files = sorted(
                p
                for p in self.audio_dir.iterdir()
                if p.is_file()
                and p.name.startswith(prefix)
                and p.suffix.lower() in AUDIO_EXTENSIONS
            )

        if self.image_dir.exists():
            image_files = sorted(
                p
                for p in self.image_dir.iterdir()
                if p.is_file()
                and p.name.startswith(prefix)
                and p.suffix.lower() in IMAGE_EXTENSIONS
            )

        return audio_files, image_files

    async def analyze_audio_file(self, file_path: Path) -> Dict[str, Any]:
        res = await asyncio.to_thread(_analyze_audio_sync, file_path)
        res["inference_info"] = await asyncio.to_thread(
            run_audio_inference,
            file_path,
            res.get("metrics") or {},
            res.get("acoustic_profile") or "",
        )
        return res

    async def analyze_image_file(
        self,
        file_path: Path,
        clinical_context: Optional[str] = None,
        modality_subtype: Optional[str] = None,
    ) -> Dict[str, Any]:
        cv_result = await asyncio.to_thread(_analyze_image_sync, file_path, modality_subtype)
        vision_llm_result = await self.vision_provider.analyze_image(file_path, clinical_context)
        cv_result["vision_llm"] = vision_llm_result

        resolved_subtype = cv_result.get("modality_subtype", "clinical_photo")
        try:
            xai_data = await asyncio.to_thread(generate_xai_heatmap, file_path, resolved_subtype)
            cv_result["heatmap_base64"] = xai_data["heatmap_base64"]
            cv_result["focus_regions"] = xai_data["focus_regions"]
        except Exception as exc:
            logger.warning("XAI ısı haritası üretilemedi (%s): %s", file_path.name, exc)
            cv_result["heatmap_base64"] = None
            cv_result["focus_regions"] = []

        cv_result["inference_info"] = await asyncio.to_thread(
            run_image_inference,
            file_path,
            resolved_subtype,
            cv_result.get("metrics") or {},
            cv_result.get("radiology_metrics"),
        )
        return cv_result

    async def analyze_consultation_media(
        self,
        consultation_id: int,
        clinical_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        audio_files, image_files = self._discover_files(consultation_id)

        audio_results: List[Dict[str, Any]] = []
        for af in audio_files:
            try:
                audio_results.append(await self.analyze_audio_file(af))
            except Exception as exc:
                logger.warning("Ses dosyası analiz hatası (%s): %s", af.name, exc)
                audio_results.append(
                    {
                        "filename": af.name,
                        "file_path": str(af),
                        "file_size_kb": round(af.stat().st_size / 1024.0, 2),
                        "decoder_mode": "error",
                        "metrics": {
                            "duration_seconds": 0.0,
                            "sample_rate_hz": 0,
                            "channels": 0,
                            "band_energy_ratio": {},
                        },
                        "acoustic_profile": "analysis_error",
                        "clinical_note": f"Ses dosyası işlenemedi: {exc}",
                        "possible_patterns": [],
                        "signal_quality": "error",
                    }
                )

        image_results: List[Dict[str, Any]] = []
        for imf in image_files:
            try:
                image_results.append(await self.analyze_image_file(imf, clinical_context))
            except Exception as exc:
                logger.warning("Görsel dosyası analiz hatası (%s): %s", imf.name, exc)
                image_results.append(
                    {
                        "filename": imf.name,
                        "file_path": str(imf),
                        "file_size_kb": round(imf.stat().st_size / 1024.0, 2),
                        "metrics": {
                            "width": 0,
                            "height": 0,
                            "aspect_ratio": 0.0,
                            "color_mode": "unknown",
                            "brightness_mean": 0.0,
                            "contrast_score": 0.0,
                            "erythema_index": 0.0,
                            "erythema_area_percent": 0.0,
                            "texture_edge_density": 0.0,
                        },
                        "erythema_level": "error",
                        "possible_patterns": [],
                        "clinical_note": f"Görsel işlenemedi: {exc}",
                        "vision_llm": {"provider": self.vision_provider.provider_name, "enabled": False, "summary": str(exc)},
                    }
                )

        # Birleşik klinik özet
        summary_parts: List[str] = []
        if audio_results:
            profiles = ", ".join(r["acoustic_profile"] for r in audio_results)
            summary_parts.append(f"{len(audio_results)} ses kaydı analiz edildi (profil: {profiles}).")
        if image_results:
            levels = ", ".join(r["erythema_level"] for r in image_results)
            summary_parts.append(f"{len(image_results)} klinik görsel analiz edildi (eritem düzeyi: {levels}).")
        if not summary_parts:
            summary_parts.append("Bu konsültasyon için yüklenmiş ses veya görsel dosyası bulunamadı.")

        return {
            "consultation_id": consultation_id,
            "audio_files_count": len(audio_results),
            "image_files_count": len(image_results),
            "audio_findings": audio_results,
            "image_findings": image_results,
            "clinical_summary": " ".join(summary_parts),
        }


multimodal_analyzer = MultimodalAnalyzerService()
