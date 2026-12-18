"""Retouch brushes for a built face: an eraser for blemishes and a dab that
paints over in a skin tone.

    .venv\\Scripts\\python -I tools\\retouch.py --out <Ausgabe> --id <ID> --map

writes <out>\\_retouch\\<id>.npz: a front render of the face (image) and for
every pixel of it the place on the skin texture (uv, NaN where there is no
skin), plus how many texels one screen pixel spans there.  The window paints
on that render; each dab is stored in texture coordinates in <id>_info.json
('retouch') and applied by touchup.py on top of the colour sliders:

* erase: the spot is replaced by the skin around it (a wide blur of the
  texture), with a little of its own fine grain, so it stays skin and does
  not turn into a smooth patch;
* dab: the chosen colour, keeping the texture's own light and grain.

Both have soft edges.  Nothing in the game folder changes.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from faceforge.head import Head  # noqa: E402
from faceforge.raster import interpolate  # noqa: E402

SKIN = 'face_bsm_alp'
SIZE = 640


def make_map(out_root, pid, size=SIZE, editor=None):
    if editor is None:
        head = Head(os.path.join(out_root, pid))
        textures = {}
        clear = {}
    else:
        from tools.touchup import adjusted_head, preview_textures
        values = editor['values']
        head = adjusted_head(out_root, pid, values)
        original = os.path.join(out_root, '_original', pid)
        clear = preview_textures(original, values, {})
        textures = preview_textures(original, values, editor['strokes']) if any(editor['strokes'].values()) else clear
    r = head.render(size, hair_layers=8, textures=textures)
    clear_image = (head.render(size, hair_layers=8, textures=clear, frame=r['frame'])['image']
                   if clear is not textures and editor is not None else r['image'])
    uv = interpolate(_uvs(head), r['faces'], r['tri_id'], r['bary'])
    skin_parts = {k for k, p in enumerate(head.parts) if p.texture == SKIN}
    owner = np.where(r['tri_id'] >= 0, r['owner'][np.maximum(r['tri_id'], 0)], -1)
    skin = np.isin(owner, list(skin_parts))
    uv[~skin] = np.nan
    # texels per screen pixel (for the brush size on the texture)
    tex = textures[SKIN] if SKIN in textures else head.texture(SKIN)
    th, tw = tex.shape[:2]
    du = np.nanmedian(np.abs(np.diff(uv[..., 0], axis=1))) * tw
    dv = np.nanmedian(np.abs(np.diff(uv[..., 1], axis=0))) * th
    d = os.path.join(out_root, '_retouch')
    os.makedirs(d, exist_ok=True)
    from faceforge.raster import sample
    ok = ~np.isnan(uv[..., 0])
    albedo = np.zeros(uv.shape[:2] + (3,), np.float32)
    albedo[ok] = sample(tex, np.stack([uv[ok][:, 0] * tw, uv[ok][:, 1] * th], -1))[:, :3]
    # Map visible alpha-tested hair cards back to their own donor texture UVs.
    hair_parts = {k for k, p in enumerate(head.parts) if p.alpha_test}
    huv = interpolate(_uvs(head), r['faces'], r['tri_id'], r['bary'])
    hmask = np.isin(owner, list(hair_parts))
    huv[~hmask] = np.nan
    stems = sorted({head.parts[k].texture for k in hair_parts})
    stem_id = {stem: i for i, stem in enumerate(stems)}
    hid = np.full(owner.shape, -1, np.int16)
    for k in hair_parts:
        hid[owner == k] = stem_id[head.parts[k].texture]
    hair_tpp = []
    for stem in stems:
        ht = textures[stem] if stem in textures else head.texture(stem)
        hh, hw = ht.shape[:2]
        hair_tpp.append(max(np.nanmedian(np.abs(np.diff(huv[..., 0], axis=1))) * hw,
                            np.nanmedian(np.abs(np.diff(huv[..., 1], axis=0))) * hh, 1e-3))
    np.savez_compressed(os.path.join(d, pid + '.npz'), image=r['image'], clear_image=clear_image, uv=uv.astype(np.float32),
                        albedo=albedo.astype(np.uint8), texels_per_px=np.float32(max(du, dv, 1e-3)),
                        tex_size=np.array([tw, th]), hair_uv=huv.astype(np.float32), hair_id=hid,
                        hair_stems=np.asarray(stems), hair_tpp=np.asarray(hair_tpp, np.float32))
    return os.path.join(d, pid + '.npz')


def _uvs(head):
    return np.concatenate([p.uv for p in head.parts])


def _soft_disc(h, w, cx, cy, r):
    x0, x1 = int(max(0, cx - 2 * r)), int(min(w, cx + 2 * r + 1))
    y0, y1 = int(max(0, cy - 2 * r)), int(min(h, cy + 2 * r + 1))
    if x1 <= x0 or y1 <= y0:
        return None
    X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / max(r, 0.5)
    m = np.clip(1.5 - d, 0, 1)            # full inside 0.5 r, fades out to 1.5 r
    m = m * m * (3 - 2 * m)
    return (slice(y0, y1), slice(x0, x1)), m.astype(np.float32)


def apply_strokes(rgba, strokes):
    """rgba: uint8/float (H, W, 4) skin texture.  strokes: list of dicts
    {mode: 'erase'|'dab', u, v, r (texels), colour [r,g,b], strength 0..1}.
    Returns uint8 RGBA."""
    a = np.asarray(rgba, np.float32).copy()
    if not strokes:
        return np.clip(a + 0.5, 0, 255).astype(np.uint8)
    h, w = a.shape[:2]
    rgb = a[..., :3]

    def blur(img, s):
        return np.stack([np.asarray(Image.fromarray(np.clip(img[..., c], 0, 255).astype(np.uint8))
                                    .filter(ImageFilter.GaussianBlur(s)), np.float32) for c in range(3)], -1)
    fine = rgb - blur(rgb, 1.2)                         # pores, kept a little
    cache = {}
    for st in strokes:
        r = float(st.get('r', 8))
        cx, cy = float(st['u']) * w, float(st['v']) * h
        got = _soft_disc(h, w, cx, cy, r)
        if got is None:
            continue
        sl, m = got
        k = float(st.get('strength', 0.85))
        m = m * k
        if st.get('mode') in ('dab', 'hair'):
            col = np.asarray(st.get('colour', (180, 140, 120)), np.float32)
            lum = rgb[sl] @ np.array([0.299, 0.587, 0.114], np.float32)
            ref = max(float(np.median(lum)), 1.0)
            shade = np.clip(lum / ref, 0.8, 1.2)[..., None] ** 0.5
            if st.get('mode') == 'hair':
                grain = 0.88 + 0.24 * np.clip((fine[sl] @ np.array([0.299, 0.587, 0.114], np.float32)) / 18 + 0.5, 0, 1)
                new = col * shade * grain[..., None] + fine[sl] * 0.25
            else:
                new = col * shade + fine[sl] * 0.6
        else:
            # skin around the spot: a blur wider than the brush, with the spot
            # itself left out (weighted blur), so a dark pimple does not tint it
            s = max(2.0, r * 1.2)
            key = round(s, 1)
            if key not in cache:
                cache[key] = blur(rgb, s)
            around = cache[key][sl]
            new = around + fine[sl] * 0.35
        rgb[sl] = rgb[sl] * (1 - m[..., None]) + new * m[..., None]
    a[..., :3] = rgb
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def apply_hair_strokes(rgba, strokes, stem):
    """Feathered alpha eraser or local texture repair for one hair texture."""
    a = np.asarray(rgba, np.float32).copy()
    h, w = a.shape[:2]
    blur_cache = {}
    for st in strokes:
        if st.get('texture') != stem:
            continue
        radius = float(st.get('r', 8))
        got = _soft_disc(h, w, float(st['u']) * w, float(st['v']) * h, radius)
        if got is None:
            continue
        sl, mask = got
        m = mask * float(st.get('strength', .8))
        if st.get('mode') == 'hair_erase':
            a[sl + (3,)] *= 1 - m
            continue
        # Blur RGB from the surrounding material; preserve fine strand detail
        # at a lower weight so a repair does not become an obvious flat patch.
        rad = max(1.0, radius * .55)
        key = round(rad, 1)
        if key not in blur_cache:
            blur_cache[key] = np.stack([np.asarray(Image.fromarray(np.clip(a[..., c], 0, 255).astype(np.uint8))
                                       .filter(ImageFilter.GaussianBlur(key)), np.float32) for c in range(3)], -1)
        blurred = blur_cache[key]
        fine = a[..., :3] - blurred
        repaired = blurred[sl] + .25 * fine[sl]
        a[sl + (slice(0, 3),)] = a[sl + (slice(0, 3),)] * (1-m[..., None]) + repaired * m[..., None]
    return np.clip(a + .5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--map', action='store_true', help='Ansicht und Zuordnung für das Pinsel-Fenster schreiben')
    ap.add_argument('--editor', help='JSON file with the current editor draft')
    a = ap.parse_args()
    editor = None
    if a.editor:
        with open(a.editor, encoding='utf-8') as stream:
            editor = json.load(stream)
    if a.map:
        print(make_map(a.out, a.id, editor=editor))


if __name__ == '__main__':
    main()



