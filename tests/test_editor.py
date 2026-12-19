import importlib.machinery
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from faceforge.editor import History, ProfileStore, write_json
from faceforge.editor_preview import compose, viewport
from tools.touchup import adjust, edited_texture, install_files, texture_args, touch_up


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.before = Image.new('RGB', (12, 12), 'red')
        self.after = Image.new('RGB', (12, 12), 'blue')

    def test_comparison_off_side_and_split(self):
        expected = {'off': ((0, 0, 255), (0, 0, 255)),
                    'side': ((255, 0, 0), (0, 0, 255)),
                    'split': ((255, 0, 0), (0, 0, 255))}
        for mode, colours in expected.items():
            with self.subTest(mode=mode):
                output = compose(self.before, self.after, (48, 24), mode, 2, (0, 0), .5, 'black')
                self.assertEqual((output.getpixel((15, 12)), output.getpixel((30, 12))), colours)
        output = compose(self.before, self.after, (48, 24), 'split', 2, (0, 0), .65, 'black')
        self.assertEqual(output.getpixel((30, 12)), (255, 0, 0))
        self.assertEqual(self.before.getpixel((0, 0)), (255, 0, 0))

    def test_fit_native_zoom_and_pan(self):
        self.assertEqual(viewport((100, 50), (330, 100)), (2, 65, 0))
        self.assertEqual(viewport((100, 50), (330, 100), 1), (1, 115, 25))
        self.assertEqual(viewport((100, 50), (330, 100), 3, (5, -4)), (3, 30, -37))
        output = compose(self.before, self.after, (48, 24), 'side', 1, (4, 0), .5, 'black')
        self.assertEqual(output.getpixel((9, 12)), (0, 0, 0))
        self.assertEqual(output.getpixel((33, 12)), (0, 0, 0))
        self.assertEqual(output.getpixel((10, 12)), (255, 0, 0))
        self.assertEqual(output.getpixel((34, 12)), (0, 0, 255))


class HistoryTests(unittest.TestCase):
    def test_multiple_steps_redo_and_branch(self):
        history = History(0, limit=3)
        for value in (1, 2, 2, 3, 4):
            history.record(value)
        self.assertEqual([history.undo() for _ in range(4)], [3, 2, 1, 1])
        self.assertEqual(history.redo(), 2)
        self.assertEqual(history.redo(), 3)
        history.record(0)
        self.assertEqual(history.redo(), 0)
        self.assertEqual(history.undo(), 3)


class ColourTests(unittest.TestCase):
    def setUp(self):
        self.image = np.full((7, 7, 4), (90, 130, 170, 140), dtype=np.uint8)
        self.image[3, 3] = [135, 100, 65, 32]

    def test_independent_controls_preserve_alpha_and_input(self):
        original = self.image.copy()
        np.testing.assert_array_equal(adjust(self.image), original)
        for parameter, value in (('bright', 30), ('contrast', 40), ('warm', 5),
                                 ('sharp', 50), ('sat', -100), ('hue', 85)):
            with self.subTest(parameter=parameter):
                result = adjust(self.image, **{parameter: value})
                self.assertFalse(np.array_equal(result[..., :3], original[..., :3]))
                np.testing.assert_array_equal(result[..., 3], original[..., 3])
        np.testing.assert_array_equal(self.image, original)

    def test_legacy_hair_and_retouch(self):
        args = texture_args('hair_parts_bsm', {'hair_sat': 30, 'skin_contrast': 90})
        self.assertEqual(args, (0, 0, 30))
        stroke = {'mode': 'hair_erase', 'texture': 'hair_parts_bsm', 'u': .5,
                  'v': .5, 'r': 3, 'strength': .8}
        result = edited_texture(self.image, 'hair_parts_bsm', args, {'hair_retouch': [stroke]})
        self.assertLess(result[3, 3, 3], self.image[3, 3, 3])


class RetouchTests(unittest.TestCase):
    def test_isolated_preview_reaches_face_loading(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'retouch.py'
        with TemporaryDirectory() as working:
            draft = Path(working) / 'draft.json'
            write_json(draft, {'values': {}, 'strokes': {'retouch': [], 'hair_retouch': []}})
            result = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(script),
                                     '--out', working, '--id', '123', '--map', '--editor', str(draft)],
                                    cwd=working, capture_output=True, text=True, timeout=30)
        self.assertIn('FileNotFoundError', result.stderr)
        self.assertIn('face.fpk', result.stderr)


