"""Shared Tk design tokens and native window chrome."""
import os
import tkinter as tk
from tkinter import ttk

PALETTES = {
    'original': ('#1b2028', '#232b35', '#303b49', '#1679c7', '#83ccfb', '#f0f3f7', '#aebdcb', '#435163'),
    'dark': ('#11151d', '#192130', '#242e40', '#7957d5', '#c4b4ff', '#f2f4f8', '#b9c4d2', '#40506a'),
    'light': ('#eff3f8', '#ffffff', '#f8fafc', '#155fa0', '#0b528d', '#1d2939', '#526173', '#cbd5e1'),
}


def apply(root, theme):
    background, panel, field, accent, glow, text, dim, line = PALETTES.get(theme, PALETTES['original'])
    light = theme == 'light'
    head = '#195b8a' if light else panel
    hover = '#e0edfa' if light else '#354456'
    style = ttk.Style(root)
    style.theme_use('clam')
    root.configure(background=background)
    font = ('Segoe UI', 10)
    for key, value in (('background', panel), ('foreground', text), ('selectBackground', accent)):
        root.option_add('*TCombobox*Listbox.' + key, value)
    style.configure('.', background=background, foreground=text, fieldbackground=field, bordercolor=line,
                    lightcolor=panel, darkcolor=background, troughcolor=field, focuscolor=accent,
                    selectbackground=accent, selectforeground='white', font=font)
    style.configure('TFrame', background=background)
    for name in ('Panel', 'Card', 'Toolbar', 'Overlay'):
        style.configure(name + '.TFrame', background=panel, borderwidth=0)
        style.configure(name + '.TLabel', background=panel, foreground=text)
    style.configure('Head.TFrame', background=head)
    style.configure('Head.TLabel', background=head, foreground='white', font=('Segoe UI Semibold', 19))
    style.configure('HeadSub.TLabel', background=head, foreground='#d2edff' if light else glow, font=font)
    style.configure('HeadVer.TLabel', background=head, foreground='#e2f2ff' if light else dim, font=('Segoe UI', 9))
    style.configure('TLabel', foreground=text, background=background)
    style.configure('Hint.TLabel', foreground=dim)
    style.configure('Section.TLabel', font=('Segoe UI Semibold', 13), foreground=glow)
    grade = dict(zip(('good', 'ok', 'bad'), ('#166534', '#774600', '#a52727') if light else ('#77e4a0', '#ffd17a', '#ff8585')))
    style.configure('Note.TLabel', foreground=grade['ok'])
    style.configure('Status.TLabel', foreground=glow, font=('Segoe UI Semibold', 10))
    style.configure('TLabelframe', background=background, bordercolor=line, relief='solid', borderwidth=1)
    style.configure('TLabelframe.Label', background=background, foreground=glow, font=('Segoe UI Semibold', 10))
    style.configure('TNotebook', background=background, bordercolor=line, tabmargins=(6, 6, 6, 0), borderwidth=1)
    style.configure('TNotebook.Tab', background=panel, foreground=dim, padding=(18, 9), bordercolor=line,
                    font=('Segoe UI Semibold', 10))
    style.map('TNotebook.Tab', background=[('selected', accent), ('active', hover)], foreground=[('selected', 'white')])
    style.configure('TButton', background=panel, foreground=text, bordercolor=line, padding=(11, 6), focusthickness=1)
    style.map('TButton', background=[('pressed', field), ('active', hover)], bordercolor=[('focus', glow)])
    style.configure('Accent.TButton', background=accent, foreground='white', padding=(15, 7), font=('Segoe UI Semibold', 10))
    style.map('Accent.TButton', background=[('pressed', accent), ('active', '#2999e4' if theme != 'dark' else '#9576e8')])
    style.configure('Donate.TButton', background='#ffc439', foreground='#0a1530', font=('Segoe UI Semibold', 10), padding=(12, 4), bordercolor='#ffc439')
    style.map('Donate.TButton', background=[('pressed', '#e0a800'), ('active', '#ffd466')])
    style.configure('TCheckbutton', indicatorbackground=field, indicatorforeground=glow, padding=(2, 4))
    style.map('TCheckbutton', indicatorbackground=[('selected', accent)], background=[('active', background)])
    style.configure('TRadiobutton', indicatorbackground=field, indicatorforeground=glow, padding=(2, 4))
    style.configure('TEntry', fieldbackground=field, foreground=text, insertcolor=text, padding=4)
    style.configure('TCombobox', fieldbackground=field, foreground=text, background=panel, arrowcolor=text, padding=4)
    style.map('TCombobox', fieldbackground=[('readonly', field)], foreground=[('readonly', text)])
    style.configure('Treeview', background=field, fieldbackground=field, foreground=text, rowheight=32, bordercolor=line)
    style.configure('Treeview.Heading', background=panel, foreground=glow, font=('Segoe UI Semibold', 10), relief='flat', padding=(10, 7))
    style.map('Treeview.Heading', background=[('active', hover)])
    style.map('Treeview', background=[('selected', accent)], foreground=[('selected', 'white')])
    for name in ('Horizontal.TProgressbar', 'Glow.Horizontal.TProgressbar'):
        style.configure(name, troughcolor=field, background=accent, bordercolor=line, lightcolor=glow, darkcolor=accent, thickness=10)
    style.configure('TScale', background=background, troughcolor=field)
    style.configure('TScrollbar', background=panel, troughcolor=background, arrowcolor=text, bordercolor=line)
    style.configure('TPanedwindow', background=background)
    if not getattr(root, '_faceforge_chrome', False):
        root.bind_all('<Map>', native_chrome, add='+')
        root._faceforge_chrome = True
    return grade


def native_chrome(event):
    window = event.widget
    if not isinstance(window, (tk.Toplevel, tk.Tk)):
        return
    style = ttk.Style(window)
    window.configure(background=style.lookup('TFrame', 'background'))
    if os.name == 'nt':
        try:
            import ctypes as c
            from ctypes import wintypes
            get_parent = c.windll.user32.GetParent
            get_parent.argtypes = [wintypes.HWND]
            get_parent.restype = wintypes.HWND
            hwnd = get_parent(window.winfo_id())
            value = c.c_int(2)  # DWM_WINDOW_CORNER_PREFERENCE: round on Windows 11
            c.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, c.byref(value), c.sizeof(value))
        except (OSError, AttributeError, tk.TclError):
            pass


def configure_status_tags(tree):
    style = ttk.Style(tree)
    light = style.lookup('TFrame', 'background') == PALETTES['light'][0]
    ok, warning, error = ('#166534', '#774600', '#a52727') if light else ('#77e4a0', '#ffd17a', '#ff8585')
    for name, colour in (('OK', ok), ('WARNING', warning), ('ERROR', error), ('new', warning),
                         ('updated', warning), ('imported', ok), ('error', error), ('duplicate', warning)):
        tree.tag_configure(name, foreground=colour)
