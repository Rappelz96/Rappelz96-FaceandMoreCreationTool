"""Touch-up of a built face: skin and hair colour without building again.

    .venv\\Scripts\\python -I tools\\touchup.py --out <Ausgabe> --id <ID> [--skin-bright 10] [--skin-warm -3]
                                               [--hair-bright 15] [--hair-warm 4] [--hair-sat 10]

Starts each time from the textures as photo2face wrote them (<out>\\_original\\<id>),
so the values are absolute, not added up.  All zero = back to the original.
Writes the face folder's textures and a new preview; nothing in the game folder.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pesfmt.ftex import Ftex  # noqa: E402
from faceforge.head import Head  # noqa: E402
from photo2face import save_preview  # noqa: E402
from retouch import apply_strokes, apply_hair_strokes  # noqa: E402

SKIN = ('face_bsm_alp',)
HAIR_PREFIX = 'hair_parts_bsm'


def adjust(rgba, bright=0.0, warm=0.0, sat=0.0):
    """Brightness in percent (linear light), warmth -10..10 (red up, blue down),
    saturation in percent.  Alpha unchanged."""
    out = np.asarray(rgba, np.float32).copy()
    lin = (out[..., :3] / 255.0) ** 2.2
    lin *= 1 + bright / 100.0
    lin *= np.array([1 + warm * 0.02, 1 + warm * 0.004, 1 - warm * 0.02], np.float32)
    if sat:
        grey = lin.mean(-1, keepdims=True)
        lin = grey + (lin - grey) * (1 + sat / 100.0)
    out[..., :3] = np.clip(lin, 0, 1) ** (1 / 2.2) * 255
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


SHAPE_KEYS = ('head_round', 'cheeks', 'chin', 'nose', 'ears', 'forehead_mm', 'jaw_mm',
              'cheek_depth_mm', 'chin_width_mm', 'chin_height_mm', 'nose_width_mm',
              'nose_projection_mm', 'nose_length_mm', 'eye_spacing_mm', 'eye_height_mm',
              'eye_tilt_mm', 'brow_height_mm', 'mouth_width_mm', 'mouth_height_mm',
              'lip_projection_mm')


def touch_up(out_root, pid, skin_bright=0, skin_warm=0, hair_bright=0, hair_warm=0, hair_sat=0,
             head_round=0, cheeks=0, chin=0, nose=0, ears=0, render_result=False, **shape_details):
    info_p = os.path.join(out_root, pid + '_info.json')
    info = json.load(open(info_p, encoding='utf-8'))
    hair_strokes = info.get('hair_retouch') or []
    orig = os.path.join(out_root, '_original', pid)
    tdir = os.path.join(out_root, pid, 'sourceimages', '#windx11')
    # shape sliders: from the model as photo2face wrote it
    fpk = os.path.join(out_root, pid, '#Win', 'face.fpk')
    fpk0 = os.path.join(orig, 'face.fpk')
    if not os.path.exists(fpk0):                      # built before the sliders existed
        import shutil
        shutil.copy2(fpk, fpk0)
    shape = dict(round_pct=head_round, cheeks_mm=cheeks, chin_mm=chin, nose_mm=nose, ears_mm=ears,
                 **{k: v for k, v in shape_details.items() if k in SHAPE_KEYS})
    import shutil
    work = os.path.join(out_root, '_original', pid + '_shape')
    if os.path.isdir(work):
        shutil.rmtree(work)
    os.makedirs(os.path.join(work, '#Win'))
    shutil.copy2(fpk0, os.path.join(work, '#Win', 'face.fpk'))
    if any(shape.values()):
        from faceforge.sliders import apply_sliders
        h = Head(os.path.join(out_root, pid))
        from pesfmt import FaceFpk
        h.face = FaceFpk.read(fpk0)
        h.refresh()
        apply_sliders(h, **shape)
        h.face.write(fpk)
    else:
        shutil.copy2(fpk0, fpk)
    shutil.rmtree(work, ignore_errors=True)
    for f in os.listdir(orig):
        stem = os.path.splitext(f)[0]
        if not f.endswith('.ftex'):
            continue
        if stem in SKIN:
            vals = (skin_bright, skin_warm, 0)
        elif stem.startswith(HAIR_PREFIX):
            vals = (hair_bright, hair_warm, hair_sat)
        else:
            continue
        ft = Ftex.read(os.path.join(orig, f))
        img = adjust(ft.image(), *vals) if any(vals) else np.asarray(ft.image())
        if stem in SKIN and info.get('retouch'):
            img = apply_strokes(img, info['retouch'])          # eraser / dab strokes
        elif stem.startswith(HAIR_PREFIX) and hair_strokes:
            img = apply_hair_strokes(img, hair_strokes, stem)
        ft.write_with(Image.fromarray(img, 'RGBA'), os.path.join(tdir, f))
        Ftex.read(os.path.join(tdir, f))                 # must read back completely
    preview = os.path.join(out_root, pid + '_vorschau.png')
    if render_result:
        save_preview(Head(info['base']), os.path.join(out_root, pid), info['photo'], out_root, pid)
    elif os.path.isfile(preview):
        os.remove(preview)
    info['adjust'] = dict(skin_bright=skin_bright, skin_warm=skin_warm, hair_bright=hair_bright,
                          hair_warm=hair_warm, hair_sat=hair_sat, head_round=head_round, cheeks=cheeks,
                          chin=chin, nose=nose, ears=ears, **{k: v for k, v in shape_details.items()
                                                              if k in SHAPE_KEYS})
    json.dump(info, open(info_p, 'w', encoding='utf-8'), indent=1)
    print(f'{pid}: nachbearbeitet {info["adjust"]}, {len(info.get("retouch") or [])} Pinseltupfer')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--render-result', action='store_true')
    for k in ('skin-bright', 'skin-warm', 'hair-bright', 'hair-warm', 'hair-sat', 'head-round', 'cheeks', 'chin',
              'nose', 'ears', *[x.replace('_', '-') for x in SHAPE_KEYS if x.endswith('_mm')]):
        ap.add_argument('--' + k, type=float, default=0)
    a = ap.parse_args()
    touch_up(a.out, a.id, a.skin_bright, a.skin_warm, a.hair_bright, a.hair_warm, a.hair_sat,
             a.head_round, a.cheeks, a.chin, a.nose, a.ears, render_result=a.render_result,
             **{k: getattr(a, k) for k in SHAPE_KEYS if k.endswith('_mm')})


if __name__ == '__main__':
    main()
