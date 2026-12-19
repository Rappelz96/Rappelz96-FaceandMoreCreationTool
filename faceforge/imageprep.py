"""Conservative, non-generative photo cleanup for low-resolution face inputs."""
import os
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from .photocheck import open_source_image
from .landmarks import detect

def enhance_photo(src, dst, performance=None):
    im = open_source_image(src)
    rgba = im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info)
    if rgba:
        original = im.convert('RGBA')
        rgb = original.convert('RGB')
    else:
        original = None
        rgb = im.convert('RGB')
    from .performance import photo_median
    filtered, _ = photo_median(np.asarray(rgb), performance)
    rgb = Image.blend(rgb, Image.fromarray(filtered), 0.18)
    arr = np.asarray(rgb)
    lm = detect(np.ascontiguousarray(arr))
    if lm is not None:
        face_h = float(np.linalg.norm(lm[152, :2] - lm[10, :2]))
        scale = min(2.5, max(1.0, 210.0 / max(face_h, 1)))
    else:
        scale = min(2.0, max(1.0, 300.0 / max(min(rgb.size), 1)))
    if scale > 1.01:
        size = (max(1, round(rgb.width * scale)), max(1, round(rgb.height * scale)))
        rgb = rgb.resize(size, Image.Resampling.LANCZOS)
        if original is not None:
            alpha = original.getchannel('A').resize(size, Image.Resampling.LANCZOS)
    else:
        alpha = original.getchannel('A') if original is not None else None
    rgb = ImageOps.autocontrast(rgb, cutoff=0.35)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.04)
    rgb = ImageEnhance.Color(rgb).enhance(1.03)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.1, percent=38, threshold=4))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if alpha is not None:
        rgb.putalpha(alpha)
        rgb.save(dst, format='PNG')
    else:
        rgb.save(dst, format='PNG')
    return dst
