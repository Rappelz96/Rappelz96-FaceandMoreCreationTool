"""Own hairstyle categories: every language names them, the filter and the asset browser use them."""
import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from threading import Event
from queue import SimpleQueue
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from faceforge import asset_catalog as catalog, hair, hair_editor, hair_suggest, hairmatch
from faceforge.asset_browser import HAIR_TYPES, STYLE_TYPES, AssetBrowser
from faceforge.language import lang_text
from faceforge.texts import T

LANGS = 'de en bg cs da el es et fi fr hr hu it lt lv nl no pl pt ro ru sk sl sr sv tr uk'.split()


class HairCategoryTest(unittest.TestCase):
    def test_labels_are_unique_in_every_language(self):
        keys = ['ab_beard' if k == 'beard' else 'hair_cat_' + k for k in HAIR_TYPES] + ['hair_cat_none']
        for lang in LANGS:
            labels = [lang_text(lang, key, T).casefold() for key in keys]
            self.assertEqual(len(labels), len(set(labels)), lang)

    def test_filter_uses_the_assigned_category(self):
        record = dict(key='k', id='7', path='x', models=['hair_high.fmdl'], types=['short'], colour=None)
        state = {'k': {'category': 'mullet'}}
        self.assertIn('mullet', STYLE_TYPES)
        self.assertTrue(catalog.matches(record, '', 'hair', 'mullet', '', state))
        self.assertTrue(catalog.matches(record, '', 'hair', 'short', '', state))
        self.assertFalse(catalog.matches(record, '', 'hair', 'fade', '', state))

    def test_asset_browser_stores_the_key_of_a_typed_label(self):
        saved = []
        browser = SimpleNamespace(t=lambda key: lang_text('de', key, T), tag=SimpleNamespace(get=lambda: ' wellen '),
                                  record_preference=lambda values: saved.append(values), filter_changed=None)
        AssetBrowser.save_category(browser)
        browser.tag = SimpleNamespace(get=lambda: 'Meine Gruppe')
        AssetBrowser.save_category(browser)
        self.assertEqual(saved, [{'category': 'wavy'}, {'category': 'Meine Gruppe'}])

    def test_every_head_has_exactly_one_length(self):
        def head(**features):
            return {'features': dict(top=0.4, side=0.15, tail=0.0, **features)}
        heads = {'cards_on_top': head(drop=0.3, low=0.0), 'beard_only_low': head(drop=0.8, low=0.8),
                 'over_the_ears': head(drop=0.85, low=2.0), 'to_the_neck': head(drop=1.1, low=9.0),
                 'old_index': head()}
        groups = hairmatch.catalog({'heads': heads})
        found = {k: sorted(item['id'] for item in groups.get(k, [])) for k in ('short', 'medium', 'long')}
        self.assertEqual(found, {'short': ['beard_only_low', 'cards_on_top', 'old_index'],
                                 'medium': ['over_the_ears'], 'long': ['to_the_neck']})

    def test_old_index_gets_the_length_numbers_without_a_full_measurement(self):
        with tempfile.TemporaryDirectory() as folder:
            head = os.path.join(folder, 'faces', '7')
            os.makedirs(os.path.join(head, '#Win'))
            open(os.path.join(head, '#Win', 'face.fpk'), 'wb').close()
            index = os.path.join(folder, 'index.json')
            old = dict(version=hairmatch.INDEX_VERSION, ref_uv={'top': [0, 0]},
                       heads={os.path.normpath(head): dict(key=hairmatch._key(head), features={'tail': 0.0})})
            with open(index, 'w', encoding='utf-8') as handle:
                json.dump(old, handle)
            with mock.patch.object(hairmatch, 'hang_features', return_value=dict(drop=1.0, low=3.0, off=0.1)), \
                    mock.patch.object(hairmatch, 'donor_features', side_effect=AssertionError('full measurement')):
                built = hairmatch.build_index([os.path.join(folder, 'faces')], folder, index_path=index)
        self.assertEqual(built['heads'][os.path.normpath(head)]['features'], dict(tail=0.0, drop=1.0, low=3.0, off=0.1))

    def test_buzz_cut_is_hair_that_lies_close_to_the_skin(self):
        self.assertTrue(hairmatch.is_buzz(dict(top=0.4, side=0.1, off=0.03)))
        self.assertFalse(hairmatch.is_buzz(dict(top=0.4, side=0.1, off=0.12)))

    def test_length_numbers_of_a_mesh(self):
        points = np.array([[0.0, 0.0, -0.1], [0.0, -0.2, -0.1], [0.02, -0.2, -0.1]])
        mesh = SimpleNamespace(positions=lambda: points, triangles=np.array([[0, 1, 2]]))
        landmarks = {'top': np.array([0, 0, 0.0]), 'left': np.array([-0.08, 0, 0.0]), 'right': np.array([0.08, 0, 0.0])}
        drop, low, off = hairmatch._hang(SimpleNamespace(meshes=[mesh]), [0], points.copy(), landmarks, 0.2)
        self.assertAlmostEqual(drop, 1.0, delta=0.05)
        self.assertGreater(low, 0)
        self.assertEqual(off, 0.0)                       # every hair point lies on the skin
        self.assertEqual(hairmatch._hang(SimpleNamespace(meshes=[]), [], points, landmarks, 0.2), (0.0, 0.0, 0.0))

    def test_only_a_bulging_scalp_counts_as_hair_shaped(self):
        def model(scale):
            turn, height = np.meshgrid(np.linspace(0, 2 * np.pi, 40), np.linspace(-1.4, 1.4, 30))
            points = 0.09 * np.stack([np.cos(height) * np.sin(turn), np.sin(height), np.cos(height) * np.cos(turn)], -1)
            uv = np.stack([turn / 7, (height + 1.5) / 3], -1)
            mesh = SimpleNamespace(positions=lambda: points.reshape(-1, 3) * scale, uvs=lambda _i: uv.reshape(-1, 2))
            return SimpleNamespace(meshes=[mesh], material_of=lambda _i: dict(name=hair.SKIN))
        face, donor = model(1.0), model(1.0)
        self.assertLess(hair.scalp_excess(face, model(1.0), face, donor), 0.005)
        self.assertGreater(hair.scalp_excess(face, model(1.6), face, donor), hair.SHELL_EXCESS)

    def test_a_suggested_style_yields_to_the_own_choice(self):
        donor = next(d for d, style in hair_suggest.SUGGESTED.items() if style == 'fade')
        record = dict(key='k', id=donor, path=donor, types=['short'], models=['hair_high.fmdl'])
        self.assertTrue(catalog.matches(record, '', 'hair', 'fade', '', {}))
        self.assertTrue(catalog.matches(record, '', 'hair', 'fade', '', {'k': dict(favorite=True)}))
        for own in ('', 'mullet'):
            self.assertFalse(catalog.matches(record, '', 'hair', 'fade', '', {'k': dict(category=own)}))
        self.assertTrue(set(hair_suggest.SUGGESTED.values()) <= set(STYLE_TYPES))

    def test_an_unchanged_pack_check_leaves_the_list_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            redraws = []
            browser = AssetBrowser.__new__(AssetBrowser)
            browser.__dict__.update(
                stop=Event(), events=SimpleQueue(), seen_packs=None, notified_packs={}, pack_dialog=None,
                preferences=Path(folder) / 'asset-library.json', filter_changed=lambda: redraws.append(1),
                frame=SimpleNamespace(after=lambda *_: None))
            row = dict(path=folder, pack=folder, files=[], status='imported', available=True)
            for rows in (dict(a=row), dict(a=dict(row)), dict(a=dict(row, status='error'))):
                browser.events.put(('discovered', (rows, dict(notify=False, auto_import=False))))
                browser.poll()
            self.assertEqual(len(redraws), 2)

    def test_background_work_fills_the_footer_without_blocking(self):
        loader = importlib.machinery.SourceFileLoader('faceforge_app', str(Path(__file__).parents[1] / 'FaceForge.pyw'))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        app = module.App.__new__(module.App)
        app.background, app.timed_tasks, app._progress_spinning, app._outcome = {}, {}, False, None
        app.progress, app.status_lbl = mock.MagicMock(), mock.MagicMock()
        app.run_started, app.export_page, app.activity_percent = None, None, {}
        app.t = lambda key: key
        app.background_progress('library', 'reading', 5, 20)
        app.progress.configure.assert_called_with(mode='determinate', maximum=1000, value=250)
        app.status_lbl.configure.assert_called_with(text='reading 5/20')
        self.assertFalse(app.timed_tasks)
        app.background_done('library')
        app.status_lbl.configure.assert_called_with(text='idle')

    def test_hair_editor_offers_only_what_exists_and_follows_the_rules(self):
        records = [dict(key=k, id=k, types=types) for k, types in (
            ('a', ['buzz']), ('b', ['long', 'ponytail_bun', 'high_volume']), ('c', ['short']), ('d', ['bald']))]
        choices, offered = hair_editor.options(records, {}, dict(length='bald', volume='high_volume'))
        self.assertEqual(choices, dict(length='bald'))
        self.assertEqual({f for f, v in offered.items() if v}, {'length'})
        choices, offered = hair_editor.options(records, {}, dict(tied='ponytail_bun'))
        self.assertEqual(offered['volume'], ('high_volume',))
        self.assertIn('buzz', offered['length'])                        # choosing it releases the tied choice
        self.assertEqual(hair_editor.options(records, {}, dict(length='buzz'))[1]['tied'], ())
        self.assertEqual(hair_editor.options(records, {'c': dict(category='curly')}, {})[1]['texture'], ('curly',))


if __name__ == '__main__':
    unittest.main()
