"""FaceForge update format, validation, backup, installation and rollback."""
import ast
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_DEFLATED

from packaging.version import Version, InvalidVersion

from .editor import write_json

PRODUCT = 'Rappelz96 FaceForge'
MANIFEST = 'faceforge/update-package.json'
STATE = '.faceforge-update'
SUPPORTED_FROM = '0.44b0'
ROOT_FILES = {'faceforge.pyw', 'readme.md', 'changelog.md', 'requirements.txt', 'start_faceforge.bat',
              'update.bat', 'drittanbieter-lizenzen.txt'}
CODE_DIRS = {'faceforge', 'pesfmt', 'tools', 'lang', 'docs'}
ASSETS = {'assets/logo.png', 'assets/jingle.wav', 'assets/icon.ico'}
PROTECTED = {'settings.json', 'data', 'faces', 'output', 'downloads', 'models', 'runtime', '.venv',
             'projects', 'presets', 'cache', 'custom-assets', 'user-assets'}
REQUIRED = {'faceforge.pyw', 'faceforge/__init__.py', 'faceforge/update_installer.py',
            'faceforge/update_ui.py', 'faceforge/updates.py', 'faceforge/editor.py',
            'tools/install_update.py', 'pesfmt/__init__.py', 'tools/photo2face.py',
            'tools/touchup.py', 'tools/retouch.py', 'faceforge/projects.py', 'faceforge/project_ui.py',
            'faceforge/project_faces.py', 'faceforge/editor_preview.py', 'faceforge/phototex.py',
            'faceforge/sliders.py', 'faceforge/head.py', 'faceforge/setupcheck.py',
            'faceforge/update_messages.json', 'update.bat', 'start_faceforge.bat'}
REQUIRED |= {f'lang/{code}.json' for code in (
    'bg cs da el es et fi fr hr hu it lt lv nl no pl pt ro ru sk sl sr sv tr uk'.split())}
