"""Apply one saved editor profile to several faces, one after the other.

Each face goes through tools.touchup.touch_up, the same function the editor uses.  It always starts from
the face's own `_original` textures and model, so values are absolute (never added up) and applying
all zeros brings a face back.  Per face the result is ok / skipped / error; a failing face does not stop
the others.  After a face is written it is checked with setupcheck.inspect_face_folder."""
import json
import os

OK, SKIPPED, ERROR = 'ok', 'skipped', 'error'


def previous_values(out, pid):
    """The adjustment stored in <id>_info.json (empty dict = original), None when the face has no info file."""
    path = os.path.join(out, f'{pid}_info.json')
    try:
        with open(path, encoding='utf-8') as stream:
            info = json.load(stream)
    except (OSError, ValueError):
        return None
    adjust = info.get('adjust') if isinstance(info, dict) else None
    return dict(adjust) if isinstance(adjust, dict) else {}


def apply_profile(rows, values, apply=None, inspect=None, progress=None, cancelled=lambda: False):
    """rows: dicts with id, out. values: profile values (editor.CONTROLS keys).
    Returns one dict per row: id, status, detail, issues, previous (values before, for undo)."""
    if apply is None:
        from tools.touchup import touch_up as apply
    if inspect is None:
        from .setupcheck import inspect_face_folder as inspect
    results = []
    for index, row in enumerate(rows, 1):
        pid, out = str(row['id']), row['out']
        result = dict(id=pid, status=OK, detail='', issues=[], previous=None)
        if cancelled():
            result.update(status=SKIPPED, detail='cancelled')
        else:
            previous = previous_values(out, pid)
            if previous is None or not os.path.isdir(os.path.join(out, pid)):
                result.update(status=SKIPPED, detail='no_info')
            else:
                result['previous'] = previous
                try:
                    apply(out, pid, **values)
                    result['issues'] = list(inspect(os.path.join(out, pid), (out,))['issues'])
                except Exception as error:
                    result.update(status=ERROR, detail=str(error))
        results.append(result)
        if progress:
            progress(index, len(rows), result)
    return results


def undo(results, rows, apply=None):
    """Put the faces that were changed back to their previous adjustment."""
    if apply is None:
        from tools.touchup import touch_up as apply
    out_of = {str(r['id']): r['out'] for r in rows}
    undone = []
    for result in results:
        if result['status'] == OK and result['previous'] is not None:
            apply(out_of[result['id']], result['id'], **result['previous'])
            undone.append(result['id'])
    return undone


def summary(results):
    counts = {OK: 0, SKIPPED: 0, ERROR: 0}
    for result in results:
        counts[result['status']] += 1
    counts['warnings'] = sum(1 for r in results if r['status'] == OK and r['issues'])
    return counts
