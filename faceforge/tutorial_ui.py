"""Tutorial window: shows the tutorial of the interface language (English when there is none)."""
import tkinter as tk
from tkinter import ttk

from . import tutorial


class TutorialWindow:
    def __init__(self, parent, translate, lang, background='#101a2b', foreground='#edf4ff', accent='#55aaff',
                 panel='#1b2b42', folder=tutorial.FOLDER):
        self.win = tk.Toplevel(parent)
        self.win.title(translate('tut_title'))
        self.win.geometry('820x680')
        self.win.configure(bg=background)
        path = tutorial.tutorial_path(lang, folder)
        frame = ttk.Frame(self.win)
        frame.pack(fill='both', expand=True)
        self.text = tk.Text(frame, wrap='word', bg=background, fg=foreground, relief='flat', padx=18, pady=12,
                            font=('Segoe UI', 11), spacing1=2, spacing3=2, highlightthickness=0)
        bar = ttk.Scrollbar(frame, orient='vertical', command=self.text.yview)
        self.text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.text.pack(side='left', fill='both', expand=True)
        t = self.text
        t.tag_configure('h1', font=('Segoe UI', 18, 'bold'), foreground=accent, spacing3=8)
        t.tag_configure('h2', font=('Segoe UI', 14, 'bold'), foreground=accent, spacing1=14, spacing3=4)
        t.tag_configure('quote', background=panel, lmargin1=14, lmargin2=14, rmargin=8, spacing1=4, spacing3=4)
        t.tag_configure('item', lmargin1=18, lmargin2=34)
        t.tag_configure('row', lmargin1=10, lmargin2=10, background=panel)
        t.tag_configure('bold', font=('Segoe UI', 11, 'bold'))
        t.tag_configure('code', font=('Consolas', 10), foreground=accent)
        if path is None:
            t.insert('end', translate('tut_missing'))
        else:
            for kind, content in tutorial.parse(path.read_text(encoding='utf-8')):
                if kind == 'blank':
                    continue
                if kind == 'rule':
                    t.insert('end', '\n')
                    continue
                for piece, style in tutorial.inline_spans(content):
                    t.insert('end', piece, tuple(x for x in (kind if kind != 'text' else '', style) if x))
                t.insert('end', '\n')
        t.configure(state='disabled')
