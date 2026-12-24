"""Own hairstyle categories: every language names them, the filter and the asset browser use them."""
import unittest
from types import SimpleNamespace

from faceforge import asset_catalog as catalog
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


if __name__ == '__main__':
    unittest.main()
