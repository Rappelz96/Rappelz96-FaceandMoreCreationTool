"""Build a face from every test photo and report how close each one gets.

    .venv\\Scripts\\python -B tools\\benchmark_photos.py --out <ordner> --photos <ordner oder bild> [...]
        [--faces <face/real-ordner> ...] [--faces-file liste.txt] [--models <modellordner>]
        [--best-of 8] [--only name ...] [--previous <alte results.json>] [--force] [-- <photo2face-Optionen>]

Every photo goes through tools/photo2face.py in its own process (--base auto --hair auto), so a broken photo
is logged and the others continue.  A finished photo is reused on the next run (same photo and options) unless
--force is given or the code changed.  Writes <out>/results.json and <out>/bericht.html.  The numbers stay
separate on purpose: there is no combined score.  Nothing is written to a game folder.
"""
import argparse
import hashlib
import html
import json
import os
import runpy
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHOTO_TYPES = ('.png', '.jpg', '.jpeg', '.webp', '.bmp')
PLAYER_ID = '203302'          # one folder/texture id for all photos (that head is never used as base or donor)
# key, label, higher is better, limit for "medium", limit for "far" (same limits as measures.summary)
METRICS = (('likeness', 'Gesamteindruck (DINOv2)', True, None, None),
           ('skin', 'Haut dE', False, 6, 12),
           ('hair', 'Haar dE', False, 8, 16),
           ('iris', 'Iris dE (nur Vorschau)', False, 10, 20),
           ('shape', 'Kopfform-Abweichung %', False, 2.0, 3.0),
           ('shading', 'Licht und Schatten (1 = wie Foto)', True, None, None),
           ('hair_overlap', 'Haarfläche wie im Foto (1 = gleich)', True, None, None))


def find_photos(sources):
    """[(name, path)] of all pictures; names are unique."""
    found, names = [], set()
    for source in map(Path, sources):
        files = sorted(source.iterdir()) if source.is_dir() else [source]
        for p in files:
            if p.suffix.lower() not in PHOTO_TYPES or p.name.startswith('_'):
                continue
            name, k = p.stem, 2
            while name.lower() in names:
                name, k = f'{p.stem}_{k}', k + 1
            names.add(name.lower())
            found.append((name, p.resolve()))
    return found


def code_state():
    """Fingerprint of the pipeline sources, so results of older code are not reused."""
    digest = hashlib.sha256()
    for folder in ('faceforge', 'pesfmt', 'tools'):
        for p in sorted((ROOT / folder).rglob('*.py')):
            if p.name != Path(__file__).name:
                digest.update(p.name.encode())
                digest.update(p.read_bytes().replace(b'\r\n', b'\n'))
    return digest.hexdigest()[:12]


def build_args(photo, out, best_of, extra):
    return ['--photo', str(photo), '--base', 'auto', '--hair', 'auto', '--best-of', str(best_of),
            '--id', PLAYER_ID, '--out', str(out), '--render-result', '--no-miniface', *extra]


def record(name, photo, out, key, seconds, args):
    """Result entry from the files photo2face wrote."""
    info = json.loads((out / f'{PLAYER_ID}_info.json').read_text(encoding='utf-8'))
    values = {'likeness': info.get('likeness'), **(info.get('measures') or {}), 'shape': None}
    fit = info.get('shape_fit') or {}
    height = info.get('photo_face_height')
    if fit.get('rigid_error_after_px') is not None and height:
        values['shape'] = round(100.0 * fit['rigid_error_after_px'] / height, 2)
    return {'name': name, 'photo': str(photo), 'key': key, 'ok': True, 'seconds': round(seconds),
            'values': values, 'base': os.path.basename(info.get('base') or ''),
            'hair': os.path.basename(info.get('hair') or ''), 'hair_note': info.get('hair_note'),
            'options': args[args.index('--base'):args.index('--id')] + args[args.index('--render-result'):]}


