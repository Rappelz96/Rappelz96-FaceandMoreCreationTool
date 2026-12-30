"""faceforge - building PES 2021 faces from photos (uses pesfmt for the files)."""
import json as _json
from pathlib import Path as _Path

from . import texts as _texts

if all(code != 'zh' for code, _name in _texts.LANGS):
    _texts.LANGS.append(('zh', '简体中文'))
    _texts.LANG_DE['zh'] = 'Chinesisch (vereinfacht)'

# Chinese update/job texts live in their own files instead of inside the 27-language tables.
from . import updates as _updates
from . import job_errors as _job_errors

_ZH_UPDATES = _Path(__file__).with_name('update_messages_zh.json')
if _ZH_UPDATES.exists():
    _updates._TEXT['zh'] = _json.loads(_ZH_UPDATES.read_text(encoding='utf-8'))
for _messages in _updates._TEXT.values():
    for _key, _fallback in (('cmp_changed', 'CHANGED'), ('cmp_added', 'ADDED'),
                            ('cmp_unchanged', 'UNCHANGED'), ('cmp_protected', 'PROTECTED')):
        _messages.setdefault(_key, _fallback)

_ZH_JOBS = _Path(__file__).with_name('job_messages_zh.json')
if _ZH_JOBS.exists():
    _job_errors._MESSAGES['zh'] = _json.loads(_ZH_JOBS.read_text(encoding='utf-8'))
