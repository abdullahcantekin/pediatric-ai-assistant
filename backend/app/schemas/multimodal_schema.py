from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AudioFeatureMetrics(BaseModel):
    duration_seconds: float = Field(..., description="Ses kaydı süresi (saniye)")
    sample_rate_hz: int = Field(..., description="Örnekleme hızı (Hz)")
    channels: int = Field(..., description="Kanal sayısı (1=mono, 2=stereo)")
    rms_energy: Optional[float] = Field(None, description="Normalize RMS akustik enerji")
    zero_crossing_rate: Optional[float] = Field(None, description="Sıfır geçiş oranı (ZCR)")
    dominant_frequency_hz: Optional[float] = Field(None, description="Spektral baskın frekans (Hz)")
    spectral_centroid_hz: Optional[float] = Field(None, description="Spektral ağırlık merkezi (Hz)")
    band_energy_ratio: Dict[str, float] = Field(
        default_factory=dict,
        description="Düşük (<300Hz), orta (300-1000Hz) ve yüksek (>1000Hz) bant enerji oranları",
    )


class InferenceProbabilities(BaseModel):
    pneumonia_prob: float
    croup_stridor_prob: float
    normal_prob: float


class InferenceInfo(BaseModel):
    inference_engine: str = Field(..., description="'onnx_runtime' veya 'hybrid_signal_fallback'")
    model_file: str
    probabilities: InferenceProbabilities


class AudioAnalysisResult(BaseModel):
    filename: str
    file_path: str
    file_size_kb: float
    decoder_mode: str
    metrics: AudioFeatureMetrics
    acoustic_profile: str
    possible_patterns: List[str] = Field(default_factory=list)
    signal_quality: str
    clinical_note: str
    inference_info: Optional[InferenceInfo] = None


class ImageFeatureMetrics(BaseModel):
    width: int
    height: int
    aspect_ratio: float
    color_mode: str
    brightness_mean: float = Field(..., description="Ortalama parlaklık (0-255)")
    contrast_score: float = Field(..., description="Normalize RMS kontrast skoru")
    erythema_index: float = Field(..., description="Kızarıklık / eritem renk indeksi (0-1)")
    erythema_area_percent: float = Field(..., description="Belirgin eritemli piksel alanı (%)")
    texture_edge_density: float = Field(..., description="Kenar/doku yoğunluğu (lezyon sınır profili)")


class RadiologyFeatureMetrics(BaseModel):
    mean_density: float = Field(..., description="Ortalama radyolojik yoğunluk (0-255)")
    opacity_area_percent: float = Field(..., description="Opasite / infiltrasyon alanı oranı (%)")
    right_field_opacity_percent: float = Field(..., description="Sağ akciğer alanı opasite oranı (%)")
    left_field_opacity_percent: float = Field(..., description="Sol akciğer alanı opasite oranı (%)")
    laterality_asymmetry: float = Field(..., description="Sağ-sol alan yoğunluk asimetrisi (0-1)")
    opacity_level: str = Field(..., description="'low', 'moderate' veya 'high'")
    dominant_region: str = Field(..., description="Baskın tutulum bölgesi")


class VisionLLMOutput(BaseModel):
    provider: str
    enabled: bool
    summary: str
    extra: Optional[Dict[str, Any]] = None


class ImageAnalysisResult(BaseModel):
    filename: str
    file_path: str
    file_size_kb: float
    modality_subtype: str = Field(default="clinical_photo", description="'clinical_photo' veya 'radiology'")
    metrics: ImageFeatureMetrics
    radiology_metrics: Optional[RadiologyFeatureMetrics] = None
    erythema_level: str
    possible_patterns: List[str] = Field(default_factory=list)
    clinical_note: str
    vision_llm: VisionLLMOutput
    heatmap_base64: Optional[str] = Field(default=None, description="XAI Grad-CAM ısı haritası (data:image/png;base64,...)")
    focus_regions: List[str] = Field(default_factory=list, description="XAI odak bölgeleri")
    inference_info: Optional[InferenceInfo] = None


class MultimodalAnalyzeResponse(BaseModel):
    analysis_id: int
    consultation_id: int
    audio_files_count: int
    image_files_count: int
    audio_findings: List[AudioAnalysisResult] = Field(default_factory=list)
    image_findings: List[ImageAnalysisResult] = Field(default_factory=list)
    clinical_summary: str
    created_at: datetime

    class Config:
        from_attributes = True
