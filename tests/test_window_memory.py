import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from faceforge import local_cache, window_memory

SCREEN, BOX = (1920, 1080), (0, 0, 1920, 1080)


class WindowMemoryTests(unittest.TestCase):
    def test_stored_place_never_hides_anything(self):
        restored = window_memory.restored
        self.assertEqual(restored('900x700+100+50', (600, 400), SCREEN, BOX), '900x700+100+50')
        self.assertEqual(restored('300x200+100+50', (600, 400), SCREEN, BOX), '600x400+100+50')   # content grew
        self.assertEqual(restored('2500x2000+0+0', (600, 400), SCREEN, BOX), '1880x990+0+0')      # smaller screen now
        self.assertEqual(restored('600x400+3000+2000', (600, 400), SCREEN, BOX), '600x400+1320+640')  # monitor gone
        self.assertEqual(restored('600x400+-1500+10', (600, 400), SCREEN, (-1920, 0, 3840, 1080)), '600x400+-1500+10')
        self.assertEqual(restored('900x700+100+50', (600, 400), SCREEN, BOX, size=False), '+100+50')
        self.assertIsNone(restored('nonsense', (600, 400), SCREEN, BOX))
        self.assertIsNone(restored(None, (600, 400), SCREEN, BOX))

    def test_window_comes_back_where_it_was_left(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest('no display')
        self.addCleanup(root.destroy)

        def opened():
            window = tk.Toplevel(root)
            ttk.Frame(window, width=300, height=200).pack()
            window_memory.remember(window, 'test')
            for _ in range(3):
                root.after(30)
                root.update()
            return window

        with tempfile.TemporaryDirectory() as tmp, patch.object(local_cache, 'FOLDER', Path(tmp)):
            window = opened()
            window.geometry('420x300+120+90')
            root.update()
            window.destroy()
            again = opened()
            self.assertEqual(again.geometry(), '420x300+120+90')


if __name__ == '__main__':
    unittest.main()