def weaknesses(entry):
    """Plain sentences for what is far off in one result."""
    if not entry.get('ok'):
        return ['Nicht gebaut: ' + entry.get('error', '')]
    v = entry['values']
    texts = {'skin': 'Hautfarbe weit vom Foto', 'hair': 'Haarfarbe weit vom Foto',
             'iris': 'Augenfarbe weit (wird vom Spiel gezeichnet, nur Hinweis)',
             'shape': 'Kopfform weicht deutlich vom Foto ab'}
    out = [f'{texts[k]} ({v[k]:g})' for k, _, _, _, far in METRICS if far is not None and v.get(k) is not None
           and v[k] > far]
    if v.get('likeness') is None:
        out.append('Kein Gesamteindruck messbar')
    if entry.get('hair_note') == 'unsure':
        out.append('Frisurenwahl unsicher (Umriss passt schlecht)')
    return out


def ranking(entries, key, higher):
    """[(value, name)] best first."""
    got = [(e['values'][key], e['name']) for e in entries if e.get('ok') and e['values'].get(key) is not None]
    return sorted(got, reverse=higher)


def change(entry, old, key, higher):
    """'+0.02 besser' against the previous run ('' without one)."""
    a = (old or {}).get('values', {}).get(key)
    b = entry.get('values', {}).get(key)
    if a is None or b is None or abs(b - a) < (0.005 if higher else 0.05):
        return ''
    return f'{b - a:+.2f} ' + ('besser' if (b > a) == higher else 'schlechter')


def html_report(entries, previous=None, meta=''):
    old = {e['name']: e for e in (previous or [])}
    e_ = html.escape
    out = ['<!doctype html><html lang="de"><meta charset="utf-8"><title>Rappelz96 FaceandMore CreationTool – '
           'Benchmark</title><style>body{font:14px Segoe UI,sans-serif;background:#1d1f23;color:#eee;margin:24px}'
           'img{height:320px;margin-right:8px;vertical-align:top}table{border-collapse:collapse;margin:6px 0 14px}'
           'td,th{border:1px solid #555;padding:3px 10px;text-align:left}.far{color:#ff8a80}.mid{color:#ffd180}'
           'section{border-top:2px solid #555;padding-top:10px;margin-top:18px}</style>',
           f'<h1>Benchmark: Foto gegen gebautes Gesicht</h1><p>{e_(meta)}</p>',
           '<h2>Ranglisten (je Messwert, beste zuerst)</h2>']
    for key, label, higher, _, _ in METRICS:
        r = ranking(entries, key, higher)
        if r:
            out.append(f'<p><b>{e_(label)}</b><br>Beste: ' + ', '.join(f'{e_(n)} ({v:g})' for v, n in r[:3])
                       + '<br>Schlechteste: ' + ', '.join(f'{e_(n)} ({v:g})' for v, n in r[::-1][:3]) + '</p>')
    out.append('<h2>Erkannte Schwachstellen</h2><ul>')
    out += [f'<li>{e_(x["name"])}: {e_("; ".join(weaknesses(x)))}</li>' for x in entries if weaknesses(x)]
    out.append('</ul>')
    for x in entries:
        out.append(f'<section><h2>{e_(x["name"])}</h2>')
        if not x.get('ok'):
            out.append(f'<p class="far">{e_(x.get("error", ""))}</p></section>')
            continue
        n = x['name']
        out.append(f'<p><img src="{e_(n)}/foto.png" alt="Originalfoto"><img src="{e_(n)}/{PLAYER_ID}_vorschau.png" '
                   f'alt="Basis, Gesicht, gedreht, Foto"></p><p>Vergleich Gesichtsausschnitt (Foto | Gebaut)<br>'
                   f'<img src="{e_(n)}/vergleich.png" alt="Vergleich"></p>'
                   f'<table><tr><th>Messwert</th><th>Wert</th><th>zum letzten Lauf</th></tr>')
        for key, label, higher, mid, far in METRICS:
            v = x['values'].get(key)
            cls = '' if v is None or far is None else 'far' if v > far else 'mid' if v > mid else ''
            out.append(f'<tr><td>{e_(label)}</td><td class="{cls}">{"–" if v is None else format(v, "g")}</td>'
                       f'<td>{change(x, old.get(n), key, higher)}</td></tr>')
        out.append(f'</table><p>Basiskopf {e_(x["base"])} · Haarspender {e_(x["hair"])} · {x["seconds"]} s · '
                   f'Optionen: {e_(" ".join(x["options"]))}</p></section>')
    return ''.join(out) + '</html>'


