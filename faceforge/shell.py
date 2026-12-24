"""Sidebar navigation, cards and tooltips of the Modern UI."""
import tkinter as tk
from tkinter import ttk

# key, glyph (Segoe UI Symbol), text key
SECTIONS = (('home', '\u2302', 'ui_home'), ('editor', '\u270e', 'ui_editor'), ('assets', '\u25a6', 'ab_tab'),
            ('workspace', '\u25c8', 'ui_3d'), ('export', '\u21ea', 'ui_export'),
            ('settings', '\u2699', 'tab_settings'))


class Tooltip:
    def __init__(self, widget, text, delay=500):
        self.widget, self.text, self.delay = widget, text, delay
        self.after = self.window = None
        widget.bind('<Enter>', self.schedule, add='+')
        for event in ('<Leave>', '<ButtonPress>', '<Destroy>'):
            widget.bind(event, self.hide, add='+')

    def schedule(self, _event=None):
        self.hide()
        self.after = self.widget.after(self.delay, self.show)

    def show(self):
        self.after = None
        self.window = window = tk.Toplevel(self.widget)
        window.wm_overrideredirect(True)
        window.wm_geometry(f'+{self.widget.winfo_rootx() + self.widget.winfo_width() + 6}'
                           f'+{self.widget.winfo_rooty() + 4}')
        ttk.Label(window, text=self.text, style='Tooltip.TLabel').pack()

    def hide(self, _event=None):
        try:
            if self.after:
                self.widget.after_cancel(self.after)
            if self.window:
                self.window.destroy()
        except tk.TclError:
            pass
        self.after = self.window = None


class Sidebar(ttk.Frame):
    """Drives a notebook whose own tab row is hidden."""

    def __init__(self, parent, translate, notebook, pages, footer='', extras=(), top=()):
        super().__init__(parent, style='Nav.TFrame', padding=(8, 14))
        self.notebook, self.pages, self.buttons = notebook, pages, {}
        ttk.Label(self, text='Rappelz96\nFaceandMore\nCreationTool', style='NavBrand.TLabel').pack(anchor='w', padx=8, pady=(0, 14))
        for label, command in top:                 # the main action, above the pages; its text carries its own symbol
            start = ttk.Button(self, text=translate(label), style='Accent.TButton', command=command)
            start.pack(fill='x', pady=(0, 12))
            Tooltip(start, translate(label))
        for number, (key, glyph, label) in enumerate(SECTIONS, 1):
            button = ttk.Button(self, text=f'{glyph}   {translate(label)}', style='Nav.TButton',
                                command=lambda name=key: self.show(name))
            button.pack(fill='x', pady=2)
            Tooltip(button, f'{translate(label)}  (Ctrl+{number})')
            self.buttons[key] = button
        for glyph, label, command in extras:       # actions that are not pages, e.g. the tutorial
            extra = ttk.Button(self, text=f'{glyph}   {translate(label)}', style='Nav.TButton', command=command)
            extra.pack(fill='x', pady=(10, 2))
            Tooltip(extra, translate(label))
        ttk.Label(self, text=footer, style='NavFoot.TLabel').pack(side='bottom', anchor='w', padx=8)
        notebook.bind('<<NotebookTabChanged>>', self.sync, add='+')
        self.sync()

    def show(self, key):
        self.notebook.select(self.pages[key])

    def current(self):
        selected = self.notebook.select()
        return next((key for key, page in self.pages.items() if str(page) == selected), 'home')

    def sync(self, _event=None):
        active = self.current()
        for key, button in self.buttons.items():
            button.configure(style='NavActive.TButton' if key == active else 'Nav.TButton')


def card(parent, title=''):
    """Flat panel with an optional heading; returns (outer, body)."""
    outer = ttk.Frame(parent, style='Card.TFrame', padding=8)
    outer.heading = None
    if title:
        outer.heading = ttk.Label(outer, text=title, style='CardTitle.TLabel')
        outer.heading.pack(anchor='w', pady=(0, 4))
    body = ttk.Frame(outer, style='Panel.TFrame')
    body.pack(fill='both', expand=True)
    outer.body = body
    return outer, body
