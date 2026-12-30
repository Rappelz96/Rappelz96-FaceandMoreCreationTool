"""Build a face folder from a photo on an existing head (steps 2 to 4).

    .venv\\Scripts\\python -I tools\\photo2face.py --photo <bild> --base <Kopfordner oder ID> --id <Spieler-ID>
                                                  [--hair <Spender>|auto] [--keep-hair-colour]
                                                  [--out <Ausgabeordner>] [--no-reshape]

The base head's shape is fitted to the photo first (step 3, --no-reshape
skips it), the hair of a donor head is put on it (step 4, --hair), then the
photo becomes the skin texture (step 2).
The result is a complete face folder <out>\\<id> (#Win\\face.fpk, face.fpkd,
sourceimages\\#windx11\\*.ftex) plus a preview <out>\\<id>_vorschau.png.
Nothing is written to the game folder.
"""
import argparse
import contextlib
import hashlib
import io
import json
import multiprocessing
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pesfmt import FaceFpk  # noqa: E402
from pesfmt.ftex import Ftex  # noqa: E402
from faceforge import parallel, performance, photo_points
from faceforge.head import Head  # noqa: E402
from faceforge.phototex import photo_texture, soften_features, SKIN_TEXTURE  # noqa: E402
from faceforge.reshape import reshape_to_photo  # noqa: E402
from faceforge.hair import HairError, transplant_hair, donor_skin_texture, shares_uv_layout, BEARD_PHOTO_MAX  # noqa: E402

# folders with face/real/<id> heads (base heads and hair donors); FACEFORGE_FACES
# (several separated by ";") overrides the default
GAME_FACES = [p for p in os.environ.get('FACEFORGE_FACES', '').split(os.pathsep) if p.strip()] or []
SMOOTHED_MAPS = ('face_nrm', 'face_srm')
DEFAULT_OUT = os.path.join(os.path.expanduser('~'), 'Desktop', 'FaceForge-Ausgabe')
HAIR_PREVIEW_COUNTS = (6, 24, 100)
HAIR_SHAPE_WEIGHT = 0.3     # choice among builds: overlap of the hair with the photo's (0..1)
HAIR_COLOUR_WEIGHT = 0.003  # ... and the hair colour distance (Delta E)
SKIN_REACH = 6.0          # shape matching: heads this much further in skin tone (Lab) than the closest one
SKIN_PER_SHAPE = 8.0      # this many Lab units weigh like one standard deviation of shape
BUSY_WEIGHT = 20.0        # tattoos, scars, painted stubble of the base skin


LIGHT_FIX = True            # --no-light-fix: read the photo exactly as it is
_PHOTOS = {}


def load_photo(path):
    """The photo as the build reads it: upright, and with clearly wrong exposure, colour cast or a hard side
    shadow corrected (a normally lit photo stays as it is; the file is never changed)."""
    key = (os.path.abspath(path), os.stat(path).st_mtime_ns, LIGHT_FIX)
    if key not in _PHOTOS:
        image = read_photo(path)
        if LIGHT_FIX:
            from faceforge import photo_light
            from faceforge.landmarks import detect
            rgb = np.ascontiguousarray(image)
            fixed, info = photo_light.correct(rgb, detect(rgb))
            if info['changed']:
                image = Image.fromarray(fixed)
                print(f'  Foto korrigiert ({os.path.basename(path)}): {photo_light.describe(info)}', flush=True)
        _PHOTOS[key] = image
    return _PHOTOS[key].copy()


def read_photo(path):
    """The photo as RGB, turned upright by its EXIF tag.  Cut-out photos (with transparency) are put on a light
    grey background: the colours under transparent pixels are often smeared
    leftovers that would read as hair or skin."""
    from faceforge.photocheck import open_source_image
    im = ImageOps.exif_transpose(open_source_image(path))
    if im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (235, 235, 235, 255))
        return Image.alpha_composite(bg, im).convert('RGB')
    return im.convert('RGB')


def find_base(base):
    if os.path.isdir(base):
        return base
    for root in GAME_FACES:
        d = os.path.join(root, base)
        if os.path.exists(os.path.join(d, '#Win', 'face.fpk')):
            return d
    try:                                  # heads from face folders that were in the settings earlier
        from faceforge.hairmatch import INDEX
        for d in json.load(open(INDEX, encoding='utf-8')).get('heads', {}):
            if os.path.basename(d) == base and os.path.exists(os.path.join(d, '#Win', 'face.fpk')):
                return d
    except (OSError, ValueError):
        pass
    raise SystemExit('Kopf nicht gefunden: ' + base)


def auto_base(photo, pid, quiet=False, match='skin'):
    """Base head for the photo from the face folders (no beard).  match 'skin': closest skin tone;
    'shape': closest face proportions among the heads with a similar skin tone."""
    from faceforge import hairmatch
    ref = None
    for hid in ('196381', None):                  # reference head for the index' UV points
        for root in GAME_FACES:
            if not os.path.isdir(root):
                continue
            names = [hid] if hid else sorted(os.listdir(root))
            ref = next((os.path.join(root, n) for n in names
                        if os.path.exists(os.path.join(root, n, '#Win', 'face.fpk'))), None)
            if ref:
                break
        if ref:
            break
    if not ref:
        raise SystemExit('Kein Kopf in den Gesichter-Ordnern gefunden')
    idx = _index(ref, quiet)
    rgb = np.asarray(load_photo(photo))
    pf = hairmatch.photo_features(rgb)
    exclude = [os.path.join(r, pid) for r in GAME_FACES]
    best = hairmatch.suggest_base(pf, idx, n=15, exclude=exclude)
    if best and match == 'shape':
        best = shape_order(rgb, ref, idx, hairmatch.suggest_base(pf, idx, n=len(idx['heads']), exclude=exclude), quiet)
    # among the close skin tones, the smoothest skin (no tattoos, scars)
    elif best:
        near = [t for t in best if t[0] <= best[0][0] + 4.0]
        rest = [t for t in best if t not in near]
        scored = []
        for dist, d in near:
            try:
                tex = Ftex.read(os.path.join(d, 'sourceimages', '#windx11', SKIN_TEXTURE + '.ftex')).image()
                scored.append((hairmatch.skin_busyness(tex, idx['ref_uv']) + dist * 0.004, dist, d))
            except Exception:                      # noqa: BLE001
                continue
        best = [(dist, d) for _, dist, d in sorted(scored)] + rest
    for dist, d in best:
        try:
            Head(d)
            if not shares_uv_layout(d, ref):
                continue                               # other UV layout: no donor hair would fit
            tdir = os.path.join(d, 'sourceimages', '#windx11')
            if Ftex.read(os.path.join(tdir, SKIN_TEXTURE + '.ftex')).format not in (2, 4, 11):
                continue                               # skin texture in a format we cannot write
            for n in os.listdir(tdir):                 # every texture must be readable
                if n.endswith('.ftex'):
                    Ftex.read(os.path.join(tdir, n)).image()
        except Exception:                          # noqa: BLE001 - try the next one
            continue
        alts = []                                      # alternatives for the touch-up window
        for _, x in best:
            if x == d or len(alts) >= 12:
                continue
            try:
                if shares_uv_layout(x, ref):
                    alts.append(x)
            except Exception:                      # noqa: BLE001
                continue
        BASES[pid] = [d] + alts
        if not quiet:
            print(f'{pid}: Basis-Kopf automatisch: {os.path.basename(d)} (Hautton-Abstand {dist:.1f}; '
                  f'weitere: {", ".join(os.path.basename(x) for x in alts[:6])})', flush=True)
        return d
    return ref


def shape_order(rgb, ref, idx, candidates, quiet, keep=40):
    """[(skin distance, folder)] reordered by face proportions (skin tone and smooth skin still count)."""
    from faceforge import hairmatch, head_match, landmarks
    from faceforge.reshape import expression_strength
    marks = landmarks.detect(np.ascontiguousarray(rgb))
    uvs, points = head_match.reference(ref)

    def progress(i, total):
        if not quiet:
            print(f'@@INDEX {i}/{total}', flush=True)
    population = head_match.build(list(idx['heads']), uvs, progress=progress)
    photo = head_match.features(head_match.frontal(marks, points))
    shape = head_match.distances(photo, population, expression_strength(marks))
    near = [(t[0], t[1]) for t in candidates if t[0] <= candidates[0][0] + SKIN_REACH and t[1] in shape]
    near.sort(key=lambda t: shape[t[1]] + t[0] / SKIN_PER_SHAPE)
    scored = []
    for dist, d in near[:keep]:
        try:
            tex = Ftex.read(os.path.join(d, 'sourceimages', '#windx11', SKIN_TEXTURE + '.ftex')).image()
            busy = hairmatch.skin_busyness(tex, idx['ref_uv'])
        except Exception:                                  # noqa: BLE001
            continue
        scored.append((shape[d] + dist / SKIN_PER_SHAPE + BUSY_WEIGHT * busy, dist, d))
    scored.sort()
    if scored and not quiet:
        print(f'Gesichtsform: bester Kopf {os.path.basename(scored[0][2])} (Formabstand {shape[scored[0][2]]:.2f}, '
              f'aus {len(near)} Köpfen mit ähnlichem Hautton)', flush=True)
    return [(dist, d) for _, dist, d in scored] or candidates[:15]


