"""Read-only technical and visual quality reporting for native PES faces."""
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from . import photocheck
from .setupcheck import inspect_face_folder
from pesfmt.ftex import Ftex


def finding(status, file, check, detail, action=''):
    return dict(status=status, file=str(file), check=check, detail=detail, action=action)


def proportions(points):
    """Image-space ratios, useful when a frontal reference can be detected."""
    points = np.asarray(points, dtype=float)
    width = np.linalg.norm(points[454, :2] - points[234, :2])
    height = np.linalg.norm(points[152, :2] - points[10, :2])
    if min(width, height) <= 0 or not np.isfinite(points[[454, 234, 152, 10, 33, 133, 362, 263, 1, 168, 2, 61, 291, 13]]).all():
        raise ValueError('Invalid landmarks')
    left = (points[33, :2] + points[133, :2]) / 2
    right = (points[362, :2] + points[263, :2]) / 2
    center = (points[234, :2] + points[454, :2]) / 2
    return {'eye_spacing': float(np.linalg.norm(left - right) / width),
            'eye_level': float(abs(left[1] - right[1]) / height),
            'nose_offset': float(abs(points[1, 0] - center[0]) / width),
            'nose_length': float(np.linalg.norm(points[168, :2] - points[2, :2]) / height),
            'mouth_width': float(np.linalg.norm(points[61, :2] - points[291, :2]) / width),
            'mouth_offset': float(abs(points[13, 0] - center[0]) / width),
            'width_height': float(width / height)}


def analyze_photo(path):
    from .landmarks import detect
    rgb = photocheck.load_rgb(path)
    grade, issues, _ = photocheck.check(rgb)
    result = [finding('WARNING' if grade != photocheck.BAD else 'ERROR', path, 'photo',
                      photocheck.describe([(key, values)], 'en'), 'Review the original frontal photo.')
              for key, values in issues]
    if not issues:
        result.append(finding('OK', path, 'photo', 'Photo checks passed.'))
    points = detect(rgb)
    if points is None:
        result.append(finding('INFO', path, 'proportions', 'Landmarks unavailable.'))
    else:
        for name, value in proportions(points).items():
            result.append(finding('INFO', path, name, f'{value:.3f}', 'Compare with the frontal reference; ratios are descriptive.'))
    return result


def analyze_face(folder, roots=(), record=None):
    folder = Path(folder)
    result = []
    native = inspect_face_folder(folder, roots)
    for issue in native['issues']:
        result.append(finding('ERROR', folder, 'native', issue, 'Check the referenced original pack and texture paths.'))
    if not native['issues']:
        result.append(finding('OK', folder, 'native', 'FPK, models and referenced FTEX passed.'))
    files = [p for directory in (folder / '#Win', folder / 'sourceimages/#windx11')
             if directory.is_dir() for p in directory.iterdir() if p.is_file()]
    for path in files:
        if path.suffix.casefold() not in ('.ftex', '.dds'):
            continue
        try:
            if path.suffix.casefold() == '.ftex':
                image = Ftex.read(path).image()
            else:
                with Image.open(path) as source:
                    image = source.copy()
            width, height = image.size
            status = 'OK' if min(width, height) >= 64 else 'WARNING'
            result.append(finding(status, path, 'texture', f'{width} × {height}', 'Review resolution.' if status == 'WARNING' else ''))
        except Exception as error:
            result.append(finding('ERROR', path, 'texture', str(error), 'Recover the texture from its original pack.'))
    mini = folder.parent / 'minifaces' / f'player_{folder.name}.dds'
    if mini.is_file():
        try:
            with Image.open(mini) as image:
                image.load()
                result.append(finding('OK', mini, 'miniface', f'{image.width} × {image.height}'))
        except Exception as error:
            result.append(finding('ERROR', mini, 'miniface', str(error), 'Regenerate the DDS miniface from its source portrait.'))
    elif not any('mini' in p.stem.casefold() and p.suffix.casefold() == '.dds' for p in files + list(folder.glob('*.dds'))):
        result.append(finding('INFO', folder, 'miniface', 'No local DDS miniface found.', 'Check the separately configured miniface collection or export a miniface.'))
    if record:
        if record.get('colour'):
            result.append(finding('INFO', folder, 'hair_colour', str(record['colour'])))
        if record.get('beard_colour'):
            result.append(finding('INFO', folder, 'beard_colour', str(record['beard_colour'])))
        if record.get('colour') and record.get('beard_colour'):
            from .hairmatch import lab
            distance = float(np.linalg.norm(lab(record['colour']) - lab(record['beard_colour'])))
            result.append(finding('INFO', folder, 'hair_beard_colour_difference', f'{distance:.2f}',
                                  'Review colour coordination; natural differences are expected.'))
        if record.get('hair_features'):
            for key, value in record['hair_features'].items():
                result.append(finding('INFO', folder, key, f'{value:.3f}'))
        if record.get('duplicate'):
            result.append(finding('WARNING', folder, 'duplicate', 'Repeated player ID or identical content.', 'Compare packs before selecting a donor.'))
        if record.get('models') and not record.get('compatible'):
            result.append(finding('WARNING', folder, 'donor', 'Hair compatibility could not be established.', 'Use a compatible PES donor.'))
    return result, len(files)


