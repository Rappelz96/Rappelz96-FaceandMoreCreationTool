import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

from faceforge import updates
from faceforge import update_installer as installer
from faceforge.updates import check_release, download_folder, download_release, download_selective, _TEXT


class UpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        root = Path(__file__).resolve().parents[1]
        cls.release = str(installer.app_version(root / 'FaceForge.pyw'))
        cls.package = Path(scratch.name) / f'FaceForge-v{cls.release}-Update.zip'
        installer.build_package(root, cls.package, notes='Neue Funktion')

    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.root = self.base / 'Ältere Installation'
        self.root.mkdir()
        (self.root / 'FaceForge.pyw').write_text("VERSION = '0.44-beta'\n", encoding='utf-8')
        self.original = b'{"theme":"dark","faces":["Spielordner"]}'
        (self.root / 'settings.json').write_bytes(self.original)
        (self.root / 'Data' / 'Projects').mkdir(parents=True)
        self.project = self.root / 'Data' / 'Projects' / 'Altes Projekt.json'
        self.project.write_text('Project', encoding='utf-8')

    def update_zip(self, changes=None, remove=(), add=None):
        output = self.base / 'modified.zip'
        with ZipFile(self.package) as source, ZipFile(output, 'w') as archive:
            for name in source.namelist():
                if name in remove:
                    continue
                value = source.read(name)
                if name == installer.MANIFEST and changes:
                    data = json.loads(value)
                    data.update(changes)
                    value = json.dumps(data).encode()
                archive.writestr(name, value)
            for name, value in (add or {}).items():
                archive.writestr(name, value)
        return output

    def test_validate_install_and_restore_direct_jump(self):
        validated = installer.prepare(self.root, self.package, self.release)
        self.assertEqual(validated['notes'], 'Neue Funktion')
        phases = []
        key = installer.apply(self.root, self.package, phases.append, verify_runtime=installer.verify_application)
        self.assertEqual(phases, ['checking', 'prepare', 'backup', 'install', 'migrate', 'verify', 'complete'])
        self.assertEqual(str(installer.app_version(self.root / 'FaceForge.pyw')), self.release)
        self.assertEqual(json.loads((self.root / 'settings.json').read_text())['project_autosave'], 30)
        self.assertEqual(self.project.read_text(encoding='utf-8'), 'Project')
        self.assertTrue(self.package.exists())
        path, backup = installer.check_backup(self.root, key)
        self.assertEqual((path / 'objects' / backup['settings']['settings.json']).read_bytes(), self.original)
        self.assertEqual(set(backup['settings']), {'settings.json'})
        self.assertEqual(backup['external'], {})
        self.project.write_text('Project edited after upgrade', encoding='utf-8')
        installer.restore(self.root, key)
        self.assertEqual(str(installer.app_version(self.root / 'FaceForge.pyw')), '0.44b0')
        self.assertEqual(self.project.read_text(encoding='utf-8'), 'Project edited after upgrade')
        self.assertEqual([event['event'] for event in installer.latest_history(self.root)], ['installed', 'restored'])

    def test_beta6_eye_modules_are_required_and_allowed_for_followup_updates(self):
        manifest = installer.prepare(self.root, self.package, self.release)
        eye_files = ('faceforge/eye_editor.py', 'pesfmt/face_diff.py')
        for name in eye_files:
            self.assertIn(name, manifest['files'])

        with ZipFile(self.package) as archive:
            raw = json.loads(archive.read(installer.MANIFEST))
        for name in eye_files:
            damaged = dict(raw, files=dict(raw['files']))
            damaged['files'].pop(name)
            with self.subTest(missing=name), self.assertRaises(installer.InstallerError):
                installer.manifest_data(damaged, installer.version('0.50.0b5'))

        for name in eye_files:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'older eye module')
        comparison = installer.compare_files(
            self.root, {name: manifest['files'][name] for name in eye_files})
        self.assertEqual(set(comparison['changed']), set(eye_files))

    def test_selective_update_preserves_unchanged_program_and_user_assets(self):
        with ZipFile(self.package) as archive:
            path = self.root / 'faceforge/editor.py'
            path.parent.mkdir()
            path.write_bytes(archive.read('faceforge/editor.py'))
        original_stat = path.stat().st_mtime_ns
        assets = [self.root / name for name in ('Faces/hair.ftex', 'Faces/beard.ftex', 'Data/minifaces/player_1.dds',
                  'Data/Presets/custom.json', 'Output/export.dds', 'models/custom.bin')]
        for asset in assets:
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(str(asset).encode())
        before = {asset: asset.read_bytes() for asset in assets}
        comparison = installer.prepare(self.root, self.package)['comparison']
        self.assertIn('faceforge/editor.py', comparison['unchanged'])
        key = installer.apply(self.root, self.package)
        _, backup = installer.check_backup(self.root, key)
        self.assertNotIn('faceforge/editor.py', backup['program'])
        self.assertEqual(path.stat().st_mtime_ns, original_stat)
        self.assertEqual({asset: asset.read_bytes() for asset in assets}, before)
        installer.restore(self.root, key)
        self.assertEqual(path.stat().st_mtime_ns, original_stat)
        self.assertEqual({asset: asset.read_bytes() for asset in assets}, before)

    def test_update_does_not_read_user_library_or_external_output(self):
        external = self.base / 'external output'
        external.mkdir()
        (external / 'asset.bin').write_bytes(b'external')
        asset = self.root / 'Faces' / 'large-library.ftx'
        asset.parent.mkdir()
        asset.write_bytes(b'local')
        config = self.root / 'settings.json'
        installer.write_json(config, {'out': str(external), 'theme': 'dark'})
        with patch.object(installer, 'filesystem_files', side_effect=AssertionError('user scan')):
            key = installer.apply(self.root, self.package)
        _, data = installer.check_backup(self.root, key)
        self.assertEqual(set(data['settings']), {'settings.json'})
        self.assertEqual(data['external'], {})
        self.assertEqual(asset.read_bytes(), b'local')
        self.assertEqual((external / 'asset.bin').read_bytes(), b'external')

    def test_legacy_full_backup_can_still_restore_a_project(self):
        _, old = installer.backup(self.root, ['FaceForge.pyw'], installer.version('0.44b0'),
                                  legacy_user_snapshot=True)
        self.project.unlink()
        installer.restore(self.root, old['id'])
        self.assertEqual(self.project.read_text(encoding='utf-8'), 'Project')

    def test_invalid_archive_missing_file_and_bad_digest(self):
        bad = self.base / 'invalid.zip'
        bad.write_bytes(b'Not ZIP')
        archives = [bad,
                    self.update_zip(remove=('FaceForge.pyw',))]
        for archive in archives:
            with self.assertRaises((ValueError, OSError, BadZipFile)):
                installer.prepare(self.root, archive)
        with self.assertRaises(ValueError):
            installer.prepare(self.root, self.update_zip(remove=('FaceForge.pyw',), add={
                'FaceForge.pyw': b"VERSION = '0.48'\n# changed by somebody else"
            }))

    def test_crc_damage(self):
        damaged = self.base / 'damaged.zip'
        original = bytearray(self.package.read_bytes())
        with ZipFile(io.BytesIO(original)) as archive:
            header = archive.getinfo('FaceForge.pyw').header_offset
        name_size = int.from_bytes(original[header + 26:header + 28], 'little')
        extra_size = int.from_bytes(original[header + 28:header + 30], 'little')
        original[header + 30 + name_size + extra_size + 30] ^= 0x40
        damaged.write_bytes(original)
        with self.assertRaises((BadZipFile, ZlibError)):
            installer.prepare(self.root, damaged)

    def test_version_errors_and_minimum(self):
        for current, changes, code in [
                (self.release, {}, 'not_newer'), (self.release + '.post1', {}, 'not_newer'),
                                       ('0.44', {'version': 'oops'}, 'invalid'),
                                       ('0.44', {'minimum': '0.46'}, 'incompatible'),
                                       ('0.44', {'migrations': []}, 'incompatible')]:
            (self.root / 'FaceForge.pyw').write_text(f'VERSION = {current!r}')
            with self.subTest(current=current, changes=changes), self.assertRaises(installer.InstallerError) as error:
                installer.prepare(self.root, self.update_zip(changes))
            self.assertEqual(error.exception.code, code)
        (self.root / 'FaceForge.pyw').write_text("VERSION = '0.44'")
        with self.assertRaises(installer.InstallerError):
            installer.prepare(self.root, self.package, '999.0')

    def test_path_traversal_and_protected_entries(self):
        for path in ('../outside', 'C:/Windows/system.ini', 'tools/CON', 'tools/../settings.json',
                     'settings.json', 'Data/Projects/project.json', 'tools/file.py:stream'):
            with self.subTest(path=path), self.assertRaises(installer.InstallerError):
                installer.prepare(self.root, self.update_zip(add={path: b'tamper'}))
        self.assertEqual((self.root / 'settings.json').read_bytes(), self.original)
        self.assertFalse((self.base / 'outside').exists())
        with self.assertRaises(installer.InstallerError):
            installer.program_path('Data/Assets/logo.png')

    def test_failed_runtime_verification_recovers_and_retains_backup(self):
        def fail(root):
            raise OSError('simulated invalid runtime')
        with self.assertRaisesRegex(OSError, 'simulated'):
            installer.apply(self.root, self.package, verify_runtime=fail)
        self.assertEqual(str(installer.app_version(self.root / 'FaceForge.pyw')), '0.44b0')
        self.assertEqual((self.root / 'settings.json').read_bytes(), self.original)
        self.assertFalse((self.root / 'faceforge' / 'update_ui.py').exists())
        history = installer.latest_history(self.root)
        self.assertEqual(history[-1]['event'], 'failed')
        installer.check_backup(self.root, history[-1]['backup'])

    def test_interrupted_transaction_recovery(self):
        names = ('FaceForge.pyw', 'tools/added.py')
        _, data = installer.backup(self.root, names, installer.version('0.44b0'))
        installer.write_json(self.root / installer.STATE / 'pending.json', {'backup': data['id']})
        (self.root / 'FaceForge.pyw').write_text("VERSION = '0.48'")
        (self.root / 'tools').mkdir()
        (self.root / 'tools' / 'added.py').touch()
        self.assertTrue(installer.recover_interrupted(self.root))
        self.assertEqual(installer.app_version(self.root / 'FaceForge.pyw'), installer.version('0.44b0'))
        self.assertFalse((self.root / 'tools' / 'added.py').exists())
        self.assertFalse(installer.recover_interrupted(self.root))

    def test_ordered_declarative_migrations_on_direct_jump(self):
        older = {'id': 'rename-user-option', 'at': '0.50', 'rename': {'theme': 'skin'}}
        newer = {'id': 'new-default', 'at': '0.60', 'defaults': {'skin': 'light', 'example': True}}
        plan = installer.migration_steps(installer.version('0.44'), installer.version('0.60'),
                                         [newer, 'project-settings-v1', older])
        installer.migrate(self.root, plan)
        values = json.loads((self.root / 'settings.json').read_text())
        self.assertEqual(values['skin'], 'dark')
        self.assertTrue(values['example'])
        self.assertEqual(values['project_autosave'], 30)

    def test_cancel_and_corrupted_backup(self):
        with self.assertRaises(installer.InstallerError) as error:
            installer.apply(self.root, self.package, cancelled=lambda: True)
        self.assertEqual(error.exception.code, 'cancelled')
        key = installer.apply(self.root, self.package)
        folder, data = installer.check_backup(self.root, key)
        (folder / 'objects' / data['settings']['settings.json']).write_bytes(b'bad')
        with self.assertRaises(installer.InstallerError):
            installer.restore(self.root, key)
        self.assertEqual(str(installer.app_version(self.root / 'FaceForge.pyw')), self.release)


    def test_manifest_download_only_fetches_changed_files(self):
        import hashlib
        from urllib.parse import unquote
        repo = 'owner/faceforge'
        manifest_url = 'https://github.com/owner/faceforge/releases/download/v' + self.release + '/FaceForge-Update-Manifest.json'
        with ZipFile(self.package) as source:
            manifest = source.read(installer.MANIFEST)
            payload = {name: source.read(name) for name in source.namelist() if name != installer.MANIFEST}
        local = self.root / 'faceforge/editor.py'
        local.parent.mkdir(exist_ok=True)
        local.write_bytes(payload['faceforge/editor.py'])
        requests = []
        class Download(io.BytesIO):
            def __init__(self, value, url):
                super().__init__(value)
                self.url = url
            def geturl(self):
                return self.url
        def opener(request, **_):
            url = request.full_url
            requests.append(url)
            if url == manifest_url:
                return Download(manifest, url)
            file = unquote(url.split('/v' + self.release + '/', 1)[1])
            return Download(payload[file], url)
        release = dict(version='v' + self.release, filename='FaceForge-Update.zip',
                       manifest_asset=manifest_url, manifest_digest='sha256:' + hashlib.sha256(manifest).hexdigest())
        obtained = download_selective(release, self.base, repo, self.root, opener=opener)
        self.assertEqual(len(requests), len(payload))  # manifest + all but one file
        self.assertFalse(any(url.endswith('/faceforge/editor.py') for url in requests))
        self.assertIn('faceforge/editor.py', installer.prepare(self.root, obtained)['comparison']['unchanged'])
        with self.assertRaises(installer.InstallerError):
            download_selective(dict(release, manifest_digest='sha256:' + '0' * 64), self.base,
                               repo, self.root, opener=opener)