class PersistenceTests(unittest.TestCase):
    def test_profile_lifecycle_with_missing_optional_fields(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'profiles.json'
            store = ProfileStore(path)
            self.assertEqual(store.read(), {})
            store.change('Abend', values={'skin_hue': 20, 'nose_width_mm': 1})
            store.change('Stadion', old='Abend')
            values = ProfileStore(path).read()['Stadion']
            self.assertEqual((values['skin_hue'], values['nose_width_mm'], values['hair_sat']), (20, 1, 0))
            with self.assertRaises(ValueError):
                store.change('Stadion', values={})
            store.change(None, old='Stadion')
            self.assertEqual(store.read(), {})

    def test_invalid_profiles_are_rejected_without_overwrite(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'profiles.json'
            store = ProfileStore(path)
            for data in ({'version': 2, 'profiles': {}},
                         {'version': 1, 'profiles': {'x': {'skin_hue': 181}}},
                         {'version': 1, 'profiles': {'x': {'skin_sharp': True}}},
                         {'version': 1, 'profiles': {'x': {'skin_sat': '10'}}}):
                with self.subTest(data=data):
                    write_json(path, data)
                    old = path.read_bytes()
                    with self.assertRaises(ValueError):
                        store.change('new', values={})
                    self.assertEqual(path.read_bytes(), old)
            path.write_text('{broken', encoding='utf-8')
            with self.assertRaises(ValueError):
                store.read()

    def test_json_serialization_failure_preserves_existing_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'data.json'
            write_json(path, {'value': 1})
            with self.assertRaises(ValueError):
                write_json(path, {'value': float('nan')})
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'value': 1})
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_unchanged_files_restore_original_bytes_and_metadata(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            pid = '123'
            original = root / '_original' / pid
            original.mkdir(parents=True)
            face = root / pid
            model = face / '#Win' / 'face.fpk'
            model.parent.mkdir(parents=True)
            texture = face / 'sourceimages/#windx11/face_bsm_alp.ftex'
            texture.parent.mkdir(parents=True)
            for target in (model, texture):
                (original / target.name).write_bytes(b'original')
                target.write_bytes(b'edited')
            info = root / f'{pid}_info.json'
            write_json(info, {'legacy': 'value', 'retouch': [{'mode': 'erase'}]})
            with patch('tools.touchup.adjusted_head'):
                touch_up(root, pid, retouch={'retouch': [], 'hair_retouch': []})
            for target in (model, texture):
                self.assertEqual(target.read_bytes(), b'original')
                self.assertEqual((original / target.name).read_bytes(), b'original')
            data = json.loads(info.read_text(encoding='utf-8'))
            self.assertEqual(data['legacy'], 'value')
            self.assertEqual(data['retouch'], [])

    def test_recover_previous_files_if_install_fails(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            old, staged = root / 'face', root / 'stage'
            old.write_bytes(b'old')
            staged.write_bytes(b'new')
            with self.assertRaises(FileNotFoundError):
                install_files([(old, staged), (root / 'other', root / 'missing')], root)
            self.assertEqual(old.read_bytes(), b'old')


class TranslationTests(unittest.TestCase):
    def test_all_supported_languages_have_editor_keys(self):
        root = Path(__file__).resolve().parents[1]
        loader = importlib.machinery.SourceFileLoader('desktop', str(root / 'FaceForge.pyw'))
        app = importlib.util.module_from_spec(importlib.util.spec_from_loader('desktop', loader))
        loader.exec_module(app)
        self.assertEqual(len(app.LANGS), 27)
        keys = [key for key in app.T if key.startswith('ed_')]
        keys += ['skin_contrast', 'skin_sat', 'skin_hue', 'skin_sharp']
        self.assertEqual(len(keys), 18)
        for code, _ in app.LANGS:
            if code not in ('de', 'en'):
                translations = json.loads((root / 'lang' / f'{code}.json').read_text(encoding='utf-8'))
                self.assertTrue(all(translations.get(key) for key in keys), code)


if __name__ == '__main__':
    unittest.main()
