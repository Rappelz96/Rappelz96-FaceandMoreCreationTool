import json
import re
import unittest
from pathlib import Path

from faceforge.texts import T

LANG = Path(__file__).resolve().parent.parent / 'lang'
TECHNICAL = {'layout_A', 'layout_B', 'layout_C', 'layout_D', 'perf_graph_ram', 'perf_gpu_usage', 'perf_usage'}


def placeholders(text):
    return sorted(re.findall(r'\{[^}]*\}|%[sd]', text))


class LanguageAuditTests(unittest.TestCase):
    def test_every_language_has_every_text_with_the_same_placeholders(self):
        for path in sorted(LANG.glob('*.json')):
            if path.stem in ('de', 'en'):
                continue
            data = json.loads(path.read_text(encoding='utf-8'))
            for key, value in T.items():
                if not isinstance(value, tuple):
                    continue
                self.assertIn(key, data, f'{path.stem}: {key} missing')
                self.assertEqual(placeholders(data[key]), placeholders(value[1]), f'{path.stem}: {key}')

    def test_no_user_text_left_in_english(self):
        for path in sorted(LANG.glob('*.json')):
            if path.stem in ('de', 'en'):
                continue
            data = json.loads(path.read_text(encoding='utf-8'))
            left = [k for k, v in T.items() if isinstance(v, tuple) and k not in TECHNICAL
                    and len(v[1]) > 14 and data.get(k) == v[1] and not k.startswith(('tool_', 'perf_'))]
            self.assertLessEqual(len(left), 3, f'{path.stem}: {left}')


if __name__ == '__main__':
    unittest.main()
