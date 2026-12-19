import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import numpy as np
from faceforge import asset_catalog, face_packs, quality, update_installer, repair


class PackTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.cache = self.root / 'cache' / 'packs.json'
        self.assets = self.root / 'assets-cache'
        self.pack_a = self.root / 'library' / 'first' / 'face' / 'real'
        self.pack_b = self.root / 'library' / 'second' / 'face' / 'real'
        for folder in (self.pack_a / '10', self.pack_b / '20'):
            (folder / '#Win').mkdir(parents=True)
            (folder / '#Win/face.fpk').write_bytes(b'same')

    def test_selective_index_new_changed_and_duplicate(self):
        roots = [self.root / 'library']
        rows = face_packs.inventory(roots, self.cache)
        key = asset_catalog.asset_key(self.pack_a / '10')
        other = asset_catalog.asset_key(self.pack_b / '20')
        self.assertEqual(set(rows), {key, other})
        self.assertTrue(all(row['duplicate'] for row in rows.values()))
        self.assertEqual(face_packs.select(rows, 'manual', packs=[str(self.pack_a)]), [key])
        self.assertEqual(set(face_packs.select(rows, 'all')), set(rows))
        def inspect(folder, roots, files, reference):
            return dict(files=files, models=['face_high.fmdl'], types=['bald'], colour=None,
                        compatible=True, external=False, issues=[])
        with patch.object(asset_catalog, 'reference_uvs', return_value={'top': [0, 0]}), patch.object(asset_catalog, 'inspect', side_effect=inspect):
            records, _ = face_packs.import_selected(rows, [key], self.cache, self.assets)
            self.assertEqual(set(records), {key})
            next_rows = face_packs.inventory(roots, self.cache)
            self.assertEqual(next_rows[key]['status'], 'imported')
            self.assertEqual(face_packs.select(next_rows, 'new'), [other])
            records, _ = face_packs.import_selected(next_rows, [other], self.cache, self.assets)
            self.assertEqual(set(records), {key, other})
        (self.pack_a / '10/#Win/face.fpk').write_bytes(b'changed content')
        updated = face_packs.inventory(roots, self.cache)
        self.assertEqual(updated[key]['status'], 'updated')
        self.assertFalse(updated[key]['duplicate'])
        self.assertEqual(updated[other]['status'], 'imported')
        self.assertIsNone(face_packs.inventory(roots, self.cache, cancelled=lambda: True))

    def test_active_pack_selection_limit_and_new_pack_discovery(self):
        roots = [self.root / 'library']
        rows = face_packs.inventory(roots, self.cache, duplicates=False)
        self.assertEqual(len(face_packs.available_roots(roots, rows)), 2)
        self.assertEqual(len(face_packs.active_roots(roots, {'active_limit': 1}, rows)), 1)
        self.assertEqual(face_packs.active_roots(roots, {'active_packs': [str(self.pack_b)]}, rows), [str(self.pack_b.resolve())])
        self.assertEqual(face_packs.active_roots(roots, {'active_packs': []}, rows), [])
        third = self.root / 'library' / 'third' / 'face' / 'real' / '33' / '#Win'
        third.mkdir(parents=True)
        (third / 'face.fpk').write_bytes(b'new')
        next_rows = face_packs.inventory(roots, self.cache, duplicates=False)
        self.assertEqual(len(face_packs.active_roots(roots, {}, next_rows)), 3)
        self.assertEqual(len(face_packs.active_roots(roots, {'active_limit': 2}, next_rows)), 2)
        self.assertEqual(face_packs.active_roots(roots, {'active_packs': [str(self.pack_b)]}, next_rows), [str(self.pack_b.resolve())])
        face_packs.save_inventory(self.cache, next_rows)
        existing = asset_catalog.read_dict(self.cache)
        self.assertEqual(len(face_packs.available_roots(roots, existing)), 3)
        first_active = face_packs.active_roots(roots, {'active_limit': 1}, existing)
        added = self.root / 'library' / '000-new' / 'face' / 'real' / '44' / '#Win'
        added.mkdir(parents=True)
        (added / 'face.fpk').write_bytes(b'new earlier name')
        face_packs.save_inventory(self.cache, face_packs.inventory(roots, self.cache, duplicates=False))
        self.assertEqual(face_packs.active_roots(roots, {'active_limit': 1}, asset_catalog.read_dict(self.cache)), first_active)

    def test_corrupt_pack_and_quality_read_only(self):
        folder = self.pack_a / '10'
        before = (folder / '#Win/face.fpk').read_bytes()
        rows = face_packs.inventory([self.root / 'library'], self.cache)
        result = quality.report(list(rows.values()), visual=False)
        self.assertEqual(result['faces'], 2)
        self.assertEqual(result['counts']['ERROR'], 2)
        self.assertEqual((folder / '#Win/face.fpk').read_bytes(), before)
        (folder / '#Win/face.fpk').unlink()
        broken = face_packs.inventory([self.root / 'library'], self.cache)
        self.assertEqual(broken[asset_catalog.asset_key(folder)]['status'], 'error')

    def test_missing_texture_repair_never_overwrites(self):
        folder = self.pack_a / '10'
        source = self.pack_b / '10'
        (source / '#Win').mkdir(parents=True)
        (source / '#Win/face.fpk').write_bytes(b'same')
        texture = source / 'sourceimages/#windx11/hair.ftex'
        texture.parent.mkdir(parents=True)
        texture.write_bytes(b'validated source')
        issue = 'missing texture 10/hair.ftex'
        log = self.root / 'repair.jsonl'
        with patch.object(repair, 'inspect_face_folder', return_value={'issues':[issue]}), patch.object(repair.Ftex, 'read'):
            found = repair.candidates(folder, [self.pack_b], issue)
            self.assertEqual([path.resolve() for path in found], [texture.resolve()])
            target = repair.restore_missing(folder, [self.pack_b], issue, texture, log)
            self.assertEqual(target.read_bytes(), texture.read_bytes())
            with self.assertRaises(ValueError):
                repair.restore_missing(folder, [self.pack_b], issue, texture, log)
        self.assertEqual(target.read_bytes(), b'validated source')
        self.assertIn('restored', log.read_text(encoding='utf-8'))

    def test_proportions_and_beard_filter(self):
        points = np.ones((478, 3))
        points[454, :2], points[234, :2] = (10, 5), (0, 5)
        points[152, :2], points[10, :2] = (5, 10), (5, 0)
        result = quality.proportions(points)
        self.assertEqual(result['width_height'], 1.0)
        record = dict(key='a', id='10', path='a', models=['hair_high.fmdl'], types=['beard'], colour=[0, 0, 0], beard_colour=[160, 160, 160])
        self.assertTrue(asset_catalog.matches(record, '', 'beard', '', 'grey', {}))
        self.assertFalse(asset_catalog.matches(record, '', 'beard', '', 'dark', {}))


