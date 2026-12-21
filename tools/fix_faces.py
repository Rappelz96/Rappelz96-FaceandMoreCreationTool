"""Check a folder of finished faces and repair the obvious skin faults automatically.

Per face: turquoise fault pixels are repaired and large pale or red skin patches are levelled
(the same "Fix faults automatically" as in the 3D window).  Earlier touch-ups of a face
(sliders, retouch strokes, no-hair) are kept.  The untouched original of every face stays in
its ``_original`` folder, so the repair can always be undone with "Restore original".

    python tools/fix_faces.py --out "<folder with the face IDs>" [--dry-run] [--ids 1,2]
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

MIN_PATCHINESS = 3.5    # Lab units: below this the skin counts as even
MIN_SPECKLES = 50       # turquoise fault pixels


def face_folders(out, only=None):
    for entry in sorted(Path(out).iterdir()):
        if not (entry.is_dir() and entry.name.isdigit()):
            continue
        if only and entry.name not in only:
            continue
        yield entry


def measure(out, pid):
    """(turquoise pixels, patch step) of a face's untouched skin texture, or None if not checkable."""
    from faceforge.hairmatch import reference_uvs
    from faceforge.skintone import even_skin_tone
    from pesfmt.ftex import Ftex
    from tools.touchup import speckle_mask
    original = Path(out) / '_original' / pid / 'face_bsm_alp.ftex'
    if not original.is_file() or not (Path(out) / (pid + '_info.json')).is_file():
        return None
    image = np.asarray(Ftex.read(original).image())
    ref_uv = reference_uvs(str(Path(out) / pid))
    info = even_skin_tone(image, ref_uv)[1]
    return int(speckle_mask(image).sum()), info


def repair(out, pid, render):
    from tools.touchup import COLOUR_CONTROLS, SHAPE_CONTROLS, touch_up
    with (Path(out) / (pid + '_info.json')).open(encoding='utf-8') as stream:
        info = json.load(stream)
    keys = {key for key, _, _ in COLOUR_CONTROLS + SHAPE_CONTROLS}
    adjust = {key: value for key, value in (info.get('adjust') or {}).items() if key in keys}
    touch_up(str(out), pid, render_result=render, auto_fix=True, **adjust)


def hints(info, patchiness_before=None):
    """Codes for what does not match the photo (shown in a list at the end of a run)."""
    found = []
    shape = info.get('shape_fit') or {}
    if (shape.get('expression') or 0) >= 0.5:
        found.append('mouth_open')
    if info.get('hair_note') == 'unsure':
        found.append('hair_unsure')
    even = info.get('skin_even') or {}
    if (even.get('before') or 0) >= 5.0 or (patchiness_before or 0) >= 5.0:
        found.append('skin_patchy')
    if (shape.get('rigid_error_after_px') or 0) >= 2.5:
        found.append('head_shape')
    return found


def post_check(out, pid, render=True):
    """Check a face that was just built and repair it if needed.  Returns a short result dict
    (also written to <pid>_info.json as 'check'); never raises."""
    result = {'checked': True, 'repaired': False}
    try:
        found = measure(out, pid)
        if found is None:
            return {'checked': False}
        speckles, tone = found
        result.update(speckles=speckles, patchiness=tone['before'])
        if speckles >= MIN_SPECKLES or tone['before'] >= MIN_PATCHINESS:
            repair(out, pid, render=render)
            result.update(repaired=True, patchiness_after=tone['after'])
        path = Path(out) / (pid + '_info.json')
        with path.open(encoding='utf-8') as stream:
            info = json.load(stream)
        result['hints'] = hints(info, tone['before'])
        info['check'] = result
        from faceforge.editor import write_json
        write_json(path, info)
    except Exception as error:  # noqa: BLE001 (the check must never spoil a finished build)
        result = {'checked': False, 'error': str(error)}
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True, help='folder that holds the face folders (<id>\\#Win\\face.fpk)')
    ap.add_argument('--ids', help='comma separated IDs; default: all')
    ap.add_argument('--min-patchiness', type=float, default=MIN_PATCHINESS,
                    help='repair faces whose skin is at least this patchy (default %(default)s)')
    ap.add_argument('--dry-run', action='store_true', help='only report, change nothing')
    ap.add_argument('--no-preview', action='store_true', help='do not redraw the preview picture')
    args = ap.parse_args()
    only = set(args.ids.split(',')) if args.ids else None
    done = skipped = failed = 0
    for folder in face_folders(args.out, only):
        pid = folder.name
        try:
            result = measure(args.out, pid)
            if result is None:
                print(f'{pid}: übersprungen (kein _original / keine Info-Datei)', flush=True)
                skipped += 1
                continue
            speckles, tone = result
            needs = speckles >= MIN_SPECKLES or tone['before'] >= args.min_patchiness
            line = f"{pid}: Fleckigkeit {tone['before']} -> {tone['after']}, {speckles} türkise Pixel"
            if not needs:
                print(line + ' - in Ordnung', flush=True)
                skipped += 1
            elif args.dry_run:
                print(line + ' - würde ausgebessert', flush=True)
            else:
                repair(args.out, pid, render=not args.no_preview)
                print(line + ' - ausgebessert', flush=True)
                done += 1
        except Exception as error:  # noqa: BLE001 (one broken face must not stop the folder)
            print(f'{pid}: FEHLER {error}', flush=True)
            failed += 1
    print(f'Fertig: {done} ausgebessert, {skipped} unverändert, {failed} Fehler', flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