KNOWN_PROGRAM = ROOT_FILES | ASSETS | {
    'faceforge/view_motion.py', 'faceforge/hair_categories.py', 'faceforge/hair_editor.py', 'faceforge/hair_gallery.py',
    'faceforge/hair_suggest.py',
    'faceforge/photo_pane.py',
    'faceforge/shutdown_after.py',
    'faceforge/wrinkles.py',
    'faceforge/hair_mirror.py',
    'faceforge/storage.py',
    'faceforge/pack_zip.py',
    'faceforge/photo_search.py',
    'faceforge/blender_bridge.py',
    'faceforge/build_clock.py',
    'faceforge/hair_same.py',
    'faceforge/hair_why.py',
    'faceforge/hair_eyes.py',
    'faceforge/pause.py', 'faceforge/miniface_check.py', 'faceforge/face_check_ui.py',
    'faceforge/photo_points.py', 'faceforge/photo_tools.py', 'faceforge/photo_tools_ui.py',
    'faceforge/batch_report.py',
    'faceforge/blender_launch.py',
    'faceforge/camera_panel.py',
    'faceforge/commands_more.py',
    'faceforge/eyeballs.py',
    'faceforge/gpu_raster.py',
    'faceforge/gpu_view.py',
    'faceforge/hair_embed.py',
    'faceforge/hair_studio.py',
    'faceforge/hair_studio_ui.py',
    'faceforge/head_match.py',
    'faceforge/likeness.py',
    'faceforge/local_cache.py',
    'faceforge/measures.py',
    'faceforge/photo_light.py',
    'faceforge/player_match.py',
    'faceforge/scan_apply.py',
    'faceforge/scan_io.py',
    'faceforge/scan_register.py',
    'faceforge/shape_model.py',
    'faceforge/skin_fit.py',
    'faceforge/skin_from_photo.py',
    'faceforge/skin_from_photo_ui.py',
    'faceforge/team_batch.py',
    'faceforge/team_batch_ui.py',
    'faceforge/uv_map.py',
    'faceforge/task_list.py',
    'faceforge/view_polish.py',
    'faceforge/view_schedule.py',
    'faceforge/viewport_photo.py',
    'faceforge/whats_new.py',
    'faceforge/window_memory.py',
    'tools/beard_donors.py',
    'tools/benchmark_photos.py',
    'tools/benchmark_view.py',
    'docs/asset-browser.md',
    'docs/beta3-entwicklungsplan.md',
    'docs/face-editor-v046.md',
    'docs/faceforge-050.md',
    'docs/face-projekte-v047.md',
    'docs/github-updates.md',
    'docs/phase-4-5-audit.md',
    'docs/phase-1-audit-und-phase-2-fotoverbesserung.md',
    'docs/flame-model-audit-und-lizenzkompatibilitaet.md',
    'docs/player-creation-studio.md',
    'docs/teamarchive.md',
    'docs/update-und-blender-hinweise.md',
    'docs/update-v045.md',
    'faceforge/__init__.py',
    'faceforge/asset_browser.py',
    'faceforge/asset_catalog.py',
    'faceforge/blender_export.py',
    'faceforge/delivery.py',
    'faceforge/depth.py',
    'faceforge/editor.py',
    'faceforge/eye_editor.py',
    'faceforge/editor_preview.py',
    'faceforge/eta.py',
    'faceforge/geometry.py',
    'faceforge/eye_model.py',
    'faceforge/eye_views.py',
    'faceforge/eye_views_ui.py',
    'faceforge/viewport_overlay.py',
    'faceforge/photo_overlay.py',
    'faceforge/export_check.py',
    'faceforge/texture_studio.py',
    'faceforge/texture_studio_ui.py',
    'faceforge/miniface_studio.py',
    'faceforge/miniface_studio_ui.py',
    'faceforge/batch_preset.py',
    'faceforge/batch_preset_ui.py',
    'faceforge/tutorial.py',
    'faceforge/next_step.py',
    'faceforge/game_center.py',
    'faceforge/texture_layers.py',
    'faceforge/miniface_batch.py',
    'faceforge/miniface_batch_ui.py',
    'faceforge/texture_layers_ui.py',
    'faceforge/skin_color.py',
    'faceforge/skin_color_ui.py',
    'faceforge/hair_band.py',
    'faceforge/face_score.py', 'faceforge/refine.py', 'faceforge/squad.py', 'faceforge/squad_ui.py', 'faceforge/squad_list.py',
    'faceforge/squad_list_ui.py', 'faceforge/facepack.py', 'faceforge/multi_photo.py', 'faceforge/facepack_ui.py',
    'faceforge/hair_beard.py',
    'faceforge/hair_beard_ui.py',
    'faceforge/hair_swap.py',
    'faceforge/hair_swap_ui.py',
    'faceforge/hair_presets.py',
    'faceforge/parallel.py',
    'faceforge/hair_templates.json',
    'faceforge/hair_templates.py',
    'faceforge/skin_match.py',
    'faceforge/skin_match_ui.py',
    'faceforge/photo_compare.py',
    'faceforge/photo_compare_ui.py',
    'faceforge/donate_prompt.py',
    'faceforge/donate_prompt_ui.py',
    'faceforge/game_center_ui.py',
    'faceforge/tutorial_ui.py',
    'docs/tutorial/TUTORIAL_bg.md',
    'docs/guide/TUTORIAL_bg.md',
    'docs/tutorial/TUTORIAL_cs.md',
    'docs/guide/TUTORIAL_cs.md',
    'docs/tutorial/TUTORIAL_da.md',
    'docs/guide/TUTORIAL_da.md',
    'docs/tutorial/TUTORIAL_de.md',
    'docs/guide/TUTORIAL_de.md',
    'docs/tutorial/TUTORIAL_el.md',
    'docs/guide/TUTORIAL_el.md',
    'docs/tutorial/TUTORIAL_en.md',
    'docs/guide/TUTORIAL_en.md',
    'docs/tutorial/TUTORIAL_es.md',
    'docs/guide/TUTORIAL_es.md',
    'docs/tutorial/TUTORIAL_et.md',
    'docs/guide/TUTORIAL_et.md',
    'docs/tutorial/TUTORIAL_fi.md',
    'docs/guide/TUTORIAL_fi.md',
    'docs/tutorial/TUTORIAL_fr.md',
    'docs/guide/TUTORIAL_fr.md',
    'docs/tutorial/TUTORIAL_hr.md',
    'docs/guide/TUTORIAL_hr.md',
    'docs/tutorial/TUTORIAL_hu.md',
    'docs/guide/TUTORIAL_hu.md',
    'docs/tutorial/TUTORIAL_it.md',
    'docs/guide/TUTORIAL_it.md',
    'docs/tutorial/TUTORIAL_lt.md',
    'docs/guide/TUTORIAL_lt.md',
    'docs/tutorial/TUTORIAL_lv.md',
    'docs/guide/TUTORIAL_lv.md',
    'docs/tutorial/TUTORIAL_nl.md',
    'docs/guide/TUTORIAL_nl.md',
    'docs/tutorial/TUTORIAL_no.md',
    'docs/guide/TUTORIAL_no.md',
    'docs/tutorial/TUTORIAL_pl.md',
    'docs/guide/TUTORIAL_pl.md',
    'docs/tutorial/TUTORIAL_pt.md',
    'docs/guide/TUTORIAL_pt.md',
    'docs/tutorial/TUTORIAL_ro.md',
    'docs/guide/TUTORIAL_ro.md',
    'docs/tutorial/TUTORIAL_ru.md',
    'docs/guide/TUTORIAL_ru.md',
    'docs/tutorial/TUTORIAL_sk.md',
    'docs/guide/TUTORIAL_sk.md',
    'docs/tutorial/TUTORIAL_sl.md',
    'docs/guide/TUTORIAL_sl.md',
    'docs/tutorial/TUTORIAL_sr.md',
    'docs/guide/TUTORIAL_sr.md',
    'docs/tutorial/TUTORIAL_sv.md',
    'docs/guide/TUTORIAL_sv.md',
    'docs/tutorial/TUTORIAL_tr.md',
    'docs/guide/TUTORIAL_tr.md',
    'docs/tutorial/TUTORIAL_uk.md',
    'docs/guide/TUTORIAL_uk.md',
    'faceforge/skintone.py',
    'faceforge/exports.py',
    'faceforge/face_packs.py',
    'faceforge/flame_prior.py',
    'faceforge/hair.py',
    'faceforge/hair_parts.py',
    'faceforge/hair_transform.py',
    'faceforge/hairmatch.py',
    'faceforge/head.py',
    'faceforge/imageprep.py',
    'faceforge/job_errors.py',
    'faceforge/job_messages.json',
    'faceforge/landmarks.py',
    'faceforge/language.py',
    'faceforge/model_viewer.py',
    'faceforge/options.py',
    'faceforge/workspace.py',
    'faceforge/pack_ui.py',
    'faceforge/performance.py',
    'faceforge/performance_ui.py',
    'faceforge/photo_enhance_ui.py',
    'faceforge/sculpt.py',
    'faceforge/commands.py',
    'faceforge/eyeshade.py',
    'faceforge/touch_panel.py',
    'faceforge/touch_panel_tone.py',
    'faceforge/team_folders.py',
    'faceforge/dropfiles.py',
    'faceforge/shell.py',
    'faceforge/pages.py',
    'faceforge/photocheck.py',
    'faceforge/phototex.py',
    'faceforge/players.py',
    'faceforge/project_faces.py',
    'faceforge/project_ui.py',
    'faceforge/projects.py',
    'faceforge/quality.py', 'faceforge/quality_center.py', 'faceforge/quality_center_ui.py', 'faceforge/team_keep.py',
    'faceforge/raster.py',
    'faceforge/repair.py',
    'faceforge/reshape.py',
    'faceforge/scalp.py',
    'faceforge/setupcheck.py',
    'faceforge/settings.py',
    'faceforge/setup_wizard.py',
    'faceforge/sidephoto.py',
    'faceforge/skinlight.py',
    'faceforge/skinstage.py',
    'faceforge/sliders.py',
    'faceforge/teams.py',
    'faceforge/texts.py',
    'faceforge/ui_style.py',
    'faceforge/update_installer.py',
    'faceforge/update_messages.json',
    'faceforge/update_ui.py',
    'faceforge/updates.py',
    'lang/bg.json',
    'lang/cs.json',
    'lang/da.json',
    'lang/de.json',
    'lang/el.json',
    'lang/en.json',
    'lang/es.json',
    'lang/et.json',
    'lang/fi.json',
    'lang/fr.json',
    'lang/hr.json',
    'lang/hu.json',
    'lang/it.json',
    'lang/lt.json',
    'lang/lv.json',
    'lang/nl.json',
    'lang/no.json',
    'lang/pl.json',
    'lang/pt.json',
    'lang/ro.json',
    'lang/ru.json',
    'lang/sk.json',
    'lang/sl.json',
    'lang/sr.json',
    'lang/sv.json',
    'lang/tr.json',
    'lang/uk.json',
    'pesfmt/__init__.py',
    'pesfmt/__main__.py',
    'pesfmt/face.py',
    'pesfmt/face_diff.py',
    'pesfmt/fmdl.py',
    'pesfmt/fpk.py',
    'pesfmt/ftex.py',
    'pesfmt/obj.py',
    'pesfmt/preview.py',
    'pesfmt/vertex.py',
    'tools/benchmark.py',
    'tools/fix_faces.py',
    'tools/hair_gallery.py',
    'tools/import_flame.py',
    'tools/install_update.py',
    'tools/photo2face.py',
    'tools/prerender.py',
    'tools/retouch.py',
    'tools/touchup.py',
}
MAX_BYTES = 2 * 1024**3
MAX_FILES = 10000
MAX_JSON = 8 * 1024**2
DIGEST = re.compile(r'[0-9a-f]{64}\Z')
BACKUP_ID = re.compile(r'[0-9a-f]{32}\Z')
MIGRATIONS = {'project-settings-v1': '0.48'}
CHUNK = 1024**2