def use_models(folder):
    """Point the pipeline at model files that are not inside this checkout."""
    from faceforge import depth, hairmatch, landmarks
    for module, attribute, name in ((landmarks, 'MODEL', 'face_landmarker.task'),
                                    (hairmatch, 'SEG_MODEL', 'selfie_multiclass_256x256.tflite'),
                                    (depth, 'MODEL', 'depth_anything_v2_small.onnx')):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            setattr(module, attribute, path)


def comparison_images(photo, out):
    """foto.png (as the pipeline reads it) and vergleich.png (face area of photo and render, in colour)."""
    import numpy as np
    from PIL import Image
    from faceforge import landmarks
    from tools.photo2face import load_photo

    def crop(im):
        marks = landmarks.detect(np.ascontiguousarray(np.asarray(im)))
        if marks is None:
            return im.resize((320, 320))
        L = marks[:, :2]
        lo, hi = L.min(0), L.max(0)
        side = float(max(hi - lo)) * 1.45
        cx, cy = (lo + hi) / 2
        box = (cx - side / 2, cy - side * 0.55, cx + side / 2, cy + side * 0.45)
        return im.crop(tuple(int(round(v)) for v in box)).resize((320, 320), Image.LANCZOS), marks

    source = load_photo(str(photo))
    shown = source.copy()
    shown.thumbnail((640, 640))
    shown.save(out / 'foto.png')
    front = Image.open(out / f'{PLAYER_ID}_vorschau.png').convert('RGB').crop((512, 0, 1024, 512))
    sheet = Image.new('RGB', (640, 320), (128, 128, 128))
    height = None
    for i, im in enumerate((source, front)):
        got = crop(im)
        if isinstance(got, tuple):
            got, marks = got
            if i == 0:
                height = float(np.linalg.norm(marks[10, :2] - marks[152, :2]))
        sheet.paste(got, (320 * i, 0))
    sheet.save(out / 'vergleich.png')
    return height


def worker(models, photo, out, args):
    """One photo, in this process."""
    sys.path.insert(0, str(ROOT))
    if models:
        use_models(models)
    sys.argv = ['photo2face.py', *args]
    runpy.run_path(str(ROOT / 'tools' / 'photo2face.py'), run_name='__main__')
    out = Path(out)
    info_path = out / f'{PLAYER_ID}_info.json'
    info = json.loads(info_path.read_text(encoding='utf-8'))
    info['photo_face_height'] = comparison_images(photo, out)
    info_path.write_text(json.dumps(info, indent=1), encoding='utf-8')


