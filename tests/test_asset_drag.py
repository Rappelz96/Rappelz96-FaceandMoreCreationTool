"""Dragging a tile of the asset browser onto a target uses that asset."""
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from faceforge.asset_browser import AssetBrowser


class AssetDragTest(unittest.TestCase):
    def test_only_a_drag_onto_a_target_uses_the_asset(self):
        browser = AssetBrowser.__new__(AssetBrowser)
        browser.status, browser.frame = MagicMock(), MagicMock()
        browser.select, browser.use = MagicMock(), MagicMock()
        target = object()
        browser.drop_targets = lambda: [target]
        event = SimpleNamespace(widget=MagicMock(), x_root=0, y_root=0)
        for drag, under, used in (((dict(id='1'), 0, 0, False), target, 0),
                                  ((dict(id='1'), 0, 0, True), object(), 0),
                                  ((dict(id='1'), 0, 0, True), target, 1)):
            browser.use.reset_mock()
            browser.drag = drag
            browser.frame.winfo_containing.return_value = under
            browser.drag_end(event)
            self.assertEqual(browser.use.call_count, used)


if __name__ == '__main__':
    unittest.main()