_INDEXES = {}       # face folders -> index: one look through them per build is enough


def _index(base_dir, quiet):
    from faceforge import hairmatch
    roots = tuple(GAME_FACES)
    if roots in _INDEXES:
        return _INDEXES[roots]

    errors = []

    def progress(i, total, d, err):
        if err:
            errors.append(os.path.basename(d))
        if not quiet:
            print(f'@@INDEX {i}/{total}', flush=True)
            if i == total and errors:
                print(f'  Haar-Index: {len(errors)} Ordner nicht lesbar und übersprungen', flush=True)
    _INDEXES[roots] = hairmatch.build_index(GAME_FACES, base_dir, progress=progress)
    return _INDEXES[roots]


def hair_colour(img, hair_dir, skin_tex, idx, colour=None, photo_feats=None, donor_feats=None):
    """{stem: texture} of the donor's hair textures recoloured to the photo's
    hair (relative to the skin texture skin_tex), plus the numbers."""
    from faceforge import hairmatch
    pf = hairmatch.photo_features(img) if photo_feats is None else photo_feats
    df = hairmatch.donor_features(hair_dir, idx['ref_uv']) if donor_feats is None else donor_feats
    if not df or df['colour'] is None or (pf['colour'] is None and colour is None):
        return {}, None
    if colour is not None:                       # chosen by the user: name or (r, g, b)
        target = np.asarray(hairmatch.HAIR_COLOURS.get(colour, colour), np.float64)
    else:
        target = hairmatch.texture_target(pf, hairmatch.texture_skin_colour(skin_tex, idx['ref_uv']))
    return hairmatch.recoloured_hair_textures(hair_dir, df, target), (df['colour'], target)


def has_hair_band(tile, photo_feats, rows=(0.07, 0.27), limit=0.0012):
    """A donor whose hair carries a bright band (hair band, cap rim) shows white streaks above the
    forehead in the render.  Only counts when the photo's own hair is dark (no white/blond hair)."""
    colour = photo_feats.get('colour')
    if colour is None or float(np.dot(colour, (0.299, 0.587, 0.114))) > 140:
        return False
    a = np.asarray(tile)[..., :3]
    h = a.shape[0]
    band = a[int(rows[0] * h):int(rows[1] * h)]
    white = band.min(-1) > 195
    return bool(white.mean() > limit)


def hair_mismatch(pf, f, overlap=None, best_overlap=None, recolour=True):
    """Why a donor's hair clearly does not fit the photo (None = fits).  Plausibility checks on top of
    the distance ranking: much longer, higher or wider than the photo, hair tied back, a poor outline
    overlap although other donors match, or (without recolouring) a very different colour."""
    from faceforge import hairmatch
    if f.get('tail', 0.0) >= hairmatch.TAIL_MIN:
        return 'hair tied back / long at the back, photo shows none'
    if f['side'] - pf['side'] > 0.12:
        return 'much wider at the sides than the photo'
    if f['top'] - pf['top'] > 0.20:
        return 'much higher than the photo'
    if overlap is not None and best_overlap and overlap < 0.20 and best_overlap > 0.35:
        return f'outline overlaps the photo\'s hair only {overlap:.0%}'
    if not recolour and pf.get('colour') is not None and f.get('colour') is not None \
            and hairmatch.colour_difference(pf, f) > 45:
        return 'hair colour very different from the photo'
    return None


def loose_hair(head, shot, photo_debug):
    """Why this donor does not fit when its hair hangs where the photo has none; None when it fits or cannot be
    measured."""
    from faceforge import hairmatch, landmarks
    try:
        marks = landmarks.detect(np.ascontiguousarray(shot['image']))
        if marks is None:
            return None
        alpha = head.front_hair_mask(shot['image'].shape[0], shot['frame'])
        share = hairmatch.hanging_hair(photo_debug['seg'], photo_debug['landmarks'], alpha, marks)
    except Exception:                                     # noqa: BLE001 (no model: keep the donor)
        return None
    return 'loose hair hangs below the nose, the photo shows none' if share > hairmatch.HANGING_LIMIT else None


def _try_donor(job, state):
    """(preview, reason it clearly does not fit, error) of one donor's hair on our head."""
    import copy
    d, f = job
    h = copy.deepcopy(state['head'])
    try:
        transplant_hair(h, d, ref_uv=state['ref_uv'], **beard_options(state['pf'], state['donor_beard']))
        if state['undercut']:                          # preview as built: sides shaved
            from faceforge.hair import shave_sides
            shave_sides(h, state['ref_uv'])
        texs = {SKIN_TEXTURE: state['skin_tex']}
        if state['recolour']:
            texs.update(hair_colour(None, d, state['skin_tex'], state, state['colour'],
                                    photo_feats=state['pf'], donor_feats=f)[0])
        shot = h.render(320, hair_layers=8, textures=texs)
        im = Image.fromarray(shot['image'])
        if has_hair_band(im, state['pf']):
            raise ValueError('white band in the hair (hair band / cap) does not match the photo')
        why = (hair_mismatch(state['pf'], f, state['overlaps'].get(d), state['best_overlap'], state['recolour'])
               if state['strict'] else None)
        if state['strict'] and why is None:
            why = loose_hair(h, shot, state['photo_debug'])
    except Exception as ex:
        return None, None, str(ex)
    return im, why, None


_DONOR_STATE = {}


def _donor_start(memory_limit, state):
    _worker_start(memory_limit)
    _DONOR_STATE.update(state)


def _donor_job(job):
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        result = _try_donor(job, _DONOR_STATE)
    return log.getvalue(), result