class SelectiveUpdates(unittest.TestCase):
    def test_comparison_and_protected_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'faceforge').mkdir()
            same = root / 'faceforge/editor.py'
            same.write_bytes(b'abc')
            changed = root / 'faceforge/updates.py'
            changed.write_bytes(b'different')
            digest = update_installer.checksum(same)
            result = update_installer.compare_files(root, {'faceforge/editor.py': digest, 'faceforge/updates.py': digest, 'faceforge/new.py': digest})
            self.assertEqual(result['unchanged'], ['faceforge/editor.py'])
            self.assertEqual(result['changed'], ['faceforge/updates.py'])
            self.assertEqual(result['added'], ['faceforge/new.py'])
            (root / 'faceforge/custom.py').write_bytes(b'user-owned')
            with self.assertRaises(update_installer.InstallerError):
                update_installer.compare_files(root, {'faceforge/custom.py': digest})
            for path in ('Faces/face.dds', 'faceforge/presets/a.json', 'assets/user.dds', 'settings.json', 'faceforge/../evil.py'):
                with self.subTest(path=path), self.assertRaises(update_installer.InstallerError):
                    update_installer.compare_files(root, {path: digest})



class PackDialogTests(unittest.TestCase):
    def test_ok_closes_after_operations_are_finished(self):
        from faceforge.pack_ui import PackDialog
        dialog = PackDialog.__new__(PackDialog)
        dialog.task = None
        dialog.close = Mock()
        dialog.accept()
        dialog.close.assert_called_once_with()

    def test_ok_does_not_close_while_operation_is_running(self):
        from faceforge.pack_ui import PackDialog
        dialog = PackDialog.__new__(PackDialog)
        dialog.task = 'import'
        dialog.close = Mock()
        dialog.accept()
        dialog.close.assert_not_called()