def face_check(folder, measures, roots=(), inspect=inspect_face_folder):
    """Quality check of one built face for the editor: [(text key, detail)]
    (detail of 'qc_score': the values of its text).  folder: the player's face folder,
    measures: the photo comparison of the last build (None or partly None: said so, never counted as passed)."""
    from .face_score import issues, score
    broken = inspect(str(folder), tuple(roots))['issues']
    rows = [('quality_files_bad', '; '.join(broken[:5]))] if broken else [('quality_files_ok', '')]
    found = issues(measures)
    rows += [(key, '') for key in found]
    if any(key.startswith('issue_hair') for key in found):
        rows.append(('quality_advice_hair', ''))
    if 'issue_skin' in found or 'issue_light' in found:
        rows.append(('quality_advice_skin', ''))
    if any((measures or {}).get(key) is None for key in ('skin', 'hair', 'hair_overlap', 'shading')):
        rows.append(('quality_unmeasured', ''))
    elif not found:
        rows.append(('issue_none', ''))
    total = score(measures)
    if total is not None:
        rows.insert(0, ('qc_score', {'n': total}))
    rows.append(('quality_scope', ''))
    return rows


def analyze_render(folder):
    """Measure projected proportions and visual quality on a native textured head."""
    from .head import Head
    from .landmarks import detect
    try:
        image = Head(str(folder)).render(384, hair_layers=4)['image']
        points = detect(image)
        if points is None:
            return [finding('INFO', folder, 'proportions', 'No reliable landmarks on the render.')]
        numbers = proportions(points)
        limits = {'eye_level': .12, 'nose_offset': .15, 'mouth_offset': .15}
        return [finding('WARNING' if key in limits and value > limits[key] else 'INFO',
                        folder, key, f'{value:.3f}', 'Compare with the frontal reference; verify before editing.')
                for key, value in numbers.items()]
    except Exception as error:
        return [finding('INFO', folder, 'proportions', str(error), 'Check models and the landmark runtime.')]


def report(records, roots=(), progress=lambda *_: None, cancelled=lambda: False, visual=True):
    findings, faces, assets = [], 0, 0
    for record in records:
        if cancelled():
            break
        entries, count = analyze_face(record['path'], roots, record)
        findings.extend(entries)
        if visual and not cancelled() and not any(entry['check'] == 'native' and entry['status'] == 'ERROR' for entry in entries):
            findings.extend(analyze_render(record['path']))
        faces += 1
        assets += count
        progress(faces, len(records))
    counts = Counter(item['status'] for item in findings)
    return dict(faces=faces, assets=assets, problems=counts['ERROR'] + counts['WARNING'],
                passed=counts['OK'], counts={key: counts[key] for key in ('OK', 'WARNING', 'ERROR', 'INFO')},
                findings=findings, complete=faces == len(records))
