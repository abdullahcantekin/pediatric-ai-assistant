import base64
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
from PIL import Image


def generate_xai_heatmap(
    file_path: Path,
    modality_subtype: str = "clinical_photo",
) -> Dict[str, Any]:
    """
    Radyoloji (yüksek opasite/infiltrasyon) veya klinik fotoğraf (yüksek eritem/kızarıklık)
    üzerinde Grad-CAM tarzı COLORMAP_JET ısı haritası (addWeighted overlay) üretir.
    """
    with Image.open(file_path) as img:
        rgb_img = img.convert("RGB")
        w, h = rgb_img.size
        max_dim = 384
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            rgb_img = rgb_img.resize((max(1, int(w * scale)), max(1, int(h * scale))))
        rgb_arr = np.asarray(rgb_img, dtype=np.float32)

    orig_bgr = cv2.cvtColor(rgb_arr.astype(np.uint8), cv2.COLOR_RGB2BGR)
    hh, ww = rgb_arr.shape[:2]

    focus_regions: List[str] = []

    if modality_subtype == "radiology":
        gray = 0.299 * rgb_arr[:, :, 0] + 0.587 * rgb_arr[:, :, 1] + 0.114 * rgb_arr[:, :, 2]
        # Bazal yoğunluğun üzerindeki parlak opasite/infiltrasyon bölgelerini vurgula
        baseline = float(np.percentile(gray, 45))
        salience = np.clip(gray - baseline, 0.0, 255.0)
        salience = cv2.GaussianBlur(salience, (21, 21), 0)

        max_val = float(np.max(salience))
        norm_map = (salience / max_val * 255.0).astype(np.uint8) if max_val > 1e-5 else np.zeros((hh, ww), dtype=np.uint8)

        # 4 akciğer kadranında (radyolojik bakışta sol taraf = sağ akciğer) odak tespiti
        mid_y, mid_x = hh // 2, ww // 2
        quadrants = [
            ("Sağ üst zon", norm_map[:mid_y, :mid_x]),
            ("Sağ alt zon", norm_map[mid_y:, :mid_x]),
            ("Sol üst zon", norm_map[:mid_y, mid_x:]),
            ("Sol alt zon", norm_map[mid_y:, mid_x:]),
        ]
        scored = [
            (name, round(float(np.mean(region >= 150) * 100.0), 1), float(np.mean(region)))
            for name, region in quadrants
            if region.size > 0
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        for name, hot_pct, mean_val in scored[:2]:
            if hot_pct >= 8.0 or mean_val >= 95.0:
                focus_regions.append(f"{name} — yüksek opasite odağı (%{hot_pct})")
        if not focus_regions:
            focus_regions.append("Belirgin fokal opasite yoğunlaşması saptanmadı (yaygın düşük aktivasyon)")
    else:
        # Klinik fotoğraf (döküntü/boğaz): kızarıklık/eritem aktivasyon haritası
        r = rgb_arr[:, :, 0]
        g = rgb_arr[:, :, 1]
        b = rgb_arr[:, :, 2]
        denom = r + g + b + 1e-6
        redness = np.clip(((r - g) / denom) - 0.05, 0.0, 1.0)
        salience = cv2.GaussianBlur(redness, (19, 19), 0)

        max_val = float(np.max(salience))
        norm_map = (salience / max_val * 255.0).astype(np.uint8) if max_val > 1e-5 else np.zeros((hh, ww), dtype=np.uint8)

        mid_y, mid_x = hh // 2, ww // 2
        quadrants = [
            ("Üst-sol bölge", norm_map[:mid_y, :mid_x]),
            ("Üst-sağ bölge", norm_map[:mid_y, mid_x:]),
            ("Alt-sol bölge", norm_map[mid_y:, :mid_x]),
            ("Alt-sağ bölge", norm_map[mid_y:, mid_x:]),
        ]
        scored = [
            (name, round(float(np.mean(region >= 145) * 100.0), 1), float(np.mean(region)))
            for name, region in quadrants
            if region.size > 0
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        for name, hot_pct, mean_val in scored[:2]:
            if hot_pct >= 8.0 or mean_val >= 85.0:
                focus_regions.append(f"{name} — eritem/kızarıklık odağı (%{hot_pct})")
        if not focus_regions:
            focus_regions.append("Yaygın düşük eritem aktivasyonu (belirgin fokal lezyon odağı yok)")

    heatmap_bgr = cv2.applyColorMap(norm_map, cv2.COLORMAP_JET)
    overlay_bgr = cv2.addWeighted(orig_bgr, 0.58, heatmap_bgr, 0.42, 0)

    ok, png_buf = cv2.imencode(".png", overlay_bgr)
    if not ok:
        raise RuntimeError("XAI ısı haritası PNG olarak kodlanamadı.")

    b64_str = base64.b64encode(png_buf.tobytes()).decode("ascii")
    return {
        "heatmap_base64": f"data:image/png;base64,{b64_str}",
        "focus_regions": focus_regions,
    }
