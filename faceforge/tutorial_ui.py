"""Tutorial window: shows the tutorial of the interface language (English when there is none)."""
import re
import tkinter as tk
from tkinter import ttk

from . import tutorial


# guided tour: (page of the program, number of the tutorial chapter that explains it)
TOUR = (('home', 2), ('editor', 3), ('workspace', 5), ('assets', 9), ('export', 10), ('settings', 11))


class TutorialWindow:
    def __init__(self, parent, translate, lang, background='#101a2b', foreground='#edf4ff', accent='#55aaff',
                 panel='#1b2b42', folder=tutorial.FOLDER, goto=None):
        """goto(page): shows a page of the program; with it the window offers the guided tour."""
        self.t, self.goto, self.step, self.chapters = translate, goto, -1, {}
        self.win = tk.Toplevel(parent)
        self.win.title(translate('tut_title'))
        from .ui_style import fit_geometry
        fit_geometry(self.win, 820, 680)
        self.win.configure(bg=background)
        path = tutorial.tutorial_path(lang, folder)
        self.bar = ttk.Frame(self.win, padding=(8, 6))
        if goto is not None:
            self.bar.pack(fill='x')
            self.start = ttk.Button(self.bar, text=translate('tut_tour'), style='Accent.TButton', command=self.begin)
            self.start.pack(side='left')
            self.label = ttk.Label(self.bar, text='')
            self.previous = ttk.Button(self.bar, text='\u25c0 ' + translate('tut_tour_prev'), command=lambda: self.move(-1))
            self.next = ttk.Button(self.bar, text=translate('tut_tour_next') + ' \u25b6', command=lambda: self.move(1))
            self.end = ttk.Button(self.bar, text=translate('tut_tour_end'), command=self.finish)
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
        t.tag_configure('tour', background=panel, foreground=accent)
        if path is None:
            t.insert('end', translate('tut_missing'))
        else:
            for kind, content in tutorial.parse(path.read_text(encoding='utf-8')):
                if kind == 'blank':
                    continue
                if kind == 'rule':
                    t.insert('end', '\n')
                    continue
                if kind == 'h2':
                    match = re.match(r'\s*(\d+)\.', content)
                    if match:
                        self.chapters[int(match.group(1))] = t.index('end-1c linestart')
                for piece, style in tutorial.inline_spans(content):
                    t.insert('end', piece, tuple(x for x in (kind if kind != 'text' else '', style) if x))
                t.insert('end', '\n')
        t.configure(state='disabled')
        from .window_memory import remember
        remember(self.win, 'tutorial')

    # ------------------------------------------------------------------ guided tour
    def begin(self):
        """Walk through the pages of the program: each step opens the page and shows its chapter of this tutorial."""
        self.step = 0
        self.win.keep_memory = True                     # the tour sizes the window itself: not the user's choice
        self.start.pack_forget()
        for widget, side in ((self.previous, 'left'), (self.label, 'left'), (self.next, 'left'), (self.end, 'right')):
            widget.pack(side=side, padx=4)
        try:                                            # sit beside the program instead of covering it
            self.win.geometry(f'560x{self.win.winfo_screenheight() - 120}+{max(0, self.win.winfo_screenwidth() - 580)}+20')
        except tk.TclError:
            pass
        self.show_step()

    def move(self, offset):
        self.step = min(max(self.step + offset, 0), len(TOUR) - 1)
        self.show_step()

    def show_step(self):
        page, chapter = TOUR[self.step]
        self.label.configure(text=self.t('tut_tour_step', a=self.step + 1, b=len(TOUR)))
        self.previous.configure(state='normal' if self.step else 'disabled')
        self.next.configure(state='normal' if self.step < len(TOUR) - 1 else 'disabled')
        self.goto(page)
        index = self.chapters.get(chapter)
        t = self.text
        t.configure(state='normal')
        t.tag_remove('tour', '1.0', 'end')
        if index:
            t.tag_add('tour', index, f'{index} lineend')
            t.yview_moveto(0)
            t.see('end')
            t.see(index)
            t.yview(index)
        t.configure(state='disabled')

    def finish(self):
        self.step = -1
        for widget in (self.previous, self.label, self.next, self.end):
            widget.pack_forget()
        self.start.pack(side='left')
        self.text.tag_remove('tour', '1.0', 'end')