class InstallerError(ValueError):
    def __init__(self, code, details=''):
        self.code = code
        super().__init__(str(details) or code)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def safe_path(value):
    if not isinstance(value, str) or not value or len(value) > 1024:
        raise InstallerError('invalid')
    path = PurePosixPath(value)
    if path.as_posix() != value or not path.parts or path.is_absolute() or any(
        item in ('.', '..') or item.endswith((' ', '.')) or PureWindowsPath(item).is_reserved()
        or any(ord(char) < 32 or char in '\\:*?"<>|' for char in item) for item in path.parts
    ):
        raise InstallerError('invalid', value)
    return path


def program_path(value):
    path = safe_path(value)
    name = value.casefold()
    top = path.parts[0].casefold()
    if name == MANIFEST:
        raise InstallerError('invalid', value)
    if name in ROOT_FILES or name in ASSETS or re.fullmatch(r'assets/flags/[a-z]{2}\.png', name):
        return path
    if (top not in CODE_DIRS or len(path.parts) < 2
            or path.name.casefold() == 'settings.json'
            or any(part.casefold() in PROTECTED | {'__pycache__', 'hair', 'beard', 'minifaces', 'face-packs'}
                   or part.startswith('.') for part in path.parts[1:-1])
            or path.suffix.casefold() not in {'.py', '.json', '.md', '.txt'}):
        raise InstallerError('invalid', value)
    return path