def run_photo(name, photo, out_root, best_of, extra, models, env, state, force):
    out = out_root / name
    args = build_args(photo, out, best_of, extra)
    key = hashlib.sha256(json.dumps([state, hashlib.sha256(photo.read_bytes()).hexdigest(), args[2:],
                                     env.get('FACEFORGE_FACES', '')]).encode()).hexdigest()
    done = out / 'ergebnis.json'
    if not force and done.exists():
        old = json.loads(done.read_text(encoding='utf-8'))
        if old.get('key') == key and old.get('ok'):
            print(f'{name}: unverändert, übernommen', flush=True)
            return old
    out.mkdir(parents=True, exist_ok=True)
    for stale in (f'{PLAYER_ID}_info.json', 'ergebnis.json'):
        (out / stale).unlink(missing_ok=True)
    start = time.perf_counter()
    command = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', models or '', str(photo), str(out), *args]
    with open(out / 'protokoll.txt', 'w', encoding='utf-8') as log:
        code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=ROOT).returncode
    seconds = time.perf_counter() - start
    try:
        if code:
            raise RuntimeError(f'Abbruch mit Code {code}')
        entry = record(name, photo, out, key, seconds, args)
    except Exception as ex:                                # noqa: BLE001 - log and go on with the next photo
        lines = (out / 'protokoll.txt').read_text(encoding='utf-8', errors='replace').strip().splitlines()
        entry = {'name': name, 'photo': str(photo), 'key': key, 'ok': False, 'seconds': round(seconds),
                 'error': f'{ex}: ' + ' | '.join(lines[-3:])}
    done.write_text(json.dumps(entry, indent=1), encoding='utf-8')
    print(f'{name}: ' + (f'fertig in {entry["seconds"]} s {entry["values"]}' if entry['ok'] else entry['error']),
          flush=True)
    return entry


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ['--worker']:
        worker(argv[1] or None, argv[2], argv[3], argv[4:])
        return 0
    extra = []
    if '--' in argv:
        argv, extra = argv[:argv.index('--')], argv[argv.index('--') + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True)
    ap.add_argument('--photos', nargs='+', required=True)
    ap.add_argument('--faces', nargs='+', default=[])
    ap.add_argument('--faces-file', help='Textdatei mit einem face/real-Ordner je Zeile')
    ap.add_argument('--models')
    ap.add_argument('--best-of', type=int, default=8)
    ap.add_argument('--only', nargs='+')
    ap.add_argument('--previous', help='results.json eines früheren Laufs für den Vergleich')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args(argv)
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONPATH=str(ROOT))
    if a.models:                                          # the photo processes run in the checkout folder
        a.models = str(Path(a.models).resolve())
        if not os.path.isfile(os.path.join(a.models, 'face_landmarker.task')):
            ap.error('face_landmarker.task fehlt in ' + a.models)
    faces = list(a.faces)
    if a.faces_file:
        faces += [s.strip() for s in Path(a.faces_file).read_text(encoding='utf-8').splitlines() if s.strip()]
    if faces:
        missing = [f for f in faces if not os.path.isdir(f)]
        if missing:
            ap.error('Ordner fehlt: ' + ', '.join(missing))
        env['FACEFORGE_FACES'] = os.pathsep.join(faces)
    if not env.get('FACEFORGE_FACES'):
        ap.error('Keine Face-Ordner: --faces, --faces-file oder FACEFORGE_FACES angeben')
    photos = find_photos(a.photos)
    if a.only:
        photos = [p for p in photos if p[0] in a.only]
    if not photos:
        ap.error('Keine Fotos gefunden')
    out_root = Path(a.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    previous = json.loads(Path(a.previous).read_text(encoding='utf-8'))['results'] if a.previous else None
    state = code_state()
    meta = (f'{time.strftime("%d.%m.%Y %H:%M")} · Codestand {state} · beste von {a.best_of} · '
            f'{len(env["FACEFORGE_FACES"].split(os.pathsep))} Face-Ordner'
            + (f' · zusätzliche Optionen: {" ".join(extra)}' if extra else ''))
    entries = []
    for name, photo in photos:
        entries.append(run_photo(name, photo, out_root, a.best_of, extra, a.models, env, state, a.force))
        (out_root / 'results.json').write_text(json.dumps({'meta': meta, 'results': entries}, indent=1),
                                               encoding='utf-8')
        (out_root / 'bericht.html').write_text(html_report(entries, previous, meta), encoding='utf-8')
    print(f'Bericht: {out_root / "bericht.html"}', flush=True)
    return 0 if all(e['ok'] for e in entries) else 1


if __name__ == '__main__':
    sys.exit(main())
