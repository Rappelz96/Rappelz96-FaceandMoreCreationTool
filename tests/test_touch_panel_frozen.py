import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# git blob id of faceforge/touch_panel.py in v0.51.0. The updaters of 0.50.0 to
# 0.51.0 refuse an update when this file differs, so it must never change.
V051_BLOB = '37c57632121bb2d2868ce0a65d8718137fbbdb61'


class TouchPanelFrozenTest(unittest.TestCase):
    def test_touch_panel_matches_v051(self):
        data = (ROOT / 'faceforge' / 'touch_panel.py').read_bytes().replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
        self.assertEqual(blob, V051_BLOB, 'put additions into faceforge/touch_panel_tone.py instead')

    def test_workspace_uses_extended_panel(self):
        text = (ROOT / 'faceforge' / 'workspace.py').read_text(encoding='utf-8')
        self.assertIn('from .touch_panel_tone import TouchPanel', text)


if __name__ == '__main__':
    unittest.main()
