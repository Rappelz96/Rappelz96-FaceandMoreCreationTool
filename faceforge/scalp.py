"""Hair colour on the scalp of the skin texture.

The hair models only cover part of the scalp; between them and the photo's
forehead the skin texture shows.  PES heads paint short hair, stubble and the
hairline into the skin texture itself.  This module

* measures in the photo how far above the forehead (landmark 10) the hair
  starts (or that there is none: bald), and
* paints the hair colour, with a fine grain, over the scalp part of the skin
  texture (the UV area of the hair model's skin) and, where the hairline sits
  lower, down into the face texture to that line.

A buzz cut ('Millimeterschnitt') is painted thin, like stubble.
"""
import numpy as np
from PIL import Image, ImageFilter

from .landmarks import detect

TOP, CHIN = 10, 152
UV_FACE_H = 0.548          # forehead top (landmark 10) to chin in the common PES UV layout


def has_crown_hair(head, ref_uv):
    """Whether live 3D hair triangles reach the area above the forehead."""
    skin = head.skin_parts()
    if not skin:
        return False
    uv = np.concatenate([p.uv for p in skin])
    pos = np.concatenate([p.pos for p in skin])
    forehead_y = pos[np.argmin(((uv - ref_uv['top']) ** 2).sum(1)), 1]
    for part in head.parts:
        if part.model != 'hair_high.fmdl' or not part.alpha_test:
            continue
        tri = part.faces
        live = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])
        if np.any(part.pos[tri[live], 1].mean(axis=1) > forehead_y):
            return True
    return False


def photo_hairline(rgb, debug=None):
    """(distance of the hairline above landmark 10 in face heights, hair share
    above it).  Distance None: no hair over the forehead (bald or shaved)."""
    from .hairmatch import _segment, HAIR_CLASS
    rgb = np.ascontiguousarray(np.asarray(rgb)[..., :3], np.uint8)
    L = detect(rgb)
    if L is None:
        return None, 0.0
    hair = _segment(rgb) == HAIR_CLASS
    top, chin = L[TOP, :2], L[CHIN, :2]
    H = float(np.linalg.norm(top - chin))
    up = (top - chin) / H
    side = np.array([up[1], -up[0]])
    h, w = hair.shape
    rows = []
    for s in np.arange(-0.10, 0.60, 0.01):
        pts = top + up * s * H + side[None] * (np.linspace(-0.12, 0.12, 25)[:, None] * H)
        x = np.clip(pts[:, 0].astype(int), 0, w - 1)
        y = np.clip(pts[:, 1].astype(int), 0, h - 1)
        inside = (pts[:, 0] >= 0) & (pts[:, 0] < w) & (pts[:, 1] >= 0) & (pts[:, 1] < h)
        rows.append((s, float(hair[y, x][inside].mean()) if inside.any() else 0.0))
    found = next((s for s, f in rows if f > 0.5), None)
    share = float(np.mean([f for s, f in rows if s >= (found if found is not None else 0.0)][:20] or [0.0]))
    if debug is not None:
        debug.update(rows=rows, H=H)
    if found is None or share < 0.35:
        return None, share
    return float(found), share


def scalp_mask(hair_model, w, h):
    """UV area (0..1 float, h x w) of the hair model's skin: the scalp."""
    from .hair import _skin
    from .raster import rasterize
    m = np.zeros((h, w), np.float32)
    for _, mesh in _skin(hair_model):
        uv = mesh.uvs(0).astype(np.float64) * [w, h]
        tid, _, _ = rasterize(uv[mesh.triangles.astype(np.int64)], w, h)
        m[tid >= 0] = 1.0
    return m


def hairless_area(ref_uv, w, h):
    """UV weight (0..1, h x w) of everything that can carry painted hair: the
    top of the head above the forehead and the sides and back down to the
    neck.  Face and ears stay out.  Uses the common PES UV layout."""
    u = (np.arange(w)[None, :] + 0.5) / w
    v = (np.arange(h)[:, None] + 0.5) / h

    def ramp(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1)
        return t * t * (3 - 2 * t)

    brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
    top = ramp(brow + 0.012, brow - 0.008, v)
    side = ramp(0.24, 0.29, np.abs(u - 0.5)) * ramp(0.88, 0.83, v)
    # temples: hair corners beside the brows
    top = np.maximum(top, ramp(0.170, 0.190, np.abs(u - 0.5)) * ramp(brow + 0.075, brow + 0.035, v))
    ears = 0.0
    for centre in (0.142, 0.858):
        d = np.hypot((u - centre) / 0.040, (v - 0.470) / 0.095)
        ears = np.maximum(ears, ramp(1.25, 0.95, d))
    return (np.maximum(top, side) * (1 - ears)).astype(np.float32)


