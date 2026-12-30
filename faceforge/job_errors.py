"""Localized worker errors with original diagnostics kept in a separate log."""
import json
from pathlib import Path


_MESSAGES = json.loads((Path(__file__).with_name('job_messages.json')).read_text(encoding='utf-8'))
_ZH_MESSAGES = Path(__file__).with_name('job_messages_zh.json')
if _ZH_MESSAGES.exists():
    _MESSAGES['zh'] = json.loads(_ZH_MESSAGES.read_text(encoding='utf-8'))


def describe_error(language, details, code, logfile):
    text = details.lower()
    kind = 'other'
    if any(term in text for term in ('memoryerror', 'bad_alloc', 'out of memory', 'not enough memory')):
        kind = 'memory'
    elif any(term in text for term in ('permissionerror', 'access is denied', 'zugriff verweigert')):
        kind = 'permission'
    elif any(term in text for term in ('filenotfounderror', 'no such file', 'nicht gefunden', 'missing')):
        kind = 'missing'
    elif any(term in text for term in ('no face', 'kein gesicht', 'too few landmarks')):
        kind = 'face'
    elif any(term in text for term in ('hairerror', 'hair-spender', 'haar-spender', 'uv layout', 'no scalp')):
        kind = 'hair'
    messages = _MESSAGES.get(language, _MESSAGES['en'])
    return messages[kind] + '\n' + messages['details'].format(code=code, path=logfile)