def inside(root, relative):
    root = Path(root).resolve()
    target = root.joinpath(*safe_path(relative).parts)
    if not target.resolve().is_relative_to(root) or any(
        path.is_symlink() or getattr(path, 'is_junction', lambda: False)()
        for path in (target, *target.parents) if path != root and root in path.parents
    ):
        raise InstallerError('invalid', relative)
    return target


def version(value):
    try:
        if not isinstance(value, str) or len(value) > 64:
            raise ValueError()
        return Version(re.sub(r'\s+', '', value).removeprefix('v'))
    except (InvalidVersion, ValueError) as error:
        raise InstallerError('invalid', value) from error


def app_version(path):
    if path.stat().st_size > MAX_JSON:
        raise InstallerError('invalid', path)
    tree = ast.parse(path.read_bytes(), str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'VERSION'
                                               for target in node.targets):
            return version(ast.literal_eval(node.value))
    raise InstallerError('invalid', 'FaceForge.pyw VERSION')


def json_data(path):
    with path.open('rb') as stream:
        return parse_json(stream.read(MAX_JSON + 1))


def parse_json(raw):
    if len(raw) > MAX_JSON:
        raise InstallerError('invalid', 'metadata size')
    return json.loads(raw)


def checksum(path, cancelled=None):
    with path.open('rb') as stream:
        if cancelled is None:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
        digest = hashlib.sha256()
        while chunk := stream.read(CHUNK):
            if cancelled():
                raise InstallerError('cancelled')
            digest.update(chunk)
        return digest.hexdigest()


def manifest_data(raw, current):
    if (not isinstance(raw, dict) or raw.get('product') != PRODUCT or type(raw.get('format')) is not int
            or raw['format'] != 1 or not isinstance(raw.get('files'), dict)):
        raise InstallerError('invalid')
    latest, minimum = version(raw.get('version')), version(raw.get('minimum'))
    if latest <= current:
        raise InstallerError('not_newer')
    if minimum > current or minimum < version(SUPPORTED_FROM) or current < version(SUPPORTED_FROM):
        raise InstallerError('incompatible', str(minimum))
    compatible = raw.get('python')
    if (not isinstance(compatible, list) or len(compatible) != 2 or any(type(n) is not int for n in compatible)
            or tuple(compatible) > sys.version_info[:2]):
        raise InstallerError('incompatible', 'Python')
    files = raw['files']
    migrations = raw.get('migrations', [])
    if not isinstance(migrations, list) or len(migrations) > 128:
        raise InstallerError('incompatible', 'migration')
    migration_steps(current, latest, migrations)
    if raw.get('platform') != 'windows':
        raise InstallerError('incompatible', 'platform')
    if not isinstance(raw.get('notes', ''), str) or len(raw.get('notes', '')) > 12000:
        raise InstallerError('invalid', 'release notes')
    canonical = set()
    for name, digest in files.items():
        program_path(name)
        if name.casefold() in canonical or not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            raise InstallerError('invalid', name)
        canonical.add(name.casefold())
    required = REQUIRED
    if latest >= version('0.50.0b1'):
        required = required | {'faceforge/face_packs.py', 'faceforge/pack_ui.py', 'faceforge/quality.py',
                               'faceforge/repair.py', 'faceforge/performance.py', 'faceforge/performance_ui.py',
                               'faceforge/ui_style.py'}
    if latest >= version('0.50.0b3'):
        required = required | {'faceforge/model_viewer.py', 'faceforge/workspace.py'}
    if latest >= version('0.50.0b6'):
        required = required | {'faceforge/eye_editor.py', 'pesfmt/face_diff.py'}
    if latest >= version('0.50.0b7'):
        required = required | {'faceforge/photo_enhance_ui.py'}
    if latest > version('0.50.0b9'):
        required = required | {'faceforge/sculpt.py'}
    if latest >= version('0.51.0'):
        required = required | {'faceforge/shell.py', 'faceforge/pages.py'}
    if latest >= version('0.52.0'):
        required = required | {'faceforge/dropfiles.py'}
    if latest >= version('0.60.0'):
        required = required | {'faceforge/texts.py', 'faceforge/language.py', 'faceforge/options.py',
                               'faceforge/settings.py', 'faceforge/setup_wizard.py'}
    if latest >= version('0.65.0'):
        required = required | {'faceforge/hair_parts.py', 'faceforge/hair_transform.py'}
    if latest >= version('0.65.1b1'):
        required = required | {'faceforge/eta.py'}
    if latest >= version('0.65.1b3'):
        required = required | {'faceforge/skintone.py', 'tools/fix_faces.py'}
    if latest >= version('0.65.1b5'):
        required = required | {'faceforge/touch_panel_tone.py'}
    if latest >= version('0.66.0b1'):
        required = required | {'faceforge/geometry.py', 'faceforge/eye_model.py',
                               'faceforge/eye_views.py', 'faceforge/eye_views_ui.py',
                               'faceforge/viewport_overlay.py', 'faceforge/photo_overlay.py',
                               'faceforge/export_check.py', 'faceforge/texture_studio.py',
                               'faceforge/texture_studio_ui.py', 'faceforge/miniface_studio.py',
                               'faceforge/miniface_studio_ui.py', 'faceforge/batch_preset.py',
                               'faceforge/batch_preset_ui.py'}
    if latest >= version('0.66.0b1'):
        required = required | {'faceforge/tutorial.py', 'faceforge/tutorial_ui.py', 'faceforge/next_step.py',
                                    'faceforge/game_center.py', 'faceforge/game_center_ui.py',
                                    'faceforge/texture_layers.py', 'faceforge/texture_layers_ui.py',
                                    'faceforge/miniface_batch.py', 'faceforge/miniface_batch_ui.py'}
    if latest >= version('0.66.0b4'):
        required = required | {'faceforge/skin_color.py', 'faceforge/skin_color_ui.py'}
    if latest >= version('0.66.0b5'):
        required = required | {'faceforge/hair_swap.py', 'faceforge/hair_swap_ui.py'}
    if latest >= version('0.66.0b7'):
        required = required | {'faceforge/photo_compare.py', 'faceforge/photo_compare_ui.py'}
    if latest >= version('0.66.0b9'):
        required = required | {'faceforge/donate_prompt.py', 'faceforge/donate_prompt_ui.py'}
    if latest >= version('0.66.0b12'):
        required = required | {'faceforge/hair_presets.py', 'faceforge/skin_match.py', 'faceforge/skin_match_ui.py'}
    if latest >= version('0.65.1b6'):
        required = required | {'faceforge/team_folders.py'}
    if not required <= canonical or 'FaceForge.pyw' not in files:
        raise InstallerError('invalid', ', '.join(sorted(required - canonical)))
    return raw