def paint_scalp(tex, hair_model, ref_uv, hairline, colour, density=0.85, seed=7, photo_weight=None, bald=False):
    """tex: PIL RGBA skin texture.  hairline: distance above landmark 10 (face
    heights), None = nothing to paint.  colour: hair texture RGB.  Returns
    (new texture, painted share of the texture)."""
    if hairline is None:
        return tex, 0.0
    a = np.asarray(tex, np.float32).copy()
    h, w = a.shape[:2]
    m = scalp_mask(hair_model, w, h)
    # the hairline in UV: where the scalp mask ends above the forehead, and how
    # much lower (into the face texture) the photo's hairline lies
    v_top = ref_uv['top'][1]
    v_line = v_top - hairline * UV_FACE_H
    col = m[:, int(0.5 * w)]
    above = np.nonzero(col[:int(v_top * h)] > 0.5)[0]
    v_edge = (above.max() + 1) / h if len(above) else v_top - 0.06
    grow_px = int(round((v_line - v_edge) * h))
    region = m.copy()
    if grow_px > 1:
        small = 256
        k = max(3, int(grow_px * small / h) * 2 + 1)
        g = Image.fromarray((m * 255).astype(np.uint8)).resize((small, small)).filter(ImageFilter.MaxFilter(k))
        g = np.asarray(g.resize((w, h), Image.BILINEAR), np.float32) / 255.0
        brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
        rows = np.arange(h)[:, None] / h
        g *= (rows < brow - 0.015)                         # never into the brows
        region = np.maximum(region, g)
    elif grow_px < -1:
        # hairline above the scalp edge (high forehead): leave a strip bare
        small = 256
        k = max(3, int(-grow_px * small / h) * 2 + 1)
        g = Image.fromarray(((1 - m) * 255).astype(np.uint8)).resize((small, small)).filter(ImageFilter.MaxFilter(k))
        g = np.asarray(g.resize((w, h), Image.BILINEAR), np.float32) / 255.0
        region = np.minimum(region, 1 - g)
    rng = np.random.default_rng(seed)

    def noise(blur):
        z = rng.random((h, w)).astype(np.float32)
        z = np.asarray(Image.fromarray((z * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)),
                       np.float32) / 255
        return (z - z.mean()) / (z.std() + 1e-6)

    def ramp(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1)
        return t * t * (3 - 2 * t)

    if photo_weight is not None and hairline >= 0.0:
        # the strip between the photo's forehead and the scalp: the photo shows
        # hair there (its hairline lies above the forehead top).  Soft on every
        # side and with an uneven edge, so it reads as a hairline, not an inset
        pw = np.asarray(Image.fromarray((np.clip(photo_weight, 0, 1) * 255).astype(np.uint8))
                        .resize((w, h), Image.BILINEAR), np.float32) / 255.0
        rows = np.arange(h)[:, None] / h
        brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
        cols = np.abs(np.arange(w)[None, :] / w - 0.5)
        f = ramp(brow - 0.03, brow - 0.09, rows) * ramp(0.34, 0.22, cols) * ramp(0.65, 0.15, pw)
        inside = f > 0.02
        f = ramp(0.25, 0.75, f + 0.15 * noise(max(2.0, w / 160)) * inside) * inside
        region = np.maximum(region, f)
    soft = np.asarray(Image.fromarray((np.clip(region, 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(max(2.0, w / 140))), np.float32) / 255.0
    # grain: fine noise, so it reads as hair / stubble and not as paint; at the
    # edge the hair thins out in single strands
    n = noise(0.7)
    grain = np.clip(0.6 + n * 0.3, 0, 1)
    edge = 1 - np.abs(2 * soft - 1)                     # 1 where soft is about 0.5
    strands = np.clip(1 + 0.4 * noise(0.6) * edge, 0, 1.2)
    stubble = density < 0.8
    wgt = soft * strands * (np.clip(density * (0.9 + 0.5 * (grain - 0.6)), 0, 1) if stubble else
                            np.clip(density * (0.9 + 0.2 * grain), 0, 1))
    wgt = np.clip(wgt, 0, 1)
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    shade = np.clip(lum / max(float(np.median(lum[soft > 0.5])) if (soft > 0.5).any() else 1.0, 1.0), 0.6, 1.4)
    colour = np.asarray(colour, np.float32)
    sel = soft > 0.5
    skin_mean = np.median(a[..., :3][sel], 0) if sel.any() else colour
    lum3 = np.array([0.299, 0.587, 0.114], np.float32)
    limit = (0.55 if stubble else 0.8) * float(skin_mean @ lum3)
    if bald:
        # Glatze: the scalp in the forehead's skin colour; only broad light and
        # shade of the old texture stay, its painted hair strands go
        # colour: the face's skin tone.  The forehead itself may carry painted hair.
        skin = np.asarray(colour, np.float32)
        # One even skin tone with fine pores: any light and shade left of the old
        # texture would still read as hair.  The shape comes from the lighting.
        cover = np.asarray(Image.fromarray((np.maximum(region, hairless_area(ref_uv, w, h)) * 255)
                                           .astype(np.uint8))
                           .filter(ImageFilter.GaussianBlur(max(3.0, w / 90))), np.float32) / 255.0
        wgt = np.clip(np.maximum(cover * 1.15, hairless_area(ref_uv, w, h)), 0, 1) * density
        pores = 1 + 0.018 * n + 0.012 * noise(max(2.0, w / 200))
        # a painted fringe can reach further down: hair-dark pixels above the brows
        brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
        dark = np.clip((0.82 - lum / max(float(skin @ lum3), 1.0)) / 0.12, 0, 1)
        dark *= (np.arange(h)[:, None] + 0.5) / h < brow + 0.008
        fringe = np.asarray(Image.fromarray((dark * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))
                            .filter(ImageFilter.GaussianBlur(max(2.0, w / 200))), np.float32) / 255.0
        wgt = np.maximum(wgt, fringe)
        a[..., :3] = a[..., :3] * (1 - wgt[..., None]) + skin[None, None] * pores[..., None] * wgt[..., None]
        a[..., 3] = a[..., 3] * (1 - wgt)
        return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), 'RGBA'), float((wgt > 0.2).mean())
    if float(colour @ lum3) > limit:
        # light hair on light skin: hair and stubble (hair roots) still read darker than skin
        colour = colour * (limit / max(float(colour @ lum3), 1.0))
    hair_rgb = colour[None, None] * shade[..., None] ** 0.5
    a[..., :3] = a[..., :3] * (1 - wgt[..., None]) + hair_rgb * wgt[..., None]
    a[..., 3] = np.maximum(a[..., 3], wgt * 255)
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), 'RGBA'), float((wgt > 0.2).mean())
