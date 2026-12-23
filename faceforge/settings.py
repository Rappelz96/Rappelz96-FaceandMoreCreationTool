"""Program settings: defaults and loading of settings.json (a damaged file is kept as settings.invalid-*.json).

Moved here from FaceForge.pyw in 0.60 without any change of behaviour."""
import json
import os

from .language import lang_text
from .options import base_key
from .texts import LANGS, T

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_NAME = 'Rappelz96 FaceandMoreCreationTool'
SETTINGS = os.path.join(HERE, 'settings.json')

DEFAULTS = {
    'lang': 'de',
    'player_bin': os.path.join(HERE, 'Data', 'Player.bin'),
    'faces': [],
    'out': os.path.join(HERE, 'Output'),
    'base': 'auto',
    'hair': 'auto',
    'hair_previews': 6,
    'hair_colour': '',
    'beard_colour': '',
    'scalp_mode': 'auto',
    'donor_beard': 'auto',
    'recolour': True,
    'own_hair': True,
    'reshape': True,
    'use_flame': True,
    'geometry_light': True,
    'skin_even': True,
    'skin_smooth': False,
    'eye_rings': False,
    'best_of': False,
    'skin_fit': True,
    'brow_soften': True,
    'render_result': True,
    'render_hair': True,
    'update_repository': 'Rappelz96/Rappelz96-FaceandMoreCreationTool',
    'check_updates_on_start': True,
    'update_prereleases': False,
    'miniface': True,
    'memory_limit_gb': 'dynamic',
    'theme': 'cyber',
    'ui_version': 2,
    'window_size': 'auto',
    'editor_size': 'auto',
    'export_dir': '',
    'layout': 'C',
    'team_folders': False,
    'sider_dir': '',
    'sound': True,
    'sound_file': '',
    'donate_prompt': True,
    'donate_launches': 0,
    'donate_next': 5,
}


def load_settings():
    cfg = dict(DEFAULTS)
    if os.path.exists(SETTINGS):
        try:
            with open(SETTINGS, encoding='utf-8') as stream:
                stored = json.load(stream)
            if not isinstance(stored, dict):
                raise ValueError('settings.json')
            cfg.update(stored)
            if 'ui_version' not in stored:       # once: show the new design; old themes stay selectable
                cfg['theme'] = 'cyber'
        except (OSError, ValueError) as error:
            import logging
            logging.getLogger(__name__).error('Cannot load settings: %s', error)
            # Preserve the invalid source for recovery before any later settings save.
            try:
                from pathlib import Path
                import hashlib
                source = Path(SETTINGS)
                content = source.read_bytes()
                recovery = source.with_name('settings.invalid-' + hashlib.sha256(content).hexdigest()[:12] + '.json')
                try:
                    with recovery.open('xb') as stream:
                        stream.write(content)
                except FileExistsError:
                    pass
            except OSError:
                logging.getLogger(__name__).exception('Cannot preserve invalid settings')

    for folder in ('Data', 'Faces', 'Output', 'Downloads'):
        os.makedirs(os.path.join(HERE, folder), exist_ok=True)
    if not cfg['faces']:
        from faceforge.setupcheck import find_face_roots
        cfg['faces'] = find_face_roots(os.path.join(HERE, 'Faces'))
    cfg['base'] = base_key(str(cfg.get('base', 'auto')))
    hair = str(cfg.get('hair', 'auto'))
    for language, _ in LANGS:
        for key, value in (('hair_auto', 'auto'), ('hair_base', ''), ('hair_buzz', 'buzz'),
                           ('hair_bald', 'bald'), ('hair_tail', 'tail'), ('hair_undercut', 'undercut')):
            if hair == lang_text(language, key, T):
                cfg['hair'] = value
    return cfg
