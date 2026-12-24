"""Age lines for a finished face: forehead, between the brows, eye corners, under the eyes, nose to mouth.

The lines are placed from the reference UV points of the skin texture, so they sit where that face's features are.
`colour` darkens the skin texture along the lines; `relief` bends the normal map (X in red, Y in green) the same way."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _curve(start, bend, end, count=24):
    t = np.linspace(0.0, 1.0, count)[:, None]
    a, b, c = np.array(start), np.array(bend), np.array(end)
    return (1 - t) ** 2 * a + 2 * (1 - t) * t * b + t ** 2 * c


def lines(ref_uv):
    """(points in UV, width as a share of the texture, strength 0..1) of every line."""
    top, nose, mouth = (np.array(ref_uv[k], float) for k in ('top', 'nose', 'mouth'))
    brows = np.array([ref_uv['brow_r'], ref_uv['brow_l']], float)
    brow = brows[:, 1].mean()
    mid, span = brows[:, 0].mean(), brows[1, 0] - brows[0, 0]
    eye = brow + 0.38 * (nose[1] - brow)
    result = []
    for share, half, strength in ((0.20, 0.55, 0.65), (0.45, 0.75, 1.0), (0.70, 0.80, 0.85)):
        y = brow - (brow - top[1]) * (1.0 - share) - 0.004
        for side in (-1, 1):
            result.append((_curve((mid + side * 0.012, y + 0.002), (mid + side * half * span / 2, y - 0.012),
                                  (mid + side * half * span, y + 0.006)), 0.0045, strength))
    for side in (-1, 1):
        x = mid + side * 0.017
        result.append((_curve((x, brow - 0.028), (x - side * 0.006, brow), (x, brow + 0.022)), 0.004, 0.7))
        ex = mid + side * span * 0.55
        corner = ex + side * 0.052
        for rise, reach in ((-0.022, 0.040), (0.002, 0.050), (0.026, 0.040)):
            result.append((_curve((corner, eye + rise * 0.3), (corner + side * reach / 2, eye + rise * 0.6),
                                  (corner + side * reach, eye + rise)), 0.0028, 0.75))
        result.append((_curve((ex - 0.040, eye + 0.028), (ex, eye + 0.052), (ex + 0.045, eye + 0.022)), 0.0045, 0.6))
        wing = (mid + side * 0.052, nose[1] + 0.012)
        result.append((_curve(wing, (mid + side * 0.092, nose[1] + 0.055), (mid + side * 0.093, mouth[1] + 0.008)),
                       0.0075, 1.0))
        result.append((_curve((mid + side * 0.080, mouth[1] + 0.012), (mid + side * 0.090, mouth[1] + 0.040),
                              (mid + side * 0.082, mouth[1] + 0.072)), 0.0055, 0.6))
    return result


def mask(size, ref_uv):
    """Float array size=(width, height): 1 = bottom of a line. Ends fade out."""
    width, height = size
    total = np.zeros((height, width), np.float32)
    layers = {}
    for points, share, strength in lines(ref_uv):
        layer = layers.setdefault(share, Image.new('L', size, 0))
        draw = ImageDraw.Draw(layer)
        pixels = points * (width, height)
        for i in range(len(pixels) - 1):
            fade = np.sin(np.pi * (i + 0.5) / (len(pixels) - 1)) ** 0.6
            draw.line([tuple(pixels[i]), tuple(pixels[i + 1])], fill=int(255 * strength * fade),
                      width=max(1, int(round(share * width * (0.45 + 0.55 * fade)))))
    for share, layer in layers.items():
        soft = layer.filter(ImageFilter.GaussianBlur(share * width * 0.55))
        total = np.maximum(total, np.asarray(soft, np.float32) / 255.0 * 1.5)
    return np.clip(total, 0.0, 1.0)


def colour(rgba, ref_uv, amount):
    """rgba uint8 array of the skin texture, amount 0..1.  Alpha stays."""
    out = np.array(rgba, np.uint8)
    amount = float(np.clip(amount, 0.0, 1.0))
    if not amount:
        return out
    size = (out.shape[1], out.shape[0])
    deep = mask(size, ref_uv)
    lit = np.roll(deep, max(1, size[1] // 180), axis=0)            # the lower lip of a fold catches light
    shade = 1.0 - amount * deep[..., None] * np.array([0.26, 0.31, 0.32], np.float32)
    shine = 1.0 + amount * 0.07 * np.clip(lit - deep, 0.0, 1.0)[..., None]
    out[..., :3] = np.clip(out[..., :3] * shade * shine + 0.5, 0, 255).astype(np.uint8)
    return out


def relief(normal, ref_uv, amount):
    """The normal map (PIL image) with the same lines as grooves; blue and alpha stay."""
    out = np.array(normal.convert('RGBA'), np.float32)
    height = -mask(normal.size, ref_uv) * float(np.clip(amount, 0.0, 1.0)) * normal.size[0] * 0.004
    dy, dx = np.gradient(height)
    out[..., 0] = np.clip(out[..., 0] - dx * 90.0, 0, 255)
    out[..., 1] = np.clip(out[..., 1] - dy * 90.0, 0, 255)
    return Image.fromarray((out + 0.5).astype(np.uint8), 'RGBA')
