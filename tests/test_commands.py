import json
from pathlib import Path
from unittest import TestCase

from faceforge import commands

ROOT = Path(__file__).resolve().parents[1]
OTHERS = sorted(p for p in (ROOT / 'lang').glob('*.json') if p.stem not in ('de', 'en'))


class CommandTests(TestCase):
    def test_every_listed_phrase_finds_its_command_in_every_language(self):
        for path in OTHERS:
            texts = json.loads(path.read_text(encoding='utf-8'))
            for name in commands.COMMANDS:
                for phrase in texts['tp_cmd_' + name].split('|'):
                    self.assertEqual(commands.match(phrase, texts.__getitem__), name, (path.stem, phrase))

    def test_sentences_and_unknown_text(self):
        table = {'tp_cmd_' + n: '' for n in commands.COMMANDS}
        table.update(tp_cmd_hair_off='Haare weg', tp_cmd_goatee='Kinnbart', tp_cmd_goatee_off='Kinnbart weg')
        self.assertEqual(commands.match('Mache die Haare weg!', table.__getitem__), 'hair_off')
        self.assertEqual(commands.match('setze einen Kinnbart', table.__getitem__), 'goatee')
        self.assertEqual(commands.match('Kinnbart bitte weg', table.__getitem__), 'goatee_off')
        self.assertIsNone(commands.match('mach ihn schoener', table.__getitem__))

    def test_goatee_sits_between_mouth_and_chin(self):
        dabs = commands.goatee({'mouth': [0.5, 0.6], 'chin': [0.5, 0.7]}, 1024)
        self.assertTrue(all(0.6 < d['v'] < 0.72 and abs(d['u'] - 0.5) < 0.05 for d in dabs))
