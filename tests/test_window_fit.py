import tkinter as tk
import unittest
from tkinter import ttk

from faceforge import ui_style


class WindowFitTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest('no display')
        self.addCleanup(self.root.destroy)

    def test_column_width_shrinks_only_on_small_screens(self):
        class Screen:
            def __init__(self, width):
                self.winfo_screenwidth = lambda: width
        self.assertEqual(ui_style.column_width(Screen(1920), 200), 200)
        self.assertEqual(ui_style.column_width(Screen(800), 200), 124)
        self.assertLess(ui_style.column_width(Screen(1280), 200), 200)

    def test_toolbar_buttons_move_to_a_second_line_when_narrow(self):
        row = ttk.Frame(self.root)
        row.pack(fill='x')
        ttk.Button(row, text='x' * 30).pack(side='left')
        tail = ttk.Frame(self.root)
        button = ttk.Button(tail, text='y' * 30)
        button.pack(side='right')
        ui_style.wrap_tail(row, tail)
        for width, second_line in ((900, False), (260, True), (900, False)):
            self.root.geometry(f'{width}x300')
            self.root.update()
            self.root.update()
            self.assertEqual(button.winfo_rooty() > row.winfo_children()[0].winfo_rooty() + 5, second_line, width)
            self.assertTrue(button.winfo_ismapped())

    def test_window_and_column_never_exceed_the_screen(self):
        window = tk.Toplevel(self.root)
        inner = ui_style.scroll_column(window, fill='both', expand=True)
        ttk.Frame(inner, width=300, height=5000).pack()
        ui_style.keep_on_screen(window)
        window.update()
        self.assertLessEqual(window.winfo_height(), window.winfo_screenheight() - 90)
        self.assertGreaterEqual(window.winfo_width(), 300)


if __name__ == '__main__':
    unittest.main()
