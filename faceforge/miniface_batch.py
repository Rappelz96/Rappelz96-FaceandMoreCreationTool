"""Miniface batch: many minifaces from a CSV list (id;photo[;zoom;dx;dy]).

Each photo goes through the same steps as the Miniface Studio (landmarks, cut-out, framing, 256x256 DXT5 save with a
backup of an existing file).  A broken line or photo never stops the others; the report says what happened per line."""
import csv
from pathlib import Path

from . import miniface_studio as ms

OK, SKIPPED, ERROR = 'ok', 'skipped', 'error'
TEMPLATE = 'id;photo;zoom;dx;dy\n100001;photos/example.jpg;1.0;0;0\n'


def _number(text, default):
    text = (text or '').strip().replace(',', '.')
    return float(text) if text else default


def parse_csv(path):
    """(jobs, problems). jobs: dicts id, photo (Path), zoom, dx, dy, line. problems: (line, reason_key)."""
    path = Path(path)
    raw = path.read_text(encoding='utf-8-sig')
    delimiter = ';' if raw.count(';') >= raw.count(',') else ','
    jobs, problems, seen = [], [], set()
    for number, row in enumerate(csv.reader(raw.splitlines(), delimiter=delimiter), 1):
        cells = [c.strip() for c in row]
        if not any(cells) or cells[0].startswith('#') or (number == 1 and not cells[0].isdigit()):
            continue
        if len(cells) < 2 or not cells[0].isdigit():
            problems.append((number, 'bad_line'))
            continue
        if cells[0] in seen:
            problems.append((number, 'duplicate'))
            continue
        photo = Path(cells[1])
        if not photo.is_absolute():
            photo = path.parent / photo
        if not photo.is_file():
            problems.append((number, 'no_photo'))
            continue
        try:
            zoom, dx, dy = ms.clamp(*(_number(cells[i] if len(cells) > i else '', d) for i, d in ((2, 1.0), (3, 0.0), (4, 0.0))))
        except ValueError:
            problems.append((number, 'bad_number'))
            continue
        seen.add(cells[0])
        jobs.append({'id': cells[0], 'photo': photo, 'zoom': zoom, 'dx': dx, 'dy': dy, 'line': number})
    return jobs, problems


def _detect(photo):
    from . import landmarks
    from .exports import cutout
    found = landmarks.detect_any(photo)
    return (found, cutout(photo)) if found is not None else (None, None)


def run(jobs, out_root, replace=False, detect=None, progress=None, cancelled=lambda: False):
    """Create the minifaces in <out_root>/minifaces. replace=False leaves existing ones alone (skipped).
    Returns one dict per job: id, status, detail."""
    import numpy as np
    from PIL import Image
    detect = detect or _detect
    results = []
    for index, job in enumerate(jobs, 1):
        result = {'id': job['id'], 'status': OK, 'detail': ''}
        target = ms.miniface_path(out_root, job['id'])
        if cancelled():
            result.update(status=SKIPPED, detail='cancelled')
        elif target.exists() and not replace:
            result.update(status=SKIPPED, detail='exists')
        else:
            try:
                photo = np.asarray(Image.open(job['photo']).convert('RGB'))
                landmarks, alpha = detect(photo)
                if landmarks is None:
                    raise ValueError('no_face')
                image = ms.frame(photo, landmarks, alpha, job['zoom'], job['dx'], job['dy'])
                ms.save(image, target)
            except Exception as error:
                result.update(status=ERROR, detail=str(error))
        results.append(result)
        if progress:
            progress(index, len(jobs), result)
    return results


def summary(results):
    count = {OK: 0, SKIPPED: 0, ERROR: 0}
    for result in results:
        count[result['status']] += 1
    return count
