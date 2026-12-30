"""Language helpers: names, flags, the language picker and the lookup of translated texts.

Moved here from FaceForge.pyw in 0.60 without any change of behaviour.  The picker takes the current
window colour from `background()`, which FaceForge.pyw points at its theme colour."""
import json
import os
import tkinter as tk
from tkinter import ttk

from .texts import LANGS, LANG_DE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def background():
    return '#1e1e1e'


def lang_label(code):
    native = dict(LANGS).get(code, 'English')
    german = LANG_DE.get(code, 'Englisch')
    label = native if code == 'de' or native == german else f'{native} ({german})'
    return label


_FLAG_IMAGES = {}


class LanguagePicker(ttk.Frame):
    """Scrollable language picker with real flag images (emoji flags vary by font)."""

    def __init__(self, master, lang, on_select, width=30):
        super().__init__(master)
        self.lang = lang if lang in dict(LANGS) else 'de'
        self.on_select = on_select
        ttk.Style(self).configure('Language.TButton', anchor='w')
        self.button = ttk.Button(self, command=self.open, width=width,
                                 compound='left', style='Language.TButton')
        self.button.pack(fill='x')
        self.update_selection()
        self.popup = None

    def flag(self, code):
        if code not in _FLAG_IMAGES:
            path = os.path.join(ROOT, 'assets', 'flags', code + '.png')
            if os.path.exists(path):
                _FLAG_IMAGES[code] = tk.PhotoImage(master=self, file=path)
            else:
                from . import flag_images
                _FLAG_IMAGES[code] = tk.PhotoImage(master=self, data=flag_images.data(code))
        return _FLAG_IMAGES[code]

    def update_selection(self):
        self.button.configure(text=lang_label(self.lang), image=self.flag(self.lang))

    def open(self):
        if self.popup and self.popup.winfo_exists():
            self.popup.destroy()
            self.popup = None
            return
        win = tk.Toplevel(self)
        self.popup = win
        win.title('Sprache / Language')
        win.configure(bg=background())
        win.transient(self.winfo_toplevel())
        shell = ttk.Frame(win, padding=4)
        shell.pack(fill='both', expand=True)
        canvas = tk.Canvas(shell, bg=background(), highlightthickness=0, borderwidth=0)
        scroll = ttk.Scrollbar(shell, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        rows = ttk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=rows, anchor='nw')
        rows.bind('<Configure>', lambda _e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(window_id, width=e.width))

        def wheel(event):
            canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
            return 'break'

        def choose(code):
            self.lang = code
            self.update_selection()
            win.destroy()
            self.popup = None
            self.on_select(code)

        for code, _name in LANGS:
            row_button = ttk.Button(rows, text=lang_label(code), image=self.flag(code), compound='left',
                                    style='Language.TButton', command=lambda c=code: choose(c))
            row_button.pack(fill='x', padx=2, pady=1)
            row_button.bind('<MouseWheel>', wheel)
        canvas.bind('<MouseWheel>', wheel)
        rows.bind('<MouseWheel>', wheel)

        win.update_idletasks()
        width = max(290, self.winfo_width())
        height = min(390, max(240, win.winfo_screenheight() - 100))
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        if y + height > win.winfo_screenheight():
            y = max(0, self.winfo_rooty() - height)
        win.geometry(f'{width}x{height}+{x}+{y}')
        win.bind('<Escape>', lambda _e: win.destroy())
        win.grab_set()
        win.focus_set()


_LANG_CACHE = {}


def lang_text(lang, key, table, prefix=''):
    """Text of key in lang: German and English from the table, other languages
    from lang\\<code>.json (English where a text is missing)."""
    if lang == 'de':
        return table[key][0]
    if lang != 'en':
        if lang not in _LANG_CACHE:
            try:
                with open(os.path.join(ROOT, 'lang', lang + '.json'), encoding='utf-8') as stream:
                    _LANG_CACHE[lang] = json.load(stream)
            except (OSError, ValueError):
                _LANG_CACHE[lang] = {}
        s = _LANG_CACHE[lang].get(prefix + key)
        if s:
            return s
    return table[key][1]