def try_donors(jobs, state):
    """Results of _try_donor in the order of `jobs`, computed ahead on several processor cores when possible."""
    number = build_processes(len(jobs))
    done = 0
    if number > 1:
        before = {name: os.environ.get(name) for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')}
        for name in before:
            os.environ[name] = str(max(1, (os.cpu_count() or 1) // number))
        ahead = parallel.ordered(_donor_job, jobs, number, initializer=_donor_start,
                                 initargs=(os.environ.get('FACEFORGE_MEMORY_LIMIT_GB'), state))
        try:
            for log, result in ahead:
                print(log, end='', flush=True)
                done += 1
                yield result
        finally:
            ahead.close()
            for name, value in before.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
    for job in jobs[done:]:
        yield _try_donor(job, state)


def pick_hair(head, img, pid, out_root, idx, recolour=True, quiet=False, n=24, buzz=False, colour=None,
              tail=False, donor_beard='auto', undercut=False, geometry_light=False, render_hair=False, own=False):
    """Rank up to n compatible donor heads; save a scrollable preview sheet
    and return the best compatible donor's folder."""
    import copy
    from faceforge import hairmatch
    from PIL import ImageDraw
    photo_debug = {}
    pf = hairmatch.photo_features(img, debug=photo_debug)
    if colour is not None:
        pf['colour'], pf['skin'] = list(map(float, hairmatch.HAIR_COLOURS.get(colour, colour))), None
    exclude = [os.path.join(r, pid) for r in GAME_FACES]
    best = hairmatch.suggest(pf, idx, n=4 * n, exclude=exclude, recolour=recolour, buzz=buzz, tail=tail,
                             undercut=undercut)
    # the player's own head from an installed facepack goes first, unless it clearly does not fit the photo
    mine = []
    if own and not (buzz or tail or undercut):
        mine = sorted(((hairmatch.distance(pf, e['features']), d, e['features'])
                       for d, e in idx['heads'].items() if os.path.basename(d) == pid and e.get('features')),
                      key=lambda t: t[0])[:1]
        best = mine + [t for t in best if os.path.basename(t[1]) != pid]
        if not mine and not quiet:
            print(f'{pid}: kein eigener Kopf in den Facepacks, Frisur wird nach dem Foto gesucht', flush=True)
    if not best:
        raise SystemExit('Kein Haar-Spender im Index gefunden')
    overlaps = {}
    if render_hair and not (buzz or tail or undercut):
        if not quiet:
            print(f'{pid}: Haarumrisse der besten Spender vergleichen', flush=True)
        best, overlaps = hairmatch.rank_by_silhouette(best, photo_debug, idx['ref_uv'])
        best = sorted(best, key=lambda t: t[1] not in [m[1] for m in mine])
    best = hairmatch.plain_hair_first(best, own=[m[1] for m in mine])
    # the photo as skin once (on the base hair), so the tiles look like the result
    skin_tex = np.asarray(photo_texture(head, img, geometry_light=geometry_light), np.float32) if render_hair else None
    tiles, usable = [], []
    rejected, fallback = [], []
    strict = not (buzz or tail or undercut)
    best_overlap = max(overlaps.values()) if overlaps else None
    own_why = None      # why the player's own hair was not taken
    if render_hair:
        state = dict(head=head, pf=pf, photo_debug=photo_debug, skin_tex=skin_tex, ref_uv=idx['ref_uv'],
                     recolour=recolour, colour=colour, donor_beard=donor_beard, undercut=undercut, strict=strict,
                     overlaps=overlaps, best_overlap=best_overlap)
        results = try_donors([(d, f) for _, d, f in best], state)
    for dist, d, f in best:
        if not render_hair:
            h = copy.deepcopy(head)
            try:
                transplant_hair(h, d, ref_uv=idx['ref_uv'], **beard_options(pf, donor_beard))
                if undercut:
                    from faceforge.hair import shave_sides
                    shave_sides(h, idx['ref_uv'])
                why = hair_mismatch(pf, f, recolour=recolour) if mine and d == mine[0][1] else None
                if why:
                    raise ValueError(why)
                SUGGESTED[pid] = []
                if mine and d == mine[0][1]:
                    OWN_HAIR[pid] = d
                return d
            except Exception as ex:
                error = str(ex)
        else:
            im, why, error = next(results)
        if error is not None:
            if mine and d == mine[0][1]:
                own_why = error
            if len(rejected) < 3:
                rejected.append(f'{os.path.basename(d)}: {error}')
            continue
        if why:                                         # clearly wrong: keep only as a last resort
            if mine and d == mine[0][1]:
                own_why = why
            if len(rejected) < 3:
                rejected.append(f'{os.path.basename(d)}: {why}')
            fallback.append((dist, d, im))
            continue
        usable.append(d)                               # this donor fits and renders on our head
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, 320, 22), fill=(0, 0, 0))
        dr.text((6, 5), f'{len(usable)}. {os.path.basename(d)}   Abstand {dist:.2f}', fill=(255, 255, 255))
        tiles.append(im)
        if len(usable) == n:
            break
    if render_hair:
        results.close()                                 # enough found: drop what was computed ahead
    if not usable and fallback:                         # everything looked wrong: better than none
        for dist, d, im in fallback[:n]:
            usable.append(d)
            dr = ImageDraw.Draw(im)
            dr.rectangle((0, 0, 320, 22), fill=(0, 0, 0))
            dr.text((6, 5), f'{len(usable)}. {os.path.basename(d)}   Abstand {dist:.2f} (unsicher)', fill=(255, 255, 255))
            tiles.append(im)
    if not usable:
        raise SystemExit('Keiner der Haar-Vorschläge passt auf diesen Basis-Kopf. ' + ' | '.join(rejected))
    ph = Image.fromarray(img)
    ph = ph.resize((max(1, int(ph.width * 320 / ph.height)), 320))
    cols = 4
    rows = (len(tiles) + 1 + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 320, rows * 320), (128, 128, 128))
    if ph.width > 320:
        ph = ph.crop(((ph.width - 320) // 2, 0, (ph.width - 320) // 2 + 320, 320))
    sheet.paste(ph, ((320 - ph.width) // 2, 0))
    for k, t in enumerate(tiles, 1):
        sheet.paste(t, ((k % cols) * 320, (k // cols) * 320))
    sheet.save(os.path.join(out_root, pid + '_haar_vorschlaege.png'))
    if not quiet:
        print(f'{pid}: Haar-Vorschläge (Farbe, Höhe, Breite, Bart aus dem Foto): '
              + ', '.join(os.path.basename(d) for d in usable))
        if usable[0] in overlaps:
            print(f'{pid}: Überlappung der Haarmaske beim gewählten Spender: {overlaps[usable[0]]:.0%}')
        if rejected:
            print('Übersprungene Haar-Spender (Auszug): ' + ' | '.join(rejected))
    SUGGESTED[pid] = usable
    if mine and usable[0] == mine[0][1] and not (fallback and usable[0] == fallback[0][1]):
        OWN_HAIR[pid] = usable[0]
    if mine and not quiet:
        print(f'{pid}: Frisur des Spielers aus dem Facepack übernommen ({usable[0]})' if pid in OWN_HAIR else
              f'{pid}: Die eigene Facepack-Frisur ist nicht verwendbar ({own_why}), Frisur nach Foto gewählt', flush=True)
    unsure = (not tiles or (fallback and usable[0] == fallback[0][1])
              or (usable[0] in overlaps and overlaps[usable[0]] < 0.30))
    HAIR_NOTES[pid] = 'unsure' if unsure else None
    return usable[0]


SUGGESTED = {}      # pid -> donor folders of the last hair ranking
OWN_HAIR = {}       # pid -> donor folder when the player's own facepack hair was taken
HAIR_NOTES = {}     # pid -> 'unsure' when only doubtful donors were left or the outline fits poorly
BASES = {}          # pid -> base heads of the last automatic choice (chosen one first)


STEPS = 8


def step(k, text):
    """Progress line for the window (not shown in its log)."""
    print(f'@@STEP {k}/{STEPS} {text}', flush=True)


def drop_beard(photo_feats, donor_beard):
    """Leave the hair donor's beard out?  donor_beard: 'auto' (when the photo
    shows no full beard), 'no' (always out), 'yes' (always keep)."""
    if donor_beard in ('no', 'yes'):
        return donor_beard == 'no'
    if 'full_beard' in photo_feats:       # moustache and chin beard are in the photo skin already
        return not photo_feats['full_beard']
    return photo_feats['beard'] < BEARD_PHOTO_MAX


def beard_options(photo_feats, donor_beard):
    """Arguments for transplant_hair: a beard that is left out also goes when it hangs together with the hair."""
    drop = drop_beard(photo_feats, donor_beard)
    return {'no_beard': drop, 'connected_beard': drop}


def fit_key(base_dir, img, fit_sides, use_flame=False, fronts=()):
    """Fingerprint the geometry, textures, models and photos used in the fit."""
    root = Path(__file__).resolve().parents[1]
    base = Path(base_dir).resolve()
    files = [base / '#Win' / 'face.fpk']
    files.extend(sorted((base / 'sourceimages' / '#windx11').glob('*.ftex')))
    files.extend(sorted(p for p in (root / 'models').iterdir()
                        if use_flame or p.name != 'flame2023_open.npz'))
    inputs = []
    for path in files:
        if path.is_file():
            stat = path.stat()
            inputs.append((str(path), stat.st_size, stat.st_mtime_ns))
    for rgb in (img, *(rgb for _, rgb in fit_sides)):
        inputs.append((rgb.shape, hashlib.sha256(rgb.tobytes()).hexdigest()))
    from faceforge.reshape import RESHAPE_VERSION
    parts = [4 if use_flame else 1, RESHAPE_VERSION, inputs]
    if fronts:                               # without extra front photos the key stays as it was
        from faceforge import multi_photo
        parts.append([multi_photo.VERSION, [hashlib.sha256(rgb.tobytes()).hexdigest() for _, rgb in fronts]])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def load_head_fit(path, key, head):
    """Read the pre-hair FPK and fit measurements from an earlier build."""
    original = head.face
    try:
        with ZipFile(path) as cache:
            meta = json.loads(cache.read('fit.json'))
            if meta['key'] != key:
                return None
            data = cache.read('face.fpk')
        measurements = meta['measurements']
        for field in ('rigid_error_px', 'rigid_error_after_px', 'max_move_mm'):
            float(measurements[field])
        head.face = FaceFpk.from_bytes(data)
        head.refresh()
        return data, measurements
    except Exception:  # an incomplete or unreadable cache is equivalent to a miss
        if head.face is not original:
            head.face = original
            head.refresh()
        return None


def build(photo, base_dir, pid, out_root, reshape=True, hair_dir=None, recolour=True, quiet=False,
          colour=None, donor_beard='auto', sides=(), name='', extras=False, hair_previews=24, scalp_mode='auto',
          use_flame=False, geometry_light=False, render_result=False, render_hair=False, beard_colour=None,
          skin_even=True, skin_smooth=0.0, eye_rings=0.0, skin_fit=False, brow_soften=0.0, own_hair=False,
          beard_from=None, beard_part=None):
    if reshape and use_flame:
        from faceforge.flame_prior import load_prior
        load_prior()
    head = Head(base_dir)
    from faceforge.eye_model import follow_lids, lid_points, lid_shift
    lids_before = lid_points(head)
    base_head = Head(base_dir) if render_result else None
    step(1, 'Foto lesen')
    img = np.asarray(load_photo(photo))
    dbg, shp, hr = {}, {}, {}
    keep = os.path.join(out_root, '_original', pid)
    fit_cache = os.path.join(keep, 'head-fit.zip')
    fitted_fpk = None
    # Validate once up front. Accepted oblique photos now help both the
    # geometry fit and the later UV texture fill.
    from faceforge.sidephoto import check as side_check, SidePhotoError
    from faceforge.multi_photo import is_front
    fit_sides, fronts = [], []               # turned head: cheeks and texture; from the front: helps with the shape
    for sp in sides or ():
        try:
            side_img = np.asarray(load_photo(sp))
            if is_front(side_img):
                fronts.append((sp, side_img))
                continue
            side_check(side_img)
            fit_sides.append((sp, side_img))
        except (SidePhotoError, OSError) as e:
            print('Seitenfoto %s übersprungen: %s' % (os.path.basename(sp), e), flush=True)
    if reshape:
        key = fit_key(base_dir, img, fit_sides, use_flame=use_flame, fronts=fronts)
        saved = load_head_fit(fit_cache, key, head)
        if saved is not None:
            fitted_fpk, shp = saved
            step(2, 'Vorhandene Kopfform verwenden')
            print(f'{pid}: Vorhandene Kopfform verwendet', flush=True)
        else:
            step(2, 'Kopfform anpassen')
            reshape_to_photo(head, img, side_photos=[im for _, im in fit_sides], debug=shp, use_flame=use_flame,
                             front_photos=[im for _, im in fronts])
            fitted_fpk = head.face.to_bytes()
            # Run both paths on the same FMDL precision before transferring hair.
            head.face = FaceFpk.from_bytes(fitted_fpk)
            head.refresh()
        if fronts:
            print(f"{pid}: Kopfform aus {shp.get('front_photos', 1)} Fotos von vorn", flush=True)
            why = {'no_face': 'kein Gesicht gefunden', 'small': 'Gesicht zu klein', 'turned': 'Kopf zu weit gedreht',
                   'different': 'passt nicht zum Hauptfoto', 'many': 'mehr Fotos als nötig'}
            for (sp, _), reason in zip(fronts, shp.get('front_left_out', ())):
                if reason:
                    print(f'{pid}: {os.path.basename(sp)} nicht für die Kopfform verwendet: {why[reason]}', flush=True)
        if use_flame:
            print(f"{pid}: FLAME-Kopfform: {shp.get('flame_landmarks', 0)} angepasste Punkte", flush=True)
    lids_moved = lid_shift(lids_before, lid_points(head)) if reshape else {}
    skin_base = None
    mode = hair_dir if hair_dir in ('auto', 'buzz', 'tail', 'bald', 'undercut') else 'donor'
    idx = _index(base_dir, quiet or mode == 'donor')
    ref_uv = idx['ref_uv']
    if mode == 'undercut':
        hair_dir = 'tail'
    if mode == 'bald':
        hair_dir = None
        from faceforge.hair import make_bald
        make_bald(head)
        step(3, f'Bis zu {hair_previews} Frisuren für die spätere Auswahl vorbereiten')
        if render_hair:
            try:
                pick_hair(head, img, pid, out_root, idx, recolour, quiet, n=hair_previews,
                          colour=colour, donor_beard=donor_beard, geometry_light=geometry_light, render_hair=True)
            except (Exception, SystemExit) as ex:
                print(f'{pid}: Frisurenkatalog übersprungen ({str(ex)[:180]})', flush=True)
    if hair_dir in ('auto', 'buzz', 'tail'):
        step(3, {'auto': 'Frisur suchen', 'buzz': 'Millimeterschnitt suchen', 'tail': 'Zopf / Dutt suchen'}[hair_dir] if mode != 'undercut' else 'Undercut-Frisur suchen')
        hair_dir = pick_hair(head, img, pid, out_root, idx, recolour, quiet, n=hair_previews, buzz=hair_dir == 'buzz',
                             colour=colour, tail=hair_dir == 'tail' and mode != 'undercut',
                             donor_beard=donor_beard, undercut=mode == 'undercut', geometry_light=geometry_light,
                             render_hair=render_hair, own=own_hair and mode == 'auto')
    hair_source = hair_dir
    if hair_dir and mode != 'donor' and os.path.abspath(hair_dir) != os.path.abspath(base_dir):
        # only a hairstyle the program chose itself: wear it to the same side as on the photo
        from faceforge.hair_mirror import matching_donor
        mirror_work = tempfile.TemporaryDirectory(prefix='faceforge-mirror-')     # needed until the files are written
        from faceforge.hair_band import without_band
        hair_dir = matching_donor(img, hair_dir, mirror_work.name)
        if hair_dir != hair_source:
            print(f'{pid}: Frisur passend zum Foto gespiegelt', flush=True)
        worn = hair_dir
        hair_dir = without_band(hair_dir, os.path.join(mirror_work.name, 'band'))
        if hair_dir != worn:
            print(f'{pid}: Stirnband der Frisur weggelassen', flush=True)
    if hair_dir:
        step(4, 'Haare einsetzen')
        from faceforge.hairmatch import photo_features
        try:
            transplant_hair(head, hair_dir, debug=hr, ref_uv=ref_uv,
                            **beard_options(photo_features(img), 'yes' if beard_colour and donor_beard != 'no' else donor_beard))
        except HairError as ex:
            raise SystemExit(f'Haar-Spender nicht verwendbar: {ex}') from ex
        skin_base = donor_skin_texture(hair_dir, base_dir, head.face.model('hair_high.fmdl'), ref_uv)
    beard_stems = []
    if beard_from and donor_beard != 'no':
        from faceforge.hair_beard import add_beard
        beard_work = tempfile.TemporaryDirectory(prefix='faceforge-beard-')    # needed until the files are written
        try:
            beard_stems = add_beard(head, beard_from, ref_uv, beard_work.name, beard_part)
        except HairError as ex:
            raise SystemExit(f'Bart-Spender nicht verwendbar: {ex}') from ex
        what = {'moustache': 'Schnurrbart', 'chin': 'Kinn- und Wangenbart'}.get(beard_part, 'Bart')
        print(f'{pid}: {what} von {os.path.basename(beard_from)} übernommen', flush=True)
    step(5, 'Foto-Textur')
    tex = photo_texture(head, img, base=skin_base, debug=dbg, geometry_light=geometry_light)
    if geometry_light and not quiet:
        fit = dbg['geometry_light_fit']
        if fit is None:
            print(f'{pid}: 3D-Lichtschätzung unsicher; Standardkorrektur verwendet', flush=True)
        else:
            print(f"{pid}: 3D-Lichtschätzung aus {fit['skin_samples']} Hautpixeln", flush=True)
    from faceforge.skinlight import blood, srm_gloss
    tex = Image.fromarray(np.clip(blood(np.asarray(tex, np.float32), ref_uv) + 0.5,
                                  0, 255).astype(np.uint8), 'RGBA')
    # clearly turquoise pixels are never skin: some photos and donors leave them behind
    from tools.touchup import fix_speckles, speckle_mask
    speckles = int(speckle_mask(np.asarray(tex)).sum())
    if speckles:
        tex = Image.fromarray(fix_speckles(np.asarray(tex)), 'RGBA')
        print(f'{pid}: {speckles} türkise Farbfehler in der Haut beseitigt', flush=True)
    # large pale or red patches of the photo look like stains on the smooth game texture
    if skin_even:
        from faceforge.skintone import even_skin_tone
        toned, tone = even_skin_tone(np.asarray(tex), ref_uv)
        dbg['skin_even'] = tone
        if tone['changed'] >= 0.75:
            tex = Image.fromarray(toned, 'RGBA')
            print(f"{pid}: Hautton ausgeglichen (Fleckigkeit {tone['before']} -> {tone['after']})", flush=True)
    if eye_rings > 0:                   # optional: dark red rings round the eyes of harsh photos
        from faceforge.skintone import calm_eye_rings
        ringed, ring_info = calm_eye_rings(np.asarray(tex), ref_uv, eye_rings)
        tex = Image.fromarray(ringed, 'RGBA')
        print(f'{pid}: Augenringe geglättet (Stärke {eye_rings:g}, bis {ring_info["changed"]} Helligkeitsstufen)', flush=True)
    if skin_smooth > 0:                 # optional: calm mid-scale patches of posterised / harshly lit photos
        from faceforge.skintone import smooth_skin
        tex = Image.fromarray(smooth_skin(np.asarray(tex), ref_uv, skin_smooth, sigma=14.0, light=0.9), 'RGBA')
        print(f'{pid}: Haut geglättet (Stärke {skin_smooth:g})', flush=True)
    if brow_soften > 0:                 # brows that are too dark / heavy (photo projection, base brows)
        from faceforge.skintone import soften_brows
        tex = Image.fromarray(soften_brows(np.asarray(tex), ref_uv, brow_soften), 'RGBA')
        print(f'{pid}: Brauen abgeschwächt (Stärke {brow_soften:g})', flush=True)
    # bright patches on the brow ridge and lids (orange glow in the game)
    from faceforge.skintone import calm_eye_surround
    calmed, calm = calm_eye_surround(np.asarray(tex), ref_uv)
    dbg['eye_surround'] = calm
    if calm['changed'] >= 1.0:
        tex = Image.fromarray(calmed, 'RGBA')
        print(f"{pid}: Glanzflecken an Brauen und Lidern gedämpft (bis {calm['changed']} Helligkeitsstufen)", flush=True)
    # shadows of the photo in the eye sockets: the game would shade them twice
    from faceforge.eyeshade import soften_eye_sockets
    base_skin = Head(base_dir).texture('face_bsm_alp')
    if base_skin is not None:
        tex = soften_eye_sockets(tex, base_skin, ref_uv)
    # side photos: cheeks, temples and jaw the front photo does not show
    used_sides = []
    from faceforge.sidephoto import side_texture
    good = [sp for sp, _ in fit_sides]
    side_images = {sp: im for sp, im in fit_sides}
    if sides:
        step(5, 'Seitenfotos')
    for sp in good:
        sd = {}
        try:
            fw = dbg['weight']
            if used_sides:
                fw = np.maximum(np.asarray(fw, np.float32), np.asarray(dbg['side_weight'], np.float32))
            tex = side_texture(head, side_images[sp], tex, fw, mirror=len(good) == 1, debug=sd,
                               ref_uv=ref_uv)
            dbg['side_weight'] = sd['side_weight'] if 'side_weight' not in dbg else Image.fromarray(
                np.maximum(np.asarray(dbg['side_weight']), np.asarray(sd['side_weight'])))
            used_sides.append(sp)
            print('Seitenfoto %s: Kopf %.0f° gedreht, %d Punkte, Passfehler %.1f px, ergänzt %.0f%% der Haut'
                  % (os.path.basename(sp), abs(sd['yaw']), sd['side_landmarks'], sd['side_error_px'],
                     100 * sd['side_coverage']), flush=True)
        except (SidePhotoError, OSError) as e:
            print('Seitenfoto %s übersprungen: %s' % (os.path.basename(sp), e), flush=True)
    hair_tex, colours = {}, None
    if hair_dir and recolour:
        hair_tex, colours = hair_colour(img, hair_dir, np.asarray(tex, np.float32), idx, colour)
    if beard_stems and (recolour or beard_colour):       # the second donor's beard gets its colour by itself
        from faceforge.hair_beard import PREFIX
        beard_tex, _ = hair_colour(img, beard_from, np.asarray(tex, np.float32), idx, beard_colour or colour)
        hair_tex.update({PREFIX + s: t for s, t in beard_tex.items() if PREFIX + s in beard_stems})
    if hair_dir and not beard_stems and donor_beard != 'no' and (beard_colour or recolour):
        from faceforge import hairmatch
        features = hairmatch.donor_features(hair_dir, idx['ref_uv'])
        target = hairmatch.HAIR_COLOURS[beard_colour] if beard_colour else None
        if target is None:
            # no colour given: the beard of the photo, when it shows one and the donor's beard has textures of its own
            pf = hairmatch.photo_features(img)
            if pf['beard'] >= BEARD_PHOTO_MAX and pf.get('beard_rgb') and features and features.get('beard_only_textures'):
                target = tuple(pf['beard_rgb'])
                print(f"{pid}: Bartfarbe aus dem Foto RGB {tuple(int(c) for c in target)}", flush=True)
        if target is not None:
            hair_tex.update(hairmatch.recoloured_beard_textures(hair_dir, features, target))
    step(6, 'Kopfhaut-Haartextur bereinigen' if mode == 'bald' else 'Haar- und Hauttexturen abstimmen')
    # hair colour on the scalp of the skin texture, down to the photo's hairline
    from faceforge import hairmatch
    from faceforge.scalp import has_crown_hair, photo_hairline, paint_scalp
    stubble = mode in ('buzz', 'undercut')
    paint = mode != 'bald' and (scalp_mode == 'photo' or (
        scalp_mode == 'auto' and (stubble or not has_crown_hair(head, ref_uv))))
    hl, _ = photo_hairline(img) if paint else (None, 0.0)
    if mode == 'bald':
        skin = hairmatch.texture_skin_colour(np.asarray(tex, np.float32), ref_uv)
        if skin is not None:
            tex, _ = paint_scalp(tex, head.face.model('hair_high.fmdl'), ref_uv, 0.0, skin, density=0.97,
                                 bald=True)
    if mode == 'undercut':
        from faceforge.hair import shave_sides
        dbg['shaved'] = shave_sides(head, ref_uv)
    if paint and stubble and hl is None:
        hl = 0.15
    if hl is not None:
        if colour is not None:
            target = np.asarray(hairmatch.HAIR_COLOURS.get(colour, colour), np.float64)
        elif colours is not None:
            target = np.asarray(colours[1], np.float64)
        else:
            pf = hairmatch.photo_features(img)
            target = None if pf['colour'] is None else hairmatch.texture_target(
                pf, hairmatch.texture_skin_colour(np.asarray(tex, np.float32), ref_uv))
        if target is not None:
            tex, painted = paint_scalp(tex, head.face.model('hair_high.fmdl'), ref_uv, max(hl, -0.05), target,
                                       density=0.6 if stubble else 0.97,
                                       photo_weight=np.asarray(dbg['weight'], np.float32) / 255.0
                                       if 'weight' in dbg else None)
            dbg['scalp_painted'] = painted
    # last skin step: the colour of the band over the eyes to the skin's (lightness stays)
    from faceforge.skintone import match_eye_hue
    tex = Image.fromarray(match_eye_hue(np.asarray(tex), ref_uv), 'RGBA')
    print(f"{pid}: Farbton an Brauen und Lidern zur Haut angeglichen", flush=True)
    from faceforge.skintone import deepen_brows
    deeper, extra = deepen_brows(np.asarray(tex), ref_uv)
    if extra > 0.3:
        tex = Image.fromarray(deeper, 'RGBA')
        print(f"{pid}: Brauen kräftiger (im Mittel {extra:.1f} Helligkeitsstufen dunkler)", flush=True)
    from faceforge.skintone import add_skin_grain
    grained, grain = add_skin_grain(np.asarray(tex), ref_uv)
    if grain:
        tex = Image.fromarray(grained, 'RGBA')
        print(f"{pid}: feine Hautporen ergänzt (Körnung {grain:.1f} Helligkeitsstufen)", flush=True)
    from faceforge.skinstage import texture_stage
    dbg['skin_stage'], _ = texture_stage(tex, ref_uv)
    if dbg['skin_stage']:
        print('Körper-Hautfarbe: Stufe %d (1 hell … 6 dunkel) im Aussehen-Satz '
              '(PlayerAppearance / Editor) einstellen, damit Arme und Hals zum Gesicht passen'
              % dbg['skin_stage'], flush=True)
    step(7, 'Dateien schreiben')
    dst = os.path.join(out_root, pid)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(os.path.join(dst, '#Win'))
    tdir = os.path.join(dst, 'sourceimages', '#windx11')
    os.makedirs(tdir)
    # models: the base head (reshaped), texture folder renamed to the player's id
    face = head.face
    face.set_face_id(pid)
    if lids_moved and 'face_diff.bin' in face.fpk.names():
        face.fpk.set('face_diff.bin', follow_lids(face.fpk.get('face_diff.bin'), lids_moved))
    face.write(os.path.join(dst, '#Win', 'face.fpk'))
    src_fpkd = os.path.join(base_dir, '#Win', 'face.fpkd')
    if os.path.exists(src_fpkd):
        shutil.copy2(src_fpkd, os.path.join(dst, '#Win', 'face.fpkd'))
    # textures: every one the models name in the player's folder, from the base
    # head or the hair donor; the skin is the new one
    needed = sorted({os.path.splitext(os.path.basename(p))[0] for ps in face.texture_paths().values()
                     for p in ps if '/face/real/%s/' % pid in p} | {'eye_occlusion_alp'})
    for stem in needed:
        src = head.texture_path(stem)
        if stem in SMOOTHED_MAPS and 'replaced' in dbg and os.path.exists(src) \
                and Ftex.read(src).format in (2, 4, 11):          # others are copied as they are
            # relief and shine of the base head's own features (brows, wrinkles, beard)
            # would not match the photo: keep pores and broad shape only
            ft = Ftex.read(src)
            m = soften_features(np.asarray(ft.image(), np.float32), dbg['replaced'])
            if stem == 'face_srm':
                m = srm_gloss(m, ref_uv)
                from faceforge.skintone import level_gloss
                m, levelled = level_gloss(m, ref_uv)
                if levelled:
                    print(f"{pid}: Glanzkarte des Basis-Kopfes an Stirnrand und Schläfen abgeglichen (flach)", flush=True)
            ft.write_with(Image.fromarray(np.clip(m + 0.5, 0, 255).astype(np.uint8), 'RGBA'),
                          os.path.join(tdir, stem + '.ftex'))
        elif stem in hair_tex and os.path.exists(src):
            Ftex.read(src).write_with(Image.fromarray(np.clip(hair_tex[stem] + 0.5, 0, 255).astype(np.uint8), 'RGBA'),
                                      os.path.join(tdir, stem + '.ftex'))
        elif stem != SKIN_TEXTURE and os.path.exists(src):
            shutil.copy2(src, os.path.join(tdir, stem + '.ftex'))
    sdir = os.path.join(base_dir, 'sourceimages', '#windx11')
    Ftex.read(os.path.join(sdir, SKIN_TEXTURE + '.ftex')).write_with(tex, os.path.join(tdir, SKIN_TEXTURE + '.ftex'))
    if skin_fit:                        # skin tone of the finished face fitted to the photo (render -> measure -> shift)
        from faceforge import skin_fit as fitter
        template = Ftex.read(os.path.join(sdir, SKIN_TEXTURE + '.ftex'))
        tex, fit_info = fitter.fit(dst, tex, lambda t: template.write_with(t, os.path.join(tdir, SKIN_TEXTURE + '.ftex')),
                                   np.asarray(load_photo(photo).convert('RGB')), dbg.get('photo_landmarks'), ref_uv)
        dbg['skin_fit'] = fit_info
        if fit_info.get('fitted'):
            print(f"{pid}: Hautton ans Foto angepasst (Abstand dE {fit_info['before']} -> {fit_info['after']})", flush=True)
    missing = [s for s in needed if not os.path.exists(os.path.join(tdir, s + '.ftex'))]
    # every texture must read back completely (each mip level as its table says)
    for f in os.listdir(tdir):
        try:
            Ftex.read(os.path.join(tdir, f))
        except Exception as ex:
            raise SystemExit(f'Textur {f} ist fehlerhaft ({ex}) - nicht ins Spiel kopieren!')
    step(8, 'Vorschau' if render_result else 'Abschließen')
    preview = os.path.join(out_root, pid + '_vorschau.png')
    likeness_value, measures_value = None, None
    if render_result:
        likeness_value, measures_value = save_preview(base_head, dst, photo, out_root, pid,
                                                      photo_landmarks=dbg.get('photo_landmarks'))
        if likeness_value is not None or measures_value:
            from faceforge import face_score, measures
            total = face_score.score(measures_value)
            print(f'{pid}: Vergleich mit dem Foto: ' + ('' if total is None else f'{total} von 100 · ')
                  + measures.summary(measures_value or {}, likeness_value), flush=True)
    elif os.path.isfile(preview):
        os.remove(preview)
    hair_sheet = os.path.join(out_root, pid + '_haar_vorschlaege.png')
    if not render_hair and os.path.isfile(hair_sheet):
        os.remove(hair_sheet)
    # what was used, for the touch-up window (and the original textures it starts from)
    if os.path.isdir(keep):
        shutil.rmtree(keep)
    shutil.copytree(tdir, keep)
    shutil.copy2(os.path.join(dst, '#Win', 'face.fpk'), os.path.join(keep, 'face.fpk'))   # for the shape sliders
    if fitted_fpk is not None:
        try:
            with ZipFile(fit_cache, 'w') as cache:
                cache.writestr('fit.json', json.dumps({'key': key, 'measurements': shp}))
                cache.writestr('face.fpk', fitted_fpk)
        except OSError as ex:
            print(f'{pid}: Kopfform konnte nicht zwischengespeichert werden: {ex}', flush=True)
    info_p = os.path.join(out_root, pid + '_info.json')
    dirs = [os.path.abspath(d) for d in SUGGESTED.get(pid, [])]
    if render_hair and not dirs and mode == 'donor' and os.path.exists(info_p):
        try:
            old = json.load(open(info_p, encoding='utf-8'))
            dirs = old.get('suggestion_dirs', [])
            if not dirs:                             # older info: numbers only
                for s in old.get('suggestions', []):
                    try:
                        dirs.append(find_base(s))
                    except SystemExit:
                        pass
        except (OSError, ValueError):
            dirs = []
    bases = [os.path.abspath(d) for d in BASES.get(pid, [])]
    if not bases and os.path.exists(info_p):         # base chosen by hand: keep the old alternatives
        try:
            bases = json.load(open(info_p, encoding='utf-8')).get('base_dirs', [])
        except (OSError, ValueError):
            bases = []
    info = {'photo': os.path.abspath(photo), 'base': os.path.abspath(base_dir), 'id': pid,
            'hair_mode': mode,
            'scalp_mode': scalp_mode,
            'use_flame': use_flame,
            'render_result': render_result, 'render_hair': render_hair,
            'geometry_light': geometry_light,
            'geometry_light_fit': dbg.get('geometry_light_fit'),
            'scalp_painted': dbg.get('scalp_painted', 0.0),
            'hair': os.path.abspath(hair_source) if hair_dir else '', 'recolour': recolour, 'reshape': reshape,
            'hair_colour': colour or '', 'beard_colour': beard_colour or '', 'donor_beard': donor_beard, 'beard_from': beard_from or '', 'beard_part': (beard_part or '') if beard_from else '', 'skin_stage': dbg.get('skin_stage'), 'skin_even': dbg.get('skin_even'), 'hair_note': HAIR_NOTES.get(pid),
            'likeness': likeness_value, 'measures': measures_value,
            'sides': [os.path.abspath(x) for x in [*used_sides, *(sp for sp, _ in fronts)]], 'shape_fit': shp,
            'suggestions': [os.path.basename(d) for d in dirs], 'suggestion_dirs': dirs,
            'base_suggestions': [os.path.basename(d) for d in bases], 'base_dirs': bases, 'adjust': {}}
    if os.path.exists(info_p):                      # a rebuild keeps the variants of the same photo
        try:
            old = json.load(open(info_p, encoding='utf-8'))
            if old.get('photo') == info['photo'] and old.get('variants'):
                info['variants'] = old['variants']
        except (OSError, ValueError):
            pass
    json.dump(info, open(info_p, 'w', encoding='utf-8'), indent=1)
    if extras:
        from faceforge.exports import write_miniface
        try:
            mini = write_miniface(np.asarray(load_photo(photo)), dbg['photo_landmarks'], out_root, pid)
            if not quiet:
                print(f'Miniface: {mini}')
        except Exception as e:                      # the face itself is done
            print(f'Miniface nicht erstellt: {e}')
    if not quiet:
        print(f'{pid}: Basis {os.path.basename(base_dir)}, Passfehler {dbg["landmark_error_warped_px"]:.2f} px, '
              f'Foto deckt {dbg["coverage"]:.0%} der Haut ab'
              + (f', Kopfform passt zu {shape_percent(shp, dbg):.0f} % (vorher {shape_percent(shp, dbg, True):.0f} %), '
                 f'bis {shp["max_move_mm"]:.0f} mm verschoben' if shp else '')
              + (f', Tiefe aus dem Foto (r={shp["depth_model_r"]:.2f})'
                 if shp and (shp.get('depth_model_r') or 0) > 0.6 else '')
              + (f', Haare von {os.path.basename(hair_dir)} (im Mittel {hr["hair_move_mm_mean"]:.1f} mm angepasst'
                 + (f', Bart des Spenders entfernt' if hr.get('beard_hidden') else '') + ')'
                 if hr else '')
              + (f', Haarfarbe RGB {tuple(int(v) for v in colours[0])} -> {tuple(int(v) for v in colours[1])}'
                 if colours else '')
              + f' -> {dst}' + (f'  FEHLEN: {missing}' if missing else ''))
    return dst, missing


def shape_percent(shp, dbg, before=False):
    """Head-shape fit in percent: 100 minus the mean landmark deviation in
    percent of the face height (forehead top to chin) in the photo."""
    L = dbg.get('photo_landmarks')
    if L is None:
        return float('nan')
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    e = shp['rigid_error_px' if before else 'rigid_error_after_px']
    return max(0.0, 100.0 - 100.0 * e / max(fh, 1.0))


def save_preview(base_head, dst, photo, out_root, pid, done=None, photo_landmarks=None):
    """<id>_vorschau.png: base head, the written folder read back (front, turned), photo."""
    a = base_head.render(512, hair_layers=8)['image']
    done = done if done is not None else Head(dst)
    b = done.render(512, hair_layers=8)['image']
    c = done.render(512, rotation=_yaw(35), hair_layers=8)['image']
    ph = load_photo(photo)
    ph = ph.resize((max(1, int(ph.width * 512 / ph.height)), 512))
    pv = Image.new('RGB', (512 * 3 + ph.width, 512), (128, 128, 128))
    for i, im in enumerate((a, b, c)):
        pv.paste(Image.fromarray(im), (512 * i, 0))
    pv.paste(ph, (1536, 0))
    pv.save(os.path.join(out_root, pid + '_vorschau.png'))
    return likeness_of(load_photo(photo), photo_landmarks, b)


def likeness_of(photo_rgb, photo_landmarks, face_rgb):
    """(DINOv2 look-alike number, {skin, hair, iris} Delta E) of the photo and the front render; each None when
    it cannot be measured (DINOv2 model missing, no face found)."""
    try:
        from faceforge import face_score, landmarks, likeness, measures
        if photo_landmarks is None:
            return None, None
        marks = landmarks.detect(np.ascontiguousarray(face_rgb))
        if marks is None:
            return None, None
        photo_rgb = np.asarray(photo_rgb)
        value = None
        if likeness.available():
            value = round(likeness.likeness(likeness.vector(photo_rgb, photo_landmarks),
                                            likeness.vector(face_rgb, marks)), 3)
        return value, {**measures.compare(photo_rgb, photo_landmarks, face_rgb, marks),
                       **face_score.beards(photo_rgb, np.asarray(face_rgb))}
    except Exception:
        return None, None


def _yaw(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


def choice_score(info):
    """Which of several builds to keep: the look of the face (DINOv2, brows to chin) and of the hair, which that
    number does not see.  The DINOv2 model is not part of the download: without it the hair alone decides.
    None when nothing could be measured."""
    value, m = info.get('likeness'), info.get('measures') or {}
    if value is None:
        if m.get('hair_overlap') is None and m.get('hair') is None:
            return None
        value = 0.0
    overlap, colour = m.get('hair_overlap'), m.get('hair')
    return (value + HAIR_SHAPE_WEIGHT * (overlap if overlap is not None else 0.0)
            - HAIR_COLOUR_WEIGHT * min(colour if colour is not None else 40.0, 40.0))


def variant(info, out_root, pid, variants_dir):
    """One built variant for the comparison window: its numbers and a copy of its preview."""
    donor = info.get('hair', '')
    picture = os.path.join(variants_dir, os.path.basename(donor) + '.png')
    preview = os.path.join(out_root, pid + '_vorschau.png')
    if not os.path.isfile(preview):
        return None
    shutil.copy2(preview, picture)
    return {'hair': donor, 'preview': os.path.abspath(picture), 'score': choice_score(info),
            'likeness': info.get('likeness'), 'measures': info.get('measures')}


BUILD_MEMORY = 1536 * 1024**2   # memory one process building a whole face is allowed for


def build_processes(count):
    """How many of the best-of builds may run at the same time; 1 = one after another."""
    cfg = performance.current_options()
    if cfg['energy_saving']:
        return 1
    number = min(count, performance.threads(cfg))
    used, total = performance.physical_memory()
    if total:
        number = min(number, int((total - used) / 2 // BUILD_MEMORY))
    return max(1, number)


def _worker_start(memory_limit):
    if memory_limit is None:                # parallel.run lowers it for reading; a build keeps the user's
        os.environ.pop('FACEFORGE_MEMORY_LIMIT_GB', None)
    else:
        os.environ['FACEFORGE_MEMORY_LIMIT_GB'] = memory_limit
    parent = multiprocessing.parent_process()

    def follow():                           # "Stop" ends only the build itself: go with it
        parent.join()
        os._exit(1)
    threading.Thread(target=follow, daemon=True).start()


def _alternative(job, capture=True):
    """(printed text, error or None) of one more build; also runs in a process of its own."""
    global LIGHT_FIX
    options, state = job
    if state:
        LIGHT_FIX, stores = state
        for store, values in zip((SUGGESTED, OWN_HAIR, HAIR_NOTES, BASES), stores):
            store.clear()
            store.update(values)
        photo_points.use(options['photo'])
    log, error = io.StringIO(), None
    with contextlib.redirect_stdout(log) if capture else contextlib.nullcontext():
        try:
            build(**options)
        except (Exception, SystemExit) as problem:
            error = str(problem)
    # the steps were not seen live, replaying them would confuse the progress bar
    text = ''.join(line for line in log.getvalue().splitlines(True) if not line.startswith('@@'))
    return text, error


def build_all(jobs):
    """Results of _alternative in the order of `jobs`, on several processor cores when possible."""
    number = build_processes(len(jobs))
    done = [None] * len(jobs)
    if number > 1:
        state = (LIGHT_FIX, [dict(s) for s in (SUGGESTED, OWN_HAIR, HAIR_NOTES, BASES)])
        for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
            os.environ[name] = str(max(1, (os.cpu_count() or 1) // number))
        done = parallel.run(
            _alternative, [(options, state) for options in jobs], number, chunk=1,
            initializer=_worker_start, initargs=(os.environ.get('FACEFORGE_MEMORY_LIMIT_GB'),),
            progress=lambda n, of: print(f'@@STEP {STEPS}/{STEPS} Frisuren vergleichen {n}/{of}', flush=True))
    for options, result in zip(jobs, done):
        yield result if result is not None else _alternative((options, None), capture=False)


def keep_best(a, options):
    """--best-of: build the other top hair suggestions into a scratch folder each; the one with the highest likeness
    to the photo replaces the result in a.out (nothing is replaced when the number cannot be computed)."""
    import shutil
    import tempfile
    info_p = os.path.join(a.out, a.id + '_info.json')
    info = json.load(open(info_p, encoding='utf-8'))
    best, best_dir = choice_score(info), info.get('hair', '')
    if best is None:
        print('Beste Frisur: nichts messbar, Ergebnis bleibt', flush=True)
        return
    others = [d for d in info.get('suggestion_dirs', []) if os.path.normcase(os.path.abspath(d)) != os.path.normcase(best_dir)]
    if getattr(a, 'beard_search', False):
        # hair and beard together: only donors that carry a beard of their own, built with it
        from beard_donors import scan
        from faceforge.hairmatch import reference_uvs
        ref_uv = reference_uvs(best_dir) if best_dir else None
        keep = []
        for donor in info.get('suggestion_dirs', []):
            try:
                found = scan(donor, ref_uv)
            except Exception:                                                  # noqa: BLE001 (donor unreadable: skip)
                found = None
            if found and found['beard_triangles'] >= 40:
                keep.append(donor)
        print(f'Bart-Suche: {len(keep)} von {len(info.get("suggestion_dirs", []))} Vorschlägen haben einen eigenen Bart', flush=True)
        if not keep:
            return
        others = keep
        best, best_dir = None, ''
    variants_dir = os.path.join(a.out, '_varianten', a.id)
    shutil.rmtree(variants_dir, ignore_errors=True)
    os.makedirs(variants_dir)
    variants = [variant(info, a.out, a.id, variants_dir)]
    if best is not None:
        print(f'Beste Frisur: erste Wahl {os.path.basename(best_dir)}, Bewertung {best:.3f}', flush=True)
    donors = others[:max(0, a.best_of - (0 if getattr(a, 'beard_search', False) else 1))]
    beard = 'yes' if getattr(a, 'beard_search', False) else None
    with tempfile.TemporaryDirectory(prefix='faceforge-best-') as scratch:
        jobs = [options(os.path.join(scratch, str(n)), donor, True, beard) for n, donor in enumerate(donors)]
        for job in jobs:
            os.makedirs(job['out_root'])
        for donor, job, (log, error) in zip(donors, jobs, build_all(jobs)):
            tmp = job['out_root']
            print(log, end='', flush=True)
            try:
                if error is not None:
                    raise RuntimeError(error)
                built = json.load(open(os.path.join(tmp, a.id + '_info.json'), encoding='utf-8'))
                value = choice_score(built)
                variants.append(variant(built, tmp, a.id, variants_dir))
            except (Exception, SystemExit) as error:
                print(f'Beste Frisur: {os.path.basename(donor)} übersprungen ({error})', flush=True)
                continue
            print(f'Beste Frisur: {os.path.basename(donor)} {value}', flush=True)
            if value is not None and (best is None or value > best):
                best, best_dir = value, donor
                shutil.rmtree(os.path.join(a.out, a.id), ignore_errors=True)
                shutil.copytree(tmp, a.out, dirs_exist_ok=True)
    info = json.load(open(info_p, encoding='utf-8'))
    info['variants'] = sorted((v for v in variants if v), key=lambda v: -(v['score'] or 0))
    json.dump(info, open(info_p, 'w', encoding='utf-8'), indent=1)
    if best is not None:
        print(f'Beste Frisur: gewählt {os.path.basename(best_dir)} ({best:.3f})', flush=True)


def refine_face(a, options, hair):
    """--refine: try better settings beside the finished face and note what came closer to the photo in
    <id>_info.json ('refined').  The face itself stays as it is."""
    from faceforge import face_score, hair_beard, refine
    from faceforge.hairmatch import photo_features
    info_p = os.path.join(a.out, a.id + '_info.json')
    if not os.path.isfile(info_p):
        raise SystemExit('Dieses Face muss zuerst gebaut werden.')
    current = dict(options(a.out, hair, True), extras=False, render_hair=False)
    pictures = os.path.join(a.out, '_varianten', a.id + '_refine')
    shutil.rmtree(pictures, ignore_errors=True)
    os.makedirs(pictures)
    features = photo_features(np.asarray(load_photo(a.photo)))
    kind, found = hair_beard.select_for_photo(hair_beard.load_index(), features, GAME_FACES)
    donors, layout = [], hair_beard.skin_layout(current['base_dir']) if found else None
    for _, folders in found[:60]:
        folder = next((f for f in folders if hair_beard.fits(f, layout)), None)
        if folder:
            donors.append(folder)
        if len(donors) > refine.BEARDS:                     # one more: the beard in use is left out
            break
    if kind and not donors:
        print('Kein Bart-Spender im durchsuchten Bestand: im Fenster „Bart per Bild wählen“ einmal alles durchsuchen',
              flush=True)
    fit = os.path.join(a.out, '_original', a.id, 'head-fit.zip')
    count = 0
    with tempfile.TemporaryDirectory(prefix='faceforge-refine-') as scratch:
        def build_these(settings):
            nonlocal count
            jobs = []
            for one in settings:
                count += 1
                root = os.path.join(scratch, str(count))
                keep = os.path.join(root, '_original', a.id)
                os.makedirs(keep)
                if os.path.isfile(fit):                     # the head shape does not change
                    shutil.copy2(fit, keep)
                jobs.append(dict(one, out_root=root))
            out = []
            for job, (log, error) in zip(jobs, build_all(jobs)):
                print(log, end='', flush=True)
                root = job['out_root']
                try:
                    if error is not None:
                        raise RuntimeError(error)
                    with open(os.path.join(root, a.id + '_info.json'), encoding='utf-8') as stream:
                        built = json.load(stream)
                    picture = os.path.join(pictures, os.path.basename(root) + '.png')
                    shutil.copy2(os.path.join(root, a.id + '_vorschau.png'), picture)
                    out.append({'hair': built.get('hair', ''), 'preview': os.path.abspath(picture),
                                'likeness': built.get('likeness'), 'measures': built.get('measures')})
                except (OSError, ValueError, RuntimeError) as problem:
                    print(f'Verbessern: ein Versuch übersprungen ({problem})', flush=True)
                    out.append(None)
            return out
        first, good = refine.run(current, build_these, features, donors,
                                 log=lambda text: print('Verbessern: ' + text, flush=True))
    with open(info_p, encoding='utf-8') as stream:
        info = json.load(stream)
    info['refined'] = [] if first is None else [dict(first, change={})] + [dict(r, change=c) for c, r in good]
    with open(info_p + '.tmp', 'w', encoding='utf-8') as stream:
        json.dump(info, stream, indent=1)
    os.replace(info_p + '.tmp', info_p)
    if first is None:
        print('Verbessern: das Face konnte nicht mit dem Foto verglichen werden', flush=True)
        return
    best = face_score.score(good[0][1]['measures']) if good else None
    print(f"Verbessern: jetzt {face_score.score(first['measures'])} von 100, "
          + (f'bester Vorschlag {best} von 100' if good else 'kein besserer Vorschlag'), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--photo', required=True)
    ap.add_argument('--side', action='append', default=[],
                    help='Seitenfoto derselben Person (Kopf etwa 20-65 Grad gedreht), auch mehrmals')
    ap.add_argument('--base', required=True, help='Kopfordner oder ID eines Gesichts im Spielordner, '
                                                  'oder "auto": passender Hautton, ohne Bart')
    ap.add_argument('--base-match', choices=('skin', 'shape'), default='skin',
                    help='Mit --base auto: Basiskopf nach Hautton (skin) oder nach Gesichtsform (shape) wählen')
    ap.add_argument('--id', required=True, help='Spieler-ID für Ordner und Texturpfade')
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--name', default='', help='Spielername (nur für die Anzeige)')
    ap.add_argument('--no-miniface', action='store_true', help='kein Miniface minifaces/player_<id>.dds')
    ap.add_argument('--scalp-mode', choices=('auto', 'donor', 'photo'), default='auto',
                    help='zusätzliche Kopfhautbemalung: automatisch, nur Vorlage, oder nach Foto')
    ap.add_argument('--hair-previews', type=int, choices=HAIR_PREVIEW_COUNTS, default=24,
                    help='Anzahl der Frisurenvorschauen bei automatischer Auswahl oder Glatze')
    ap.add_argument('--no-reshape', action='store_true', help='Kopfform der Basis lassen (nur Schritt 2)')
    ap.add_argument('--flame', action='store_true', help='FLAME 2023 Open bei der Kopfform-Anpassung verwenden')
    ap.add_argument('--render-result', action='store_true', help='3D-Ergebnisvorschau erstellen')
    ap.add_argument('--render-hair', action='store_true', help='Frisurenvorschauen und Haarumrissvergleich erstellen')
    ap.add_argument('--geometry-light', action='store_true', help='Beleuchtung aus der 3D-Kopfform schätzen')
    ap.add_argument('--skin-smooth', type=float, default=0.0, metavar='0..1',
                    help='Hautflecken eines kontrastreichen Fotos glätten (0 = aus, 1 = stark)')
    ap.add_argument('--eye-rings', type=float, default=0.0, metavar='0..1',
                    help='dunkelrote Ringe um die Augen eines kontrastreichen Fotos ausgleichen (0 = aus)')
    ap.add_argument('--no-light-fix', action='store_true',
                    help='Belichtung, Farbstich und Seitenschatten des Fotos nicht korrigieren')
    ap.add_argument('--no-skin-fit', action='store_true', help='Hautton nicht an das Foto anpassen (Standard: anpassen)')
    ap.add_argument('--brow-soften', type=float, default=0.7, metavar='0..1',
                    help='zu dunkle Brauen abschwächen (Standard 0.7, 0 = aus)')
    ap.add_argument('--no-skin-even', action='store_true', help='Hautton nicht ausgleichen (grosse helle/rote Flecken bleiben)')
    ap.add_argument('--hair', help='Kopfordner oder ID des Haar-Spenders (Schritt 4), "auto" für den '
                                   'passendsten aus dem Spielordner, "buzz" für den passendsten '
                                   'Millimeterschnitt, "tail" für Zopf / Dutt, "bald" für Glatze, "undercut" für Dutt mit rasierten Seiten; '
                                   'ohne: Haare der Basis')
    ap.add_argument('--own-hair', action='store_true',
                    help='bei --hair auto zuerst die Frisur des Spielers mit dieser ID aus den Face-Ordnern nehmen')
    ap.add_argument('--keep-hair-colour', action='store_true',
                    help='Haarfarbe des Spenders lassen (sonst auf die Farbe im Foto umgefärbt)')
    ap.add_argument('--hair-colour', help='feste Haarfarbe statt aus dem Foto: schwarz, dunkelbraun, braun, '
                                          'hellbraun, dunkelblond, blond, hellblond, rot, grau')
    from faceforge.hairmatch import HAIR_COLOURS
    ap.add_argument('--beard-colour', choices=tuple(HAIR_COLOURS), help='Independent beard-only texture colour')
    ap.add_argument('--donor-beard', choices=('auto', 'no', 'yes'), default='auto',
                    help='Bart des Haar-Spenders: auto (nur wenn das Foto Vollbart zeigt), no, yes')
    ap.add_argument('--beard-from', help='Bart von einem zweiten Spender (Kopfordner oder ID)')
    ap.add_argument('--beard-part', choices=('moustache', 'chin'),
                    help='Mit --beard-from: nur den Schnurrbart oder nur Kinn und Wangen übernehmen')
    ap.add_argument('--no-check', action='store_true', help='Fertiges Face nicht automatisch nachprüfen')
    ap.add_argument('--beard-search', action='store_true',
                    help='Mit --hair auto --best-of N: nur Spender mit eigenem Bart (Frisur und Bart zusammen) bewerten')
    ap.add_argument('--refine', action='store_true',
                    help='Fertiges Face: bessere Einstellungen für Bart, Haarfarbe und Licht ausprobieren und vorschlagen')
    ap.add_argument('--best-of', type=int, default=1, metavar='N',
                    help='Mit --hair auto: die N besten Frisuren bauen und die mit der höchsten DINOv2-Ähnlichkeit zum Foto behalten')
    a = ap.parse_args()
    global LIGHT_FIX
    LIGHT_FIX = not a.no_light_fix
    os.makedirs(a.out, exist_ok=True)
    if photo_points.use(a.photo):
        print('eyes/mouth corrected by hand:', photo_points.sidecar(a.photo))
    hair = a.hair if a.hair in (None, 'auto', 'buzz', 'tail', 'bald', 'undercut') else find_base(a.hair)
    base = auto_base(a.photo, a.id, match=a.base_match) if a.base == 'auto' else find_base(a.base)
    best_of = a.best_of if hair == 'auto' else 1

    def options(out_root, hair_dir, render_result, beard=None):
        return dict(photo=a.photo, base_dir=base, pid=a.id, out_root=out_root, reshape=not a.no_reshape, hair_dir=hair_dir,
              recolour=not a.keep_hair_colour, colour=a.hair_colour or None, donor_beard=beard or a.donor_beard,
              sides=a.side, name=a.name, extras=not a.no_miniface, hair_previews=a.hair_previews,
              scalp_mode=a.scalp_mode, use_flame=a.flame, geometry_light=a.geometry_light,
              render_result=render_result, render_hair=a.render_hair or best_of > 1, beard_colour=a.beard_colour,
              beard_from=find_base(a.beard_from) if a.beard_from else None, beard_part=a.beard_part,
              skin_even=not a.no_skin_even, skin_smooth=a.skin_smooth, eye_rings=a.eye_rings, skin_fit=not a.no_skin_fit, brow_soften=a.brow_soften, own_hair=a.own_hair)

    if a.refine:
        refine_face(a, options, hair)
        return
    build(**options(a.out, hair, a.render_result or best_of > 1))
    if best_of > 1 and a.id not in OWN_HAIR:     # the own hairstyle is not up for comparison
        keep_best(a, options)
    if not a.no_check:
        from tools.fix_faces import post_check
        res = post_check(a.out, a.id, render=a.render_result)
        if res.get('checked'):
            print(f"{a.id}: Nachprüfung: Fleckigkeit {res['patchiness']}, {res['speckles']} türkise Pixel"
                  + (' - automatisch nachgebessert' if res.get('repaired') else ' - in Ordnung'), flush=True)


if __name__ == '__main__':
    main()



