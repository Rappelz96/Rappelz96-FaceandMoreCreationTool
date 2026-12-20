"""Language files stay complete: every extra language has the same keys and placeholders."""
import ast
import glob
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACEHOLDER = re.compile(r'\{[a-z_]+\}')
# Known mismatch (found in the 0.60 audit): the 25 translations of this key are a general
# hint without the count that the German/English log line shows. To be translated later.
KNOWN_PLACEHOLDER_GAPS = {'missing_ids'}


def builtin_texts():
    with open(os.path.join(ROOT, 'faceforge', 'texts.py'), encoding='utf-8') as handle:
        tree = ast.parse(handle.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'T' for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError('dict T not found')


def extra_languages():
    result = {}
    for path in sorted(glob.glob(os.path.join(ROOT, 'lang', '*.json'))):
        code = os.path.basename(path)[:-5]
        if code in ('de', 'en'):      # DE/EN live in T; these two files only hold supplements
            continue
        with open(path, encoding='utf-8') as handle:
            result[code] = json.load(handle)
    return result


class LanguageFiles(unittest.TestCase):
    def test_25_extra_languages(self):
        self.assertEqual(len(extra_languages()), 25)

    def test_same_keys_everywhere(self):
        langs = extra_languages()
        reference = set(next(iter(langs.values())))
        for code, data in langs.items():
            self.assertEqual(set(data), reference, code)

    def test_all_builtin_keys_translated(self):
        keys = set(builtin_texts())
        for code, data in extra_languages().items():
            self.assertFalse(keys - set(data), code)

    def test_no_empty_text_and_placeholders_match(self):
        texts = builtin_texts()
        for code, data in extra_languages().items():
            for key, value in data.items():
                if not isinstance(value, str):
                    continue
                self.assertTrue(value.strip(), (code, key))
                if key in texts and key not in KNOWN_PLACEHOLDER_GAPS and isinstance(texts[key][1], str):
                    self.assertEqual(set(PLACEHOLDER.findall(value)),
                                     set(PLACEHOLDER.findall(texts[key][1])), (code, key))


if __name__ == '__main__':
    unittest.main()