class DownloadTests(unittest.TestCase):
    def test_release_notes_use_matching_theme_colours(self):
        from faceforge.update_ui import text_colours

        lookup = {('TEntry', 'fieldbackground'): '#ffffff',
                  ('TLabel', 'background'): '#101319', ('TLabel', 'foreground'): '#e9e9f2'}
        with patch('faceforge.update_ui.ttk.Style') as style:
            style.return_value.lookup.side_effect = lambda name, option: lookup[name, option]
            self.assertEqual(text_colours(object()), {'background': '#101319', 'foreground': '#e9e9f2'})
    def test_windows_profile_redirect_and_xdg(self):
        with TemporaryDirectory() as working:
            home = Path(working).resolve()
            for name in ('Downloads', 'Mein Download-Ordner', '.config'):
                (home / name).mkdir()
            redirected = home / 'Mein Download-Ordner'
            self.assertEqual(download_folder(home=home, windows=True, lookup=lambda: redirected), redirected)
            self.assertEqual(download_folder(home=home, windows=True, lookup=lambda: None), home / 'Downloads')
            self.assertEqual(download_folder(redirected, home=home, windows=True), redirected)
            (home / '.config/user-dirs.dirs').write_text('XDG_DOWNLOAD_DIR="$HOME/Mein Download-Ordner"',
                                                        encoding='utf-8')
            self.assertEqual(download_folder(home=home, windows=False, environment={}), redirected)

    def test_github_selects_stable_and_downloads_preserving_existing_zip(self):
        repo = 'owner/faceforge'
        name = 'FaceForge-v0.48-Update.zip'
        url = f'https://github.com/{repo}/releases/download/v0.48/{name}'
        data = [{'tag_name': 'v0.49b1', 'prerelease': True},
                {'tag_name': 'v0.48', 'body': 'Notes', 'assets': [
                    {'name': name, 'browser_download_url': 'https://other.invalid/file'},
                    {'name': name, 'browser_download_url': url}]}]
        result = check_release(repo, '0.44', False, opener=lambda *_, **_opts: io.BytesIO(json.dumps(data).encode()))
        self.assertEqual(result['asset'], url)

        class Download(io.BytesIO):
            def geturl(self):
                return url

        with TemporaryDirectory() as working:
            directory = Path(working)
            existing = directory / name
            existing.write_bytes(b'keep')
            obtained = download_release(result, directory, repo, opener=lambda *_, **_opts: Download(b'zip'))
            self.assertEqual(obtained.read_bytes(), b'zip')
            self.assertEqual(existing.read_bytes(), b'keep')

    def test_all_27_languages_have_matching_fields(self):
        self.assertEqual(len(_TEXT), 27)
        for language, texts in _TEXT.items():
            self.assertEqual(set(texts), set(_TEXT['en']), language)
            self.assertIn('0.48', texts['summary'].format(current='0.44', version='0.48', size='1'))


class TwelveHourCheckTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {'update_repository': 'owner/repo', 'update_prereleases': False}

    def test_due_again_after_twelve_hours_only(self):
        self.assertTrue(updates.check_due(self.cfg, 1000.0))
        updates.remember_check(self.cfg, {'state': 'current', 'version': 'v1.0'}, 1000.0)
        self.assertFalse(updates.check_due(self.cfg, 1000.0 + 12 * 3600 - 1))
        self.assertTrue(updates.check_due(self.cfg, 1000.0 + 12 * 3600))
        self.assertTrue(updates.check_due(self.cfg, 999.0))          # clock set back

    def test_other_repository_or_channel_checks_again(self):
        updates.remember_check(self.cfg, {'state': 'current', 'version': 'v1.0'}, 1000.0)
        self.assertTrue(updates.check_due(dict(self.cfg, update_prereleases=True), 1001.0))
        self.assertTrue(updates.check_due(dict(self.cfg, update_repository='other/repo'), 1001.0))

    def test_found_release_is_kept_until_installed(self):
        updates.remember_check(self.cfg, {'state': 'available', 'version': 'v1.2'}, 1000.0)
        self.assertEqual(updates.pending_release(self.cfg, '1.1')['version'], 'v1.2')
        self.assertIsNone(updates.pending_release(self.cfg, '1.2'))
        self.assertIsNone(updates.pending_release({'update_last_check': 'broken'}, '1.1'))


if __name__ == '__main__':
    unittest.main()
