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
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pesfmt.ftex import Ftex  # noqa: E402
from faceforge.head import Head  # noqa: E402
from photo2face import save_preview  # noqa: E402
from tools.retouch import apply_strokes, apply_hair_strokes  # noqa: E402

from faceforge.editor import COLOUR_CONTROLS, SHAPE_CONTROLS, write_json  # noqa: E402

SKIN = ('face_bsm_alp',)
HAIR_PREFIX = 'hair_parts_bsm'


def adjust(rgba, bright=0.0, warm=0.0, sat=0.0, contrast=0.0, hue=0.0, sharp=0.0):
    """Brightness in percent (linear light), warmth -10..10 (red up, blue down),
    saturation in percent.  Alpha unchanged."""
    out = np.asarray(rgba, np.float32).copy()
    lin = (out[..., :3] / 255.0) ** 2.2
    lin *= 1 + bright / 100.0
    lin *= np.array([1 + warm * 0.02, 1 + warm * 0.004, 1 - warm * 0.02], np.float32)
    if sat:
        grey = lin.mean(-1, keepdims=True)
        lin = grey + (lin - grey) * (1 + sat / 100.0)
    if contrast:
        lin = 0.18 + (lin - 0.18) * (1 + contrast / 100.0)
    out[..., :3] = np.clip(lin, 0, 1) ** (1 / 2.2) * 255
    result = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    if hue or sharp:
        rgb = Image.fromarray(result[..., :3])
        if hue:
            h, s, v = rgb.convert('HSV').split()
            shift = round(hue * 256 / 360)
            rgb = Image.merge('HSV', (h.point([(i + shift) % 256 for i in range(256)]), s, v)).convert('RGB')
        if sharp:
            rgb = ImageEnhance.Sharpness(rgb).enhance(1 + sharp / 100.0)
        result[..., :3] = rgb
    return result


SHAPE_KEYS = tuple(key for key, _, _ in SHAPE_CONTROLS)
NEW_COLOUR_KEYS = ('skin_contrast', 'skin_sat', 'skin_hue', 'skin_sharp')


def speckle_mask(rgba):
    """Pixels of a skin texture that are clearly turquoise - never a skin colour."""
    rgb = np.asarray(rgba)[..., :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (g - r > 14) & (b - r > 8) & (g > 60)


def fix_speckles(rgba):
    mask = speckle_mask(rgba)
    out = np.array(rgba, np.uint8)
    if mask.any():
        import cv2
        grown = cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8))
        out[..., :3] = cv2.inpaint(np.ascontiguousarray(out[..., :3]), grown, 4, cv2.INPAINT_TELEA)
    return out


def even_face_skin(rgba, face):
    """Level large pale or red patches; face = (output folder, id). Quietly skipped if the head
    cannot give its reference points."""
    from faceforge.hairmatch import HairMatchError, reference_uvs
    from faceforge.skintone import even_skin_tone
    try:
        ref_uv = reference_uvs(os.path.join(*face))
    except (HairMatchError, OSError, ValueError, KeyError):
        return np.asarray(rgba)
    return even_skin_tone(np.asarray(rgba), ref_uv)[0]


def texture_args(stem, values):
    get = lambda key: values.get(key, 0)
    if stem in SKIN:
        return tuple(get('skin_' + key) for key in ('bright', 'warm', 'sat', 'contrast', 'hue', 'sharp'))
    if stem.startswith(HAIR_PREFIX):
        return tuple(get('hair_' + key) for key in ('bright', 'warm', 'sat'))
    return None


def bare_scalp(rgba, out_root, pid):
    """Skin texture without painted hair, for a face shown without hair."""
    from pesfmt import FaceFpk
    from faceforge.hairmatch import reference_uvs, texture_skin_colour
    from faceforge.scalp import paint_scalp
    ref_uv = reference_uvs(os.path.join(out_root, pid))
    face = FaceFpk.read(os.path.join(out_root, '_original', pid, 'face.fpk'))
    skin = texture_skin_colour(np.asarray(rgba, np.float32), ref_uv)
    painted, _ = paint_scalp(Image.fromarray(np.asarray(rgba, np.uint8), 'RGBA'), face.model('hair_high.fmdl'),
                             ref_uv, 0.0, skin, density=0.97, bald=True)
    return np.asarray(painted.convert('RGBA'))


