import ast
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image

from faceforge.project_faces import adopt, rebase_info, sync, thumbnail
from faceforge.projects import Project, compare, local_path, validate


class ProjectTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.project = Project.create(self.root, name='Stadion', description='Front', player='Robin')
        self.image = self.project.workspace / 'photos/front.png'
        self.image.parent.mkdir()
        Image.new('RGB', (12, 12), 'red').save(self.image)
        self.state = {'photo': 'photos/front.png', 'draft': {'values': {'skin_sat': 10},
                                                             'viewport': {'zoom': 1.5, 'pan': (2, 4)}}}

    def test_create_save_load_and_autosave_idempotency(self):
        self.assertTrue(self.project.save(self.state))
        manifest = self.project.read()
        stamp = (self.project.path / 'project.json').stat().st_mtime_ns
        self.assertFalse(self.project.save(self.state))
        self.assertEqual(stamp, (self.project.path / 'project.json').stat().st_mtime_ns)
        self.image.unlink()
        loaded = self.project.materialize()
        self.assertEqual(loaded, manifest)
        self.assertEqual(loaded['state']['draft']['viewport']['pan'], [2, 4])
        self.assertEqual(self.project.integrity(), ('OK', []))
        self.assertIsNotNone(thumbnail(self.project, loaded))

    def test_version_and_backup_and_compare(self):
        self.project.save(self.state)
        first = self.project.checkpoint('version', 'Start')
        self.state['draft']['values']['skin_sat'] = 35
        Image.new('RGB', (12, 12), 'blue').save(self.image)
        self.project.save(self.state)
        current = self.project.read()
        self.assertEqual(compare(first['manifest'], current), ([], [], ['photos/front.png']))
        self.project.restore('version', first['id'])
        self.assertEqual(self.project.read()['state']['draft']['values']['skin_sat'], 10)
        before_restore = self.project.checkpoints('backup')[0]
        self.project.restore('backup', before_restore['id'])
        self.assertEqual(self.project.read()['state'], current['state'])
        self.assertEqual(len(list((self.project.path / 'objects').glob('*'))), 2)

    def test_export_import_duplicate_and_soft_delete(self):
        self.project.save(self.state)
        self.project.checkpoint('version', 'Start')
        archive = self.root / 'saved.ffproject'
        self.project.export(archive)
        other = Project.import_archive(self.root, archive)
        self.assertNotEqual(other.read()['id'], self.project.read()['id'])
        self.assertEqual(other.read()['files'], self.project.read()['files'])
        dupe = self.project.duplicate(self.root, 'Kopie')
        self.assertEqual(dupe.read()['name'], 'Kopie')
        self.assertEqual(len(dupe.checkpoints('version')), 1)
        trash = dupe.trash()
        self.assertFalse(dupe.path.exists())
        self.assertTrue((trash / 'project.json').is_file())
        self.assertTrue(self.project.path.is_dir())

    def test_missing_and_corrupt_objects_repair_using_exact_work_file(self):
        self.project.save(self.state)
        digest = self.project.read()['files']['photos/front.png']
        path = self.project.object_path(digest)
        path.write_bytes(b'wrong')
        self.assertEqual(self.project.integrity()[0], 'ERROR')
        self.assertEqual(self.project.repair(), ['photos/front.png'])
        self.assertEqual(self.project.integrity()[0], 'OK')
        path.unlink()
        self.image.unlink()
        self.assertFalse(self.project.repair())
        self.assertEqual(self.project.integrity()[0], 'ERROR')

    def test_broken_metadata_and_missing_assets(self):
        self.state['assets'] = {'base': 'assets/old'}
        self.project.save(self.state)
        self.assertEqual(self.project.integrity()[0], 'WARNING')
        self.state['photo'] = 'photos/not-there.png'
        self.project.save(self.state)
        self.assertEqual(self.project.integrity()[0], 'ERROR')
        data = self.project.read()
        data['format'] = 999
        with self.assertRaises(ValueError):
            validate(data)

    def test_archive_rejects_traversal_and_invalid_objects(self):
        self.project.save(self.state)
        archive = self.root / 'invalid.ffproject'
        with ZipFile(archive, 'w') as package:
            package.writestr('../outside', 'outside')
        with self.assertRaises(ValueError):
            Project.import_archive(self.root, archive)
        self.assertFalse((self.root / 'outside').exists())
        with ZipFile(archive, 'w') as package:
            package.writestr('project.json', json.dumps(self.project.read()))
            for digest in self.project.read()['files'].values():
                package.writestr('objects/' + digest, 'damaged')
        with self.assertRaises(ValueError):
            Project.import_archive(self.root, archive)

    def test_missing_built_files_and_unsupported_paths(self):
        self.state.update(built=True, face_id='8')
        self.project.save(self.state)
        self.assertEqual(self.project.integrity()[0], 'ERROR')
        for path in ('../outside', '/root', 'x/bad:ads', 'x/CON', 'x/..', 'a//b'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                local_path(self.root, path)

    def test_failed_manifest_write_keeps_last_saved_manifest(self):
        self.project.save(self.state)
        saved = self.project.read()
        self.state['draft']['values']['skin_sat'] = 90
        with patch('faceforge.projects.write_json', side_effect=OSError('write failed')):
            with self.assertRaises(OSError):
                self.project.save(self.state)
        self.assertEqual(self.project.read(), saved)

    def test_exclusive_project_access(self):
        same_project = Project(self.project.path)
        self.project.acquire()
        try:
            with self.assertRaises(OSError):
                same_project.save(self.state)
        finally:
            self.project.release()
        self.assertTrue(same_project.save(self.state))

    def test_legacy_manifest_migration_preserves_exact_source(self):
        self.project.save(self.state)
        manifest = self.project.path / 'project.json'
        old = self.project.read()
        old['format'] = 0
        old.pop('completed')
        manifest.write_text(json.dumps(old), encoding='utf-8')
        data = self.project.migrate()
        self.assertEqual(data['format'], 1)
        self.assertFalse(data['completed'])
        self.assertEqual(json.loads((self.project.path / '.pre-migration-v0.json').read_text()), old)
        self.assertEqual(self.project.checkpoints('backup')[0]['manifest'], data)

    def test_retention_reclaims_only_unreferenced_objects(self):
        self.project.save(self.state)
        first = self.project.read()['files']['photos/front.png']
        self.project.checkpoint('version', 'Keep first')
        Image.new('RGB', (12, 12), 'blue').save(self.image)
        self.project.save(self.state)
        second = self.project.read()['files']['photos/front.png']
        backup = self.project.checkpoint('backup', 'Expire second')
        backup['date'] = '2000-01-01T00:00:00+00:00'
        file = self.project.path / 'backup' / (backup['id'] + '.json')
        file.write_text(json.dumps(backup), encoding='utf-8')
        Image.new('RGB', (12, 12), 'yellow').save(self.image)
        self.project.save(self.state)
        third = self.project.read()['files']['photos/front.png']
        self.project.prune(30)
        self.assertTrue(self.project.object_path(first).is_file())
        self.assertFalse(self.project.object_path(second).exists())
        self.assertTrue(self.project.object_path(third).is_file())

    def test_working_face_and_donor_are_copied_and_relinked(self):
        original_photo = self.root / 'original.png'
        Image.new('RGB', (8, 8), 'green').save(original_photo)
        output = self.root / 'output'
        donor = self.root / 'donor' / '8'
        for root in (output / '8', output / '_original' / '8', donor):
            (root / '#Win').mkdir(parents=True)
            (root / '#Win' / 'face.fpk').write_bytes(b'fixture')
        (output / '_original' / '8' / 'face.fpk').write_bytes(b'fixture')
        (output / '8_info.json').write_text(json.dumps({'base': str(donor), 'photo': str(original_photo)}))
        state = adopt(self.project, {'photo': str(original_photo), 'id': '8'}, {'out': str(output)})
        self.assertTrue(state['built'])
        self.assertIn('base', state['assets'])
        rebase_info(self.project, state)
        self.project.save(sync(self.project, state))
        self.assertEqual(self.project.integrity()[0], 'OK')
        info = json.loads((self.project.workspace / 'output/8_info.json').read_text())
        self.assertTrue(Path(info['photo']).is_relative_to(self.project.workspace))


class TranslationTests(unittest.TestCase):
    def test_project_translations(self):
        root = Path(__file__).resolve().parents[1]
        trees = [ast.parse((root / name).read_text(encoding='utf-8'))
                 for name in ('FaceForge.pyw', 'faceforge/texts.py')]
        keys = {node.value for tree in trees for node in ast.walk(tree) if isinstance(node, ast.Constant)
                and isinstance(node.value, str) and node.value.startswith('pm_')}
        self.assertGreaterEqual(len(keys), 35)
        for file in (root / 'lang').glob('*.json'):
            translations = json.loads(file.read_text(encoding='utf-8'))
            self.assertTrue(keys <= translations.keys(), file.name)


if __name__ == '__main__':
    unittest.main()