def unpack(archive, staging, current, expected=None, cancelled=lambda: False):
    """Stream and validate every payload entry, including CRC and SHA-256."""
    with ZipFile(archive) as source:
        entries = source.infolist()
        if (len(entries) > MAX_FILES or sum(item.file_size for item in entries) > MAX_BYTES
                or len(entries) != len({item.filename.casefold() for item in entries})):
            raise InstallerError('invalid', 'archive limits or duplicate entries')
        for entry in entries:
            path = safe_path(entry.filename)
            kind = stat.S_IFMT(entry.external_attr >> 16)
            if entry.is_dir() or kind not in (0, stat.S_IFREG) or entry.flag_bits & 1:
                raise InstallerError('invalid', str(path))
        try:
            with source.open(MANIFEST) as handle:
                raw = parse_json(handle.read(MAX_JSON + 1))
        except KeyError as error:
            raise InstallerError('invalid', MANIFEST) from error
        data = manifest_data(raw, current)
        if expected is not None and version(data['version']) != version(expected):
            raise InstallerError('invalid', 'GitHub tag / manifest version')
        if {entry.filename for entry in entries} != ({MANIFEST} | set(data['files'])):
            raise InstallerError('invalid', 'payload inventory')
        for name, digest in data['files'].items():
            if cancelled():
                raise InstallerError('cancelled')
            dst = inside(staging, name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            with source.open(name) as reader, dst.open('xb') as writer:
                verified = hashlib.sha256()
                while chunk := reader.read(CHUNK):
                    if cancelled():
                        raise InstallerError('cancelled')
                    writer.write(chunk)
                    verified.update(chunk)
            if verified.hexdigest() != digest:
                raise InstallerError('invalid', name)
            if dst.suffix in ('.py', '.pyw'):
                if dst.stat().st_size > MAX_JSON:
                    raise InstallerError('invalid', name)
                compile(dst.read_bytes(), name, 'exec')
        if app_version(staging / 'FaceForge.pyw') != version(data['version']):
            raise InstallerError('invalid', 'FaceForge.pyw VERSION')
        return data


def compare_files(root, files, cancelled=lambda: False):
    """Classify only manifest-listed program files; never traverse user folders."""
    result = {'changed': [], 'added': [], 'unchanged': [], 'protected': sorted(PROTECTED)}
    known = {name.casefold() for name in KNOWN_PROGRAM}          # the list has upper-case names, the lookup is lower-case
    state = inside(root, STATE + '/program-index.json')
    if state.is_file() and (Path(root) / 'FaceForge.pyw').is_file():
        index = json_data(state)
        if isinstance(index, dict) and index.get('version') == str(app_version(Path(root) / 'FaceForge.pyw')):
            known.update(name.casefold() for name in index.get('files', []) if isinstance(name, str))
    for name, digest in files.items():
        if cancelled():
            raise InstallerError('cancelled')
        program_path(name)
        target = inside(root, name)
        if target.exists() and not target.is_file():
            raise InstallerError('invalid', name)
        state = ('added' if not target.is_file() else
                 'unchanged' if checksum(target, cancelled) == digest else 'changed')
        if state == 'changed' and name.casefold() not in known and not re.fullmatch(r'assets/flags/[a-z]{2}\.png', name.casefold()):
            raise InstallerError('invalid', 'Unknown existing file: ' + name)
        result[state].append(name)
    return result


def prepare(root, archive, expected=None, cancelled=lambda: False):
    with tempfile.TemporaryDirectory(prefix='faceforge-validate-') as folder:
        current = app_version(Path(root) / 'FaceForge.pyw')
        result = unpack(archive, Path(folder), current, expected, cancelled)
        migration_steps(current, version(result['version']), result.get('migrations', []))
        result['comparison'] = compare_files(root, result['files'], cancelled)
        return result


def replace_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def filesystem_files(root):
    root = Path(root).resolve()
    for directory, folders, files in os.walk(root, followlinks=False):
        for name in sorted(folders + files):
            candidate = Path(directory, name)
            relative = candidate.relative_to(root).as_posix()
            inside(root, relative)
            if candidate.is_file():
                yield candidate, relative
            elif not candidate.is_dir():
                raise InstallerError('backup_failed', candidate)


def user_roots(root):
    settings = inside(root, 'settings.json')
    cfg = json_data(settings) if settings.is_file() else {}
    if not isinstance(cfg, dict):
        raise InstallerError('backup_failed', settings)
    configured = cfg.get('project_roots', [])
    if not isinstance(configured, list):
        configured = []
    values = [cfg.get('out'), *configured]
    roots = []
    for value in values:
        if not isinstance(value, str) or not Path(value).is_absolute():
            continue
        path = Path(value).resolve()
        if path.is_dir() and not path.is_relative_to(root) and not root.is_relative_to(path) and path != path.parent:
            if not any(path.is_relative_to(parent) for parent in roots):
                roots = [other for other in roots if not other.is_relative_to(path)]
                roots.append(path)
    return roots


def backup(root, names, current, cancelled=lambda: False, *, legacy_user_snapshot=False, include_settings=True):
    key = uuid.uuid4().hex
    target = inside(root, f'{STATE}/backups/{key}')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.backup-', dir=target.parent.parent) as folder:
        working = Path(folder) / key
        working.mkdir()
        data = _backup(root, working, key, names, current, cancelled, legacy_user_snapshot, include_settings)
        working.rename(target)
    return target, data


def _backup(root, target, key, names, current, cancelled, legacy_user_snapshot, include_settings):
    objects = target / 'objects'
    objects.mkdir()
    program, settings, external = {}, {}, {}

    def add(source):
        if cancelled():
            raise InstallerError('cancelled')
        before = source.stat()
        digest = checksum(source, cancelled)
        item = objects / digest
        if not item.exists():
            shutil.copy2(source, item)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or checksum(item, cancelled) != digest:
            raise InstallerError('backup_failed', source)
        return digest

    for name in names:
        program_path(name)
        path = inside(root, name)
        if path.exists() and not path.is_file():
            raise InstallerError('backup_failed', name)
        program[name] = add(path) if path.is_file() else None
    config = inside(root, 'settings.json')
    if include_settings and config.is_file():
        settings['settings.json'] = add(config)
    if legacy_user_snapshot:
        for entry in root.iterdir():
            name = entry.name
            # The runtime, caches and downloaded packages are preserved in place.
            if (name.casefold() in PROTECTED - {'runtime', '.venv', 'cache', 'downloads'}
                    or name.casefold() == 'assets'):
                path = inside(root, name)
                if path.is_file():
                    settings[name] = add(path)
                elif path.is_dir():
                    for source, relative in filesystem_files(path):
                        settings[f'{name}/{relative}'] = add(source)
        for index, path in enumerate(user_roots(root)):
            external[str(index)] = {'source': str(path), 'files': {relative: add(file)
                                                                   for file, relative in filesystem_files(path)}}
    data = dict(format=1, id=key, version=str(current), date=stamp(), program=program, settings=settings,
                external=external)
    write_json(target / 'backup.json', data)
    _check_backup(target, key, cancelled)
    return data


def check_backup(root, key, cancelled=None):
    if not isinstance(key, str) or not BACKUP_ID.fullmatch(key):
        raise InstallerError('backup_failed')
    path = inside(root, f'{STATE}/backups/{key}')
    return path, _check_backup(path, key, cancelled)


def _check_backup(path, key, cancelled):
    data = json_data(inside(path, 'backup.json'))
    if not isinstance(data, dict) or data.get('id') != key or data.get('format') != 1:
        raise InstallerError('backup_failed')
    version(data.get('version'))
    entries = []
    for name, digest in data['program'].items():
        program_path(name)
        if digest is not None:
            entries.append(digest)
    for name, digest in data['settings'].items():
        if safe_path(name).parts[0].casefold() not in PROTECTED | {'assets'}:
            raise InstallerError('backup_failed', name)
        entries.append(digest)
    for location in data['external'].values():
        for name, digest in location['files'].items():
            safe_path(name)
            entries.append(digest)
    for digest in set(entries):
        if not isinstance(digest, str) or not DIGEST.fullmatch(digest) or checksum(
                inside(path, f'objects/{digest}'), cancelled) != digest:
            raise InstallerError('backup_failed', digest)
    return data


@contextmanager
def installation_lock(root):
    lock = inside(root, STATE + '/install.lock')
    lock.parent.mkdir(exist_ok=True)
    with lock.open('a+b') as handle:
        handle.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def migration_steps(current, target, declarations):
    """Support additional settings migrations without executing ZIP-provided scripts."""
    names, steps = set(), []
    setting_key = re.compile(r'[a-z][a-z0-9_]{0,79}\Z')
    for item in declarations:
        if isinstance(item, str) and item in MIGRATIONS:
            mid, at, defaults, renames = item, version(MIGRATIONS[item]), {}, {}
        elif isinstance(item, dict):
            mid, at = item.get('id'), version(item.get('at'))
            defaults, renames = item.get('defaults', {}), item.get('rename', {})
            if (not isinstance(mid, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,79}', mid) or mid in MIGRATIONS
                    or not isinstance(defaults, dict) or not isinstance(renames, dict)
                    or any(not setting_key.fullmatch(key) for key in defaults.keys() | renames.keys())
                    or any(not isinstance(value, str) or not setting_key.fullmatch(value) for value in renames.values())
                    or any(type(value) not in (str, bool, int, float, list, dict, type(None))
                           for value in defaults.values())):
                raise InstallerError('incompatible', 'migration')
        else:
            raise InstallerError('incompatible', 'migration')
        if mid in names or at > target:
            raise InstallerError('incompatible', mid)
        names.add(mid)
        if current < at:
            steps.append((at, mid, defaults, renames))
    required = {name for name, at in MIGRATIONS.items() if current < version(at) <= target}
    if required - names:
        raise InstallerError('incompatible', 'missing migration declaration')
    return sorted(steps, key=lambda step: step[:2])


def migrate(root, plan):
    if not plan:
        return
    path = inside(root, 'settings.json')
    if not path.is_file():
        return
    data = json_data(path)
    before = dict(data)
    for _, migration, defaults, renames in plan:
        if migration == 'project-settings-v1':
            defaults = {'project_roots': [], 'project_autosave': 30, 'project_backup_days': 30}
        for old, new in renames.items():
            if old in data and new not in data:
                data[new] = data.pop(old)
        for key, value in defaults.items():
            data.setdefault(key, value)
    if data != before:
        write_json(path, data)


def restore_files(root, path, data, *, user=False):
    for name, digest in data['program'].items():
        destination = inside(root, name)
        if digest is None:
            destination.unlink(missing_ok=True)
        else:
            replace_file(path / 'objects' / digest, destination)
    settings = data['settings'] if user else {name: digest for name, digest in data['settings'].items()
                                             if name.casefold() == 'settings.json'}
    for name, digest in settings.items():
        replace_file(path / 'objects' / digest, inside(root, name))
    if user:
        approved = set(user_roots(root))
        for location in data['external'].values():
            target = Path(location['source']).resolve()
            if target not in approved:
                continue
            for name, digest in location['files'].items():
                file = inside(target, name)
                if not file.exists():
                    replace_file(path / 'objects' / digest, file)


def log_event(root, event, **values):
    state = inside(root, STATE)
    state.mkdir(exist_ok=True)
    with inside(state, 'history.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(date=stamp(), event=event, **values), ensure_ascii=False) + '\n')


def latest_history(root):
    path = inside(root, STATE + '/history.jsonl')
    if not path.is_file():
        return []
    with path.open('rb') as stream:
        start = max(0, path.stat().st_size - MAX_JSON)
        stream.seek(start)
        if start:
            stream.readline()
        return [json.loads(line) for line in stream if line.strip()][-150:]


def safe_log(root, event, **values):
    try:
        log_event(root, event, **values)
    except (OSError, ValueError):
        pass


def recover_interrupted(root):
    root = Path(root).resolve()
    with installation_lock(root):
        return _recover_interrupted(root)


def _recover_interrupted(root):
    journal = inside(root, STATE + '/pending.json')
    if not journal.is_file():
        return False
    data = json_data(journal)
    path, saved = check_backup(root, data['backup'])
    restore_files(root, path, saved, user=bool(data.get('restore_user')))
    journal.unlink()
    safe_log(root, 'restored', version=saved['version'], backup=saved['id'])
    return True


def apply(root, archive, progress=lambda _: None, expected=None, verify_runtime=None,
          cancelled=lambda: False):
    root = Path(root).resolve()
    saved = None
    with installation_lock(root), tempfile.TemporaryDirectory(prefix='faceforge-update-') as scratch:
        staging = Path(scratch)
        _recover_interrupted(root)
        current = app_version(root / 'FaceForge.pyw')
        try:
            progress('checking')
            data = unpack(archive, staging, current, expected, cancelled)
            upgraded = version(data['version'])
            plan = migration_steps(current, upgraded, data.get('migrations', []))
            progress('prepare')
            comparison = compare_files(root, data['files'], cancelled)
            affected = comparison['changed'] + comparison['added']
            if cancelled():
                raise InstallerError('cancelled')
            progress('backup')
            saved = backup(root, affected, current, cancelled, include_settings=bool(plan))
            if cancelled():
                raise InstallerError('cancelled')
            journal = inside(root, STATE + '/pending.json')
            write_json(journal, {'backup': saved[1]['id']})
            try:
                progress('install')
                for name in sorted(affected, key=lambda name: name == 'FaceForge.pyw'):
                    replace_file(staging / name, inside(root, name))
                progress('migrate')
                migrate(root, plan)
                progress('verify')
                for name, digest in data['files'].items():
                    if checksum(inside(root, name)) != digest:
                        raise InstallerError('invalid', name)
                if verify_runtime:
                    verify_runtime(root)
                write_json(inside(root, STATE + '/program-index.json'),
                           {'version': str(upgraded), 'files': sorted(data['files'])})
            except Exception:
                _recover_interrupted(root)
                raise
            journal.unlink()
            safe_log(root, 'installed', version=str(upgraded), previous=str(current), backup=saved[1]['id'], changed=affected,
                     unchanged=comparison['unchanged'])
            progress('complete')
            return saved[1]['id']
        except Exception as error:
            safe_log(root, 'failed', version=str(current), error=str(error),
                     backup=saved[1]['id'] if saved else None)
            raise


def restore(root, key, progress=lambda _: None, verify_runtime=None):
    root = Path(root).resolve()
    with installation_lock(root):
        _recover_interrupted(root)
        progress('checking')
        path, data = check_backup(root, key)
        current = app_version(root / 'FaceForge.pyw')
        progress('backup')
        legacy = bool(data['external'] or set(data['settings']) - {'settings.json'})
        safety = backup(root, data['program'], current, legacy_user_snapshot=legacy, include_settings=bool(data['settings']))
        journal = inside(root, STATE + '/pending.json')
        write_json(journal, {'backup': safety[1]['id'], 'restore_user': True})
        try:
            progress('install')
            # Keep current user changes as a separate verified backup.
            restore_files(root, path, data, user=True)
            progress('verify')
            if app_version(root / 'FaceForge.pyw') != version(data['version']):
                raise InstallerError('backup_failed')
            if verify_runtime:
                verify_runtime(root)
        except Exception:
            _recover_interrupted(root)
            raise
        journal.unlink()
        safe_log(root, 'restored', version=data['version'], previous=str(current), backup=safety[1]['id'])
        progress('complete')


def build_package(root, output, minimum=SUPPORTED_FROM, notes='', migrations=()):
    root, output = Path(root).resolve(), Path(output)
    installed = app_version(root / 'FaceForge.pyw')
    files = {}
    for folder in (*sorted(CODE_DIRS), 'assets'):
        for file in (root / folder).rglob('*'):
            if not file.is_file():
                continue
            name = file.relative_to(root).as_posix()
            # Changed since Beta 4, whose installer does not know this file and would reject the update.
            if name == 'docs/Player-Creation-Studio.md':
                continue
            # Internal status notes and the old tutorial folder: the installers of 0.68-0.69.2 do not know these
            # (upper-case names) and would reject the whole update when they changed.  Tutorials are in docs/guide.
            if name.startswith(('docs/DEVELOPMENT_STATUS_', 'docs/tutorial/')):
                continue
            try:
                program_path(name)
            except InstallerError:
                continue
            files[name] = checksum(inside(root, name))
    for file in root.iterdir():
        if file.name.casefold() in ROOT_FILES and file.is_file():
            files[file.name] = checksum(inside(root, file.name))
    data = dict(product=PRODUCT, format=1, platform='windows', version=str(installed),
                minimum=str(version(minimum)), python=[3, 12], notes=notes,
                migrations=[*(key for key, at in MIGRATIONS.items() if version(at) <= installed), *migrations],
                files=files)
    manifest_data(data, version(minimum))
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        staged = Path(handle.name)
    try:
        with ZipFile(staged, 'w', compression=ZIP_DEFLATED, compresslevel=5) as archive:
            archive.writestr(MANIFEST, json.dumps(data, ensure_ascii=False))
            for name in sorted(files):
                archive.write(inside(root, name), name)
        with tempfile.TemporaryDirectory(prefix='faceforge-package-') as folder:
            unpack(staged, Path(folder), version(minimum))
        os.replace(staged, output)
    finally:
        staged.unlink(missing_ok=True)


def verify_application(root, python=None):
    python = python or sys.executable
    result = subprocess.run([python, '-I', '-c', 'import runpy,sys; runpy.run_path(sys.argv[1])',
                             str(root / 'FaceForge.pyw')], cwd=root, capture_output=True, timeout=30,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise InstallerError('invalid', result.stderr.decode('utf-8', 'replace')[-2500:])