def edited_texture(image, stem, args, info, face=None):
    """face: (output folder, id), needed for a face without hair."""
    result = adjust(image, *args) if any(args) else np.asarray(image)
    if stem in SKIN and info.get('auto_fix'):
        result = fix_speckles(result)
        if face:
            result = even_face_skin(result, face)
    if stem in SKIN and info.get('no_hair') and face:
        result = bare_scalp(result, *face)
    if stem in SKIN and info.get('retouch'):
        return apply_strokes(result, info['retouch'])
    if stem.startswith(HAIR_PREFIX) and info.get('hair_retouch'):
        return apply_hair_strokes(result, info['hair_retouch'], stem)
    return result


def adjusted_head(out_root, pid, values):
    from pesfmt import FaceFpk
    from faceforge.sliders import apply_sliders
    head = Head(os.path.join(out_root, pid))
    baseline = os.path.join(out_root, '_original', pid, 'face.fpk')
    if os.path.isfile(baseline):
        head.face = FaceFpk.read(baseline)
        head.refresh()
    if values.get('no_hair'):
        from faceforge.hair import make_bald
        make_bald(head)
    legacy = dict(head_round='round_pct', cheeks='cheeks_mm', chin='chin_mm',
                  nose='nose_mm', ears='ears_mm')
    shape = {legacy.get(key, key): values[key] for key in SHAPE_KEYS if key in values}
    if any(shape.values()):
        original = Path(baseline).parent
        for stem in {part.texture for part in head.parts}:
            source = original / (stem + '.ftex')
            if source.is_file():
                head._tex[stem] = np.asarray(Ftex.read(source).image(), np.float32)
        apply_sliders(head, **shape)
    return head


def preview_adjustments(out_root, pid, values, baseline=False, frame=None, retouch=None):
    return PreviewRenderer(out_root, pid).render(values, baseline, frame, retouch)


class PreviewRenderer:
    """Reuse the most recently adjusted geometry across colour edits."""
    def __init__(self, out_root, pid):
        self.out_root, self.pid = out_root, pid
        self.shape = self.head = None

    def stored(self, retouch=None):
        """The saved adjustments, with the draft's strokes where given."""
        with open(os.path.join(self.out_root, self.pid + '_info.json'), encoding='utf-8') as stream:
            info = json.load(stream)
        info.update(retouch or {})
        return info

    def render(self, values, baseline=False, frame=None, retouch=None):
        values = {} if baseline else values
        if not baseline:
            values = dict(values, no_hair=self.stored(retouch).get('no_hair'))
        shape = tuple(values.get(key, 0) for key in SHAPE_KEYS + ('no_hair',))
        if self.head is None or shape != self.shape:
            self.head = adjusted_head(self.out_root, self.pid, values)
            self.shape = shape
        original = os.path.join(self.out_root, '_original', self.pid)
        if baseline:
            info = {}
        else:
            info = self.stored(retouch)
        textures = preview_textures(original, values, info)
        from faceforge.raster import rasterize_view
        render = self.head.render(512, hair_layers=4, textures=textures, frame=frame, rasterizer=rasterize_view)
        return Image.fromarray(render['image']), render['frame']


def preview_textures(original, values, info):
    textures = {}
    for filename in os.listdir(original):
        stem, ext = os.path.splitext(filename)
        if ext != '.ftex':
            continue
        args = texture_args(stem, values)
        if args is None:
            continue
        image = Ftex.read(os.path.join(original, filename)).image()
        out_root, pid = os.path.dirname(os.path.dirname(original)), os.path.basename(original)
        textures[stem] = edited_texture(image, stem, args, info, (out_root, pid))
    return textures


