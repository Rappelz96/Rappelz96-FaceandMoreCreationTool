"""faceforge - building PES 2021 faces from photos (uses pesfmt for the files)."""

from . import texts as _texts

if all(code != 'zh' for code, _name in _texts.LANGS):
    _texts.LANGS.append(('zh', '简体中文'))
    _texts.LANG_DE['zh'] = 'Chinesisch (vereinfacht)'
