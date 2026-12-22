"""The donation reminder window (small, modal-free, closes with 'Later')."""
import tkinter as tk
import webbrowser
from tkinter import ttk

from . import donate_prompt


class DonatePrompt:
    def __init__(self, parent, translate, cfg, url, save):
        self.cfg, self.url, self.save, self.t = cfg, url, save, translate
        self.win = tk.Toplevel(parent)
        self.win.title(self.t('dp_title'))
        self.win.transient(parent)
        self.win.resizable(False, False)
        body = ttk.Frame(self.win, padding=16)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='♥ ' + self.t('dp_title'), font=('Segoe UI Semibold', 13)).pack(anchor='w')
        ttk.Label(body, text=self.t('dp_body'), wraplength=380, justify='left').pack(anchor='w', pady=(8, 10))
        self.never = tk.BooleanVar(value=False)
        ttk.Checkbutton(body, text=self.t('dp_never'), variable=self.never).pack(anchor='w')
        row = ttk.Frame(body)
        row.pack(fill='x', pady=(12, 0))
        ttk.Button(row, text=self.t('dp_support'), style='Donate.TButton', command=lambda: self.choose('support')).pack(side='left')
        ttk.Button(row, text=self.t('dp_later'), command=lambda: self.choose('later')).pack(side='right')
        self.win.protocol('WM_DELETE_WINDOW', lambda: self.choose('later'))
        self.win.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - self.win.winfo_width()) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - self.win.winfo_height()) // 3)
        self.win.geometry(f'+{x}+{y}')

    def choose(self, choice):
        donate_prompt.answer(self.cfg, choice, never=bool(self.never.get()))
        try:
            self.save()
        finally:
            self.win.destroy()
        if choice == 'support':
            webbrowser.open(self.url)