def touch_up(out_root, pid, skin_bright=0, skin_warm=0, hair_bright=0, hair_warm=0, hair_sat=0,
             head_round=0, cheeks=0, chin=0, nose=0, ears=0, render_result=False, retouch=None, auto_fix=None, no_hair=None, **shape_details):
    out = Path(out_root)
    info_p = out / (pid + '_info.json')
    with info_p.open(encoding='utf-8') as stream:
        info = json.load(stream)
    if retouch is not None:
        info.update(retouch)
    if auto_fix is not None:
        info['auto_fix'] = bool(auto_fix)
    if no_hair is not None:
        info['no_hair'] = bool(no_hair)
    orig = out / '_original' / pid
    tdir = out / pid / 'sourceimages' / '#windx11'
    fpk = out / pid / '#Win' / 'face.fpk'
    fpk0 = orig / 'face.fpk'
    if not fpk0.exists():  # faces built before shape sliders existed
        # The legacy model is captured once, before the first shape adjustment.
        with fpk0.open('xb') as stream:
            stream.write(fpk.read_bytes())
    values = dict(skin_bright=skin_bright, skin_warm=skin_warm, hair_bright=hair_bright,
                  hair_warm=hair_warm, hair_sat=hair_sat, head_round=head_round, cheeks=cheeks,
                  chin=chin, nose=nose, ears=ears,
                  **{k: v for k, v in shape_details.items() if k in SHAPE_KEYS + NEW_COLOUR_KEYS})
    h = adjusted_head(out_root, pid, dict(values, no_hair=info.get('no_hair')))
    preview = out / (pid + '_vorschau.png')
    info['adjust'] = values
    with TemporaryDirectory(prefix='.touchup-', dir=out) as folder:
        stage = Path(folder)
        staged_fpk = stage / 'face.fpk'
        if info.get('no_hair') or any(values.get(key, 0) for key in SHAPE_KEYS):
            h.face.write(staged_fpk)
        else:
            shutil.copyfile(fpk0, staged_fpk)
        files = [(fpk, staged_fpk)]
        for source in orig.glob('*.ftex'):
            stem = source.stem
            args = texture_args(stem, values)
            if args is None:
                continue
            target = stage / source.name
            strokes = info.get('retouch' if stem in SKIN else 'hair_retouch') or (
                stem in SKIN and (info.get('auto_fix') or info.get('no_hair')))
            if any(args) or strokes:
                ft = Ftex.read(source)
                img = edited_texture(ft.image(), stem, args, info, (str(out), pid))
                ft.write_with(Image.fromarray(img, 'RGBA'), target)
                rendered_texture = Ftex.read(target)
            else:
                shutil.copyfile(source, target)
            if render_result:
                if not any(args) and not strokes:
                    rendered_texture = Ftex.read(target)
                h._tex[stem] = np.asarray(rendered_texture.image(), np.float32)
            files.append((tdir / source.name, target))
        if render_result:
            base = info.get('base', '')
            if base and (Path(base) / '#Win' / 'face.fpk').is_file():
                reference = Head(base)
            else:
                reference = adjusted_head(out_root, pid, {})
            save_preview(reference, h.dir, info['photo'], stage, pid, done=h)
        files.append((preview, stage / preview.name if render_result else None))
        write_json(stage / info_p.name, info)
        files.append((info_p, stage / info_p.name))
        install_files(files, stage)
    print(f'{pid}: nachbearbeitet {values}, {len(info.get("retouch") or [])} Pinseltupfer')


def install_files(files, stage):
    """Publish a validated set and restore previous files after an OS error."""
    installed = []
    try:
        for index, (destination, source) in enumerate(files):
            backup = stage / f'backup-{index}'
            if destination.exists():
                shutil.copyfile(destination, backup)
            if source is not None:
                os.replace(source, destination)
            else:
                destination.unlink(missing_ok=True)
            installed.append((destination, backup))
    except OSError:
        for destination, backup in reversed(installed):
            if backup.exists():
                os.replace(backup, destination)
            else:
                destination.unlink(missing_ok=True)
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--render-result', action='store_true')
    ap.add_argument('--retouch-file', type=Path)
    for key, _, _ in COLOUR_CONTROLS + SHAPE_CONTROLS:
        ap.add_argument('--' + key.replace('_', '-'), type=float, default=0)
    args = vars(ap.parse_args())
    out, pid = args.pop('out'), args.pop('id')
    retouch_file = args.pop('retouch_file')
    if not all(np.isfinite(value) for value in args.values()):
        ap.error('adjustments must be finite')
    retouch = None
    if retouch_file is not None:
        with retouch_file.open(encoding='utf-8') as stream:
            retouch = json.load(stream)
        if (not isinstance(retouch, dict) or set(retouch) != {'retouch', 'hair_retouch'}
                or any(not isinstance(strokes, list) for strokes in retouch.values())):
            ap.error('invalid retouch data')
    touch_up(out, pid, retouch=retouch, **args)


if __name__ == '__main__':
    main()
