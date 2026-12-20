"""Soften the shadows a photo brings into the eye sockets.

Deep-set eyes photographed under a high light end up almost black in the skin
texture, and the game lights the sockets a second time.  The broad brightness
around each eye is raised towards that of the base head's texture; pores,
lashes and brows keep their contrast.  It only ever brightens."""
import numpy as np
from PIL import Image, ImageFilter

LUM = np.array([0.299, 0.587, 0.114], np.float32)
STRENGTH = 0.8
MAX_GAIN = 1.9


def _broad(rgba, size):
    """Low-frequency luminance relative to the cheeks, size x size."""
    image = Image.fromarray(np.asarray(rgba, np.uint8)[..., :3]).resize((size, size), Image.Resampling.BILINEAR)
    lum = np.asarray(image, np.float32) @ LUM
    cheeks = np.median([lum[int(.47 * size):int(.55 * size), int(u * size):int((u + .08) * size)]
                        for u in (.33, .59)])
    blurred = Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(size / 50))
    return np.asarray(blurred, np.float32) / max(float(cheeks), 1.0)


def soften_eye_sockets(tex, base_tex, ref_uv):
    """tex, base_tex: skin textures (common PES UV layout); returns an RGBA image."""
    a = np.array(Image.fromarray(np.asarray(tex, np.uint8)).convert('RGBA'), np.float32)
    height, width = a.shape[:2]
    size = 256
    gain = np.clip(_broad(base_tex, size) / np.maximum(_broad(a, size), .05), 1, MAX_GAIN)
    u = (np.arange(size)[None, :] + .5) / size
    v = (np.arange(size)[:, None] + .5) / size
    mask = np.zeros((size, size), np.float32)
    for key in ('brow_r', 'brow_l'):
        bu, bv = ref_uv[key]
        distance = np.hypot((u - bu) / .11, (v - bv - .085) / .10)
        t = np.clip((1.3 - distance) / .6, 0, 1)
        mask = np.maximum(mask, t * t * (3 - 2 * t))
    factor = 1 + (gain - 1) * mask * STRENGTH
    factor = np.asarray(Image.fromarray(factor.astype(np.float32), 'F').resize((width, height),
                        Image.Resampling.BILINEAR), np.float32)
    a[..., :3] *= factor[..., None]
    return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8), 'RGBA')
