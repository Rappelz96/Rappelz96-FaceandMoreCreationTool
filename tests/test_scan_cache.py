import os
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

from faceforge import asset_catalog, face_packs
from faceforge.pack_ui import PackDialog


def make_face(root, name, data=b'face'):
    folder = root / name
    (folder / '#Win').mkdir(parents=True)
    (folder / 'sourceimages/#windx11').mkdir(parents=True)
    (folder / '#Win/face.fpk').write_bytes(data)
    for texture in ('b.ftex', 'A.ftex'):
        (folder / 'sourceimages/#windx11' / texture).write_bytes(data)
    return folder


class ScanCacheTests(unittest.TestCase):
    def test_a_hair_that_cannot_be_classified_is_not_read_again_until_its_files_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, cache = Path(tmp) / 'faces', Path(tmp) / 'cache'
            folder = make_face(root, '1')
            read = []

            def inspect(face, roots, files, ref_uv):
                read.append(face.name)
                return dict(models=['hair_high.fmdl'], compatible=False, hair_checked=True, issues=[], files=files,
                            hair_key='', external=False, refs=[], deps=[], types=[], colour=None)

            with patch.object(asset_catalog, 'inspect', inspect), patch.object(asset_catalog, 'read_dict',
                    lambda path, real=asset_catalog.read_dict: {'ref_uv': [1]} if path == Path(asset_catalog.INDEX) else real(path)):
                asset_catalog.scan([root], cache)
                asset_catalog.scan([root], cache)
                self.assertEqual(read, ['1'])
                (folder / '#Win/face.fpk').write_bytes(b'changed face')
                asset_catalog.scan([root], cache)
                self.assertEqual(read, ['1', '1'])

    def test_signature_lists_names_sizes_and_times_in_a_stable_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = make_face(Path(tmp), '1')
            expected = [[str(p.relative_to(folder)), p.stat().st_size, p.stat().st_mtime_ns]
                        for d in (folder / '#Win', folder / 'sourceimages/#windx11')
                        for p in sorted(d.iterdir())]
            self.assertEqual(asset_catalog.signature(folder), expected)
            self.assertEqual(asset_catalog.signature(Path(tmp) / 'missing'), [])

    def test_check_without_hashing_keeps_known_duplicates_and_sees_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, cache = Path(tmp) / 'pack', Path(tmp) / 'packs.json'
            make_face(root, '1')
            second = make_face(root, '2')
            face_packs.save_inventory(cache, face_packs.inventory([root], cache, True))
            later = face_packs.inventory([root], cache, None)
            self.assertTrue(all(row['duplicate'] for row in later.values()))
            self.assertFalse(any(row['duplicate'] for row in face_packs.inventory([root], cache, False).values()))
            (second / '#Win/face.fpk').write_bytes(b'changed face')
            changed = face_packs.inventory([root], cache, None)
            self.assertFalse(any(row['duplicate'] for row in changed.values()))

    def test_pack_window_shows_the_stored_list_and_scans_only_when_outdated(self):
        try:
            window = tk.Tk()
        except tk.TclError:
            self.skipTest('no display')
        window.withdraw()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / 'pack'
                make_face(root, '1')
                preferences = Path(tmp) / 'asset-library.json'
                cache = preferences.with_name('face-packs.json')
                face_packs.save_inventory(cache, face_packs.inventory([root], cache, True))
                browser = SimpleNamespace(
                    t=lambda key, **_: key, app=SimpleNamespace(cfg={}, persist_options=lambda: None),
                    preferences=preferences, frame=window, records={}, checked=None,
                    pack_state=asset_catalog.read_dict(cache), roots=lambda: (str(root),),
                    filter_changed=lambda: None)

                def finish(dialog):
                    end = time.monotonic() + 20
                    while dialog.task and time.monotonic() < end:
                        window.update()
                        time.sleep(.02)

                dialog = PackDialog(browser)
                self.assertEqual(len(dialog.rows), 1)      # visible before the check ends
                self.assertEqual(dialog.task, 'inventory')  # nothing checked yet in this run
                finish(dialog)
                dialog.close()
                again = PackDialog(browser)
                self.assertIsNone(again.task)               # fresh: no new scan
                self.assertEqual(len(again.rows), 1)
                again.check()                               # manual request
                self.assertEqual(again.task, 'inventory')
                finish(again)
                again.close()
        finally:
            window.destroy()


if __name__ == '__main__':
    unittest.main()
