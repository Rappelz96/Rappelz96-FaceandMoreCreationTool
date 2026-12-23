"""First-start assistant: language, what is needed, folders and files with checks.

Moved here from FaceForge.pyw in 0.60 without any change of behaviour.  The theme colours are module values
that FaceForge.pyw refreshes with set_colours() whenever it applies a theme."""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .language import LanguagePicker, lang_text
from .options import base_key
from .players import read_player_bin
from .settings import APP_NAME, HERE
from .texts import W

C_BG, C_PANEL, C_FIELD = '#1e1e1e', '#252526', '#303033'
C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = '#1683d8', '#66c5ff', '#f0f0f0', '#b5b5b5', '#414145'


def set_colours(bg, panel, field, accent, glow, text, dim, line):
    global C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE
    C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = bg, panel, field, accent, glow, text, dim, line


class SetupWizard:
    """First-start assistant: language, what is needed, folders and files with checks."""

    def __init__(self, app, on_done):
        from faceforge import setupcheck
        self.sc = setupcheck
        self.app, self.on_done = app, on_done
        self.cfg = dict(app.cfg)
        self.faces = list(self.cfg.get('faces') or [])
        self.win = tk.Toplevel(app.root)
        self.win.title(f'{APP_NAME} – {W["win"][0]} / {W["win"][1]}')
        from .ui_style import fit_geometry
        fit_geometry(self.win, 820, 620)
        self.win.configure(bg=C_BG)
        self.win.transient(app.root)
        self.win.grab_set()
        self.win.protocol('WM_DELETE_WINDOW', self.finish)
        self.page = 0
        self.pages = [self.p_lang, self.p_need, self.p_faces, self.p_pb, self.p_out, self.p_done]
        self.body = ttk.Frame(self.win, padding=18)
        self.body.pack(fill='both', expand=True)
        self.nav = ttk.Frame(self.win, padding=(18, 0, 18, 14))
        self.nav.pack(fill='x')
        self.show()

    def w(self, key, **kw):
        s = lang_text(self.cfg['lang'], key, W, 'W.')
        return s.format(**kw) if kw else s

    def show(self):
        for c in self.body.winfo_children() + self.nav.winfo_children():
            c.destroy()
        self.pages[self.page]()
        if self.page > 0:
            ttk.Label(self.nav, text=self.w('step', i=self.page, n=len(self.pages) - 1),
                      style='Hint.TLabel').pack(side='left')
            last = self.page == len(self.pages) - 1
            ttk.Button(self.nav, text=self.w('finish') if last else self.w('next'), style='Accent.TButton',
                       command=self.finish if last else self.next).pack(side='right')
            ttk.Button(self.nav, text=self.w('back'), command=self.back).pack(side='right', padx=6)

    def next(self):
        self.page += 1
        self.show()

    def back(self):
        self.page -= 1
        self.show()

    def title(self, key, text_key=None):
        ttk.Label(self.body, text=self.w(key), font=('Segoe UI Semibold', 17), foreground=C_GLOW).pack(anchor='w')
        if text_key:
            ttk.Label(self.body, text=self.w(text_key), wraplength=760, justify='left').pack(anchor='w', pady=(6, 12))

    # ---- pages
    def p_lang(self):
        logo = os.path.join(HERE, 'assets', 'logo.png')
        if os.path.exists(logo):
            from PIL import Image, ImageTk
            im = Image.open(logo).convert('RGBA')
            im.thumbnail((220, 220))
            self._logo = ImageTk.PhotoImage(im)
            ttk.Label(self.body, image=self._logo).pack(pady=(4, 10))
        ttk.Label(self.body, text='Willkommen! / Welcome!', font=('Segoe UI Semibold', 18),
                  foreground=C_GLOW).pack()
        ttk.Label(self.body, text=self.w('lang_text'), justify='center').pack(pady=(4, 16))
        picker = LanguagePicker(self.body, self.cfg.get('lang', 'de'), self.pick_lang, width=34)
        picker.pack(pady=(12, 0))

    def pick_lang(self, lang):
        self.cfg['lang'] = lang
        self.next()

    def p_need(self):
        self.title('need_title', 'need_text')
        grid = ttk.Frame(self.body)
        grid.pack(fill='x')
        grid.columnconfigure(2, weight=1)
        for i, (mark, name, text) in enumerate(self.w('need')):
            colour = {'●': '#ffc857', '○': C_DIM, '✔': '#5be37d'}[mark]
            ttk.Label(grid, text=mark, foreground=colour, font=('Segoe UI', 13)).grid(row=i, column=0, sticky='nw', padx=(0, 8))
            ttk.Label(grid, text=name, font=('Segoe UI Semibold', 10)).grid(row=i, column=1, sticky='nw', padx=(0, 12), pady=3)
            ttk.Label(grid, text=text, wraplength=560, justify='left').grid(row=i, column=2, sticky='nw', pady=3)

    def p_faces(self):
        self.title('faces_title', 'faces_text')
        self.lb = tk.Listbox(self.body, height=7, bg=C_FIELD, fg=C_TEXT, selectbackground=C_ACCENT, relief='flat',
                             highlightthickness=1, highlightbackground=C_LINE, font=('Consolas', 9))
        self.lb.pack(fill='x')
        for f in self.faces:
            self.lb.insert('end', f)
        row = ttk.Frame(self.body)
        row.pack(fill='x', pady=8)
        ttk.Button(row, text=self.w('add_dir'), command=self.add_faces).pack(side='left')
        ttk.Button(row, text=self.w('remove'), command=self.remove_faces).pack(side='left', padx=6)
        self.fstat = ttk.Label(self.body, text='', font=('Segoe UI Semibold', 11))
        self.fstat.pack(anchor='w', pady=6)
        self.update_faces()

    def add_faces(self):
        d = filedialog.askdirectory(parent=self.win)
        if not d:
            return
        self.fstat.configure(text=self.w('searching'), foreground=C_DIM)
        self.win.update()
        roots = self.sc.find_face_roots(d)
        if not roots:
            messagebox.showwarning(APP_NAME, self.w('not_found', p=os.path.normpath(d)), parent=self.win)
        for r in roots:
            if r not in self.faces:
                self.faces.append(r)
                self.lb.insert('end', r)
        self.update_faces()

    def remove_faces(self):
        for i in reversed(self.lb.curselection()):
            self.faces.pop(i)
            self.lb.delete(i)
        self.update_faces()

    def update_faces(self):
        n = sum(self.sc.count_faces(f) for f in self.faces)
        if n:
            self.fstat.configure(text=self.w('faces_ok', n=n, k=len(self.faces)), foreground='#5be37d')
        else:
            self.fstat.configure(text=self.w('faces_none'), foreground='#ff6b6b')

    def pb_state(self):
        p = self.cfg.get('player_bin', '')
        if not p or not os.path.exists(p):
            return self.w('pb_none'), C_DIM
        try:
            return self.w('pb_ok', n=len(read_player_bin(p))), '#5be37d'
        except (OSError, ValueError, Exception):     # noqa: BLE001
            return self.w('pb_bad'), '#ff6b6b'

    def p_pb(self):
        self.title('pb_title', 'pb_text')
        v = tk.StringVar(value=self.cfg.get('player_bin', ''))
        row = ttk.Frame(self.body)
        row.pack(fill='x')
        ttk.Entry(row, textvariable=v).pack(side='left', fill='x', expand=True)
        stat = ttk.Label(self.body, text='', font=('Segoe UI Semibold', 11))

        def upd(*_):
            self.cfg['player_bin'] = v.get().strip()
            t, c = self.pb_state()
            stat.configure(text=t, foreground=c)

        def browse():
            f = filedialog.askopenfilename(parent=self.win, filetypes=[('Player.bin', '*.bin'), ('*', '*')])
            if f:
                v.set(os.path.normpath(f))
        ttk.Button(row, text=self.w('browse'), command=browse).pack(side='left', padx=6)
        stat.pack(anchor='w', pady=10)
        v.trace_add('write', upd)
        upd()

    def base_state(self):
        b = str(self.cfg.get('base', ''))
        if b == 'auto':
            return self.w('base_auto_txt') if self.faces else None
        return self.sc.find_head(self.faces, b) if b.isdigit() else None

    def p_out(self):
        self.title('out_title', 'out_text')
        g = ttk.Frame(self.body)
        g.pack(fill='x')
        g.columnconfigure(1, weight=1)
        ov = tk.StringVar(value=self.cfg.get('out', ''))
        bv = tk.StringVar(value=self.cfg.get('base', ''))
        ttk.Label(g, text=self.w('out_lbl')).grid(row=0, column=0, sticky='w', pady=4)
        ttk.Entry(g, textvariable=ov).grid(row=0, column=1, sticky='ew', padx=6)
        ttk.Button(g, text=self.w('browse'), command=lambda: ov.set(
            os.path.normpath(filedialog.askdirectory(parent=self.win) or ov.get()))).grid(row=0, column=2)
        ost = ttk.Label(g, text='')
        ost.grid(row=1, column=1, sticky='w', padx=6)
        ttk.Label(g, text=self.w('base_lbl')).grid(row=2, column=0, sticky='w', pady=(14, 4))
        ttk.Entry(g, textvariable=bv, width=12).grid(row=2, column=1, sticky='w', padx=6, pady=(14, 4))
        bst = ttk.Label(g, text='', wraplength=600)
        bst.grid(row=3, column=1, sticky='w', padx=6)

        def upd(*_):
            self.cfg['out'], self.cfg['base'] = ov.get().strip(), bv.get().strip()
            ok = bool(self.cfg['out']) and self.sc.writable(self.cfg['out'])
            ost.configure(text=self.w('out_ok' if ok else 'out_bad'), foreground='#5be37d' if ok else '#ff6b6b')
            self.cfg['base'] = base_key(self.cfg['base'])
            h = self.base_state()
            bst.configure(text=self.w('base_ok', p=h) if h else self.w('base_bad', id=self.cfg['base']),
                          foreground='#5be37d' if h else '#ff6b6b')
        ov.trace_add('write', upd)
        bv.trace_add('write', upd)
        upd()

    def p_done(self):
        self.title('done_title', 'done_text')
        n = sum(self.sc.count_faces(f) for f in self.faces)
        h = self.base_state()
        ok_out = bool(self.cfg.get('out')) and self.sc.writable(self.cfg['out'])
        pb, pbc = self.pb_state()
        rows = [(self.w('faces_ok', n=n, k=len(self.faces)) if n else self.w('faces_none'), '#5be37d' if n else '#ff6b6b'),
                (pb, pbc),
                (self.w('out_ok' if ok_out else 'out_bad') + f"  ({self.cfg.get('out', '')})",
                 '#5be37d' if ok_out else '#ff6b6b'),
                (self.w('base_ok', p=h) if h else self.w('base_bad', id=self.cfg.get('base', '')),
                 '#5be37d' if h else '#ff6b6b')]
        for t, c in rows:
            ttk.Label(self.body, text=t, foreground=c, font=('Segoe UI Semibold', 11), wraplength=760).pack(anchor='w', pady=4)

    def finish(self):
        self.cfg['faces'] = self.faces
        self.cfg['setup_done'] = True
        self.win.grab_release()
        self.win.destroy()
        self.on_done(self.cfg)
