"""Preview of a batch by team: nothing is built or written before "Start"."""
import os
import tkinter as tk
from tkinter import filedialog, ttk

from . import team_batch
from .photocheck import describe


class TeamBatchPreview:
    """app supplies rows, t(), find_player(); items: the photo list rows of this batch."""

    def __init__(self, app, items, out, start, background='#101a2b'):
        self.app, self.items, self.out, self.on_start = app, list(items), out, start
        t = self.t = app.t
        win = self.win = tk.Toplevel(app.root)
        win.title(t('tb_title'))
        win.transient(app.root)
        win.configure(bg=background)
        win.geometry('900x540')
        body = ttk.Frame(win, padding=10)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=t('tb_hint'), wraplength=720, justify='left').pack(anchor='w')
        bottom = ttk.Frame(body)
        bottom.pack(side='bottom', fill='x')
        self.summary = ttk.Label(body, wraplength=720, justify='left')
        self.summary.pack(side='bottom', anchor='w', pady=4)
        self.reasons = ttk.Label(body, wraplength=720, justify='left')
        self.reasons.pack(side='bottom', anchor='w')
        tools = ttk.Frame(body)
        tools.pack(side='bottom', fill='x', pady=(6, 0))
        ttk.Label(tools, text=t('tb_team')).pack(side='left')
        self.team = tk.StringVar(win)
        known = sorted({entry['name'] for entry in app.face_teams().values() if entry['name']})
        ttk.Combobox(tools, textvariable=self.team, values=known, width=24).pack(side='left', padx=4)
        for key, command in (('tb_set', self.set_team), ('tb_exclude', self.exclude), ('tb_pick', self.pick),
                             ('tb_photo', self.replace_photo)):
            ttk.Button(tools, text=t(key), command=command).pack(side='left', padx=2)
        self.rebuild = tk.BooleanVar(win, False)
        ttk.Checkbutton(bottom, text=t('tb_rebuild'), variable=self.rebuild, command=self.refresh).pack(side='left')
        ttk.Button(bottom, text=t('bp_cancel'), command=win.destroy).pack(side='right')
        self.start_button = ttk.Button(bottom, text=t('tb_start'), style='Accent.TButton', command=self.start)
        self.start_button.pack(side='right', padx=6)
        area = ttk.Frame(body)
        area.pack(fill='both', expand=True, pady=(6, 0))
        self.tree = ttk.Treeview(area, columns=('player', 'photo', 'state'), selectmode='extended')
        for column, key, width in (('#0', 'col_photo', 250), ('player', 'col_name', 220),
                                   ('photo', 'col_check', 110), ('state', 'col_status', 150)):
            self.tree.heading(column, text=t(key))
            self.tree.column(column, width=width)
        bar = ttk.Scrollbar(area, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        bar.pack(side='right', fill='y')
        for grade in ('ok', 'bad'):                  # good photos keep the normal colour
            self.tree.tag_configure(grade, foreground=app.grade_colors[grade])
        self.tree.bind('<<TreeviewSelect>>', lambda _e: self.show_reasons())
        self.refresh()

    def plan(self):
        rows = [(i, self.app.rows[i]) for i in self.items if i in self.app.rows]
        return team_batch.plan(rows, self.out, self.app.face_teams(), self.rebuild.get())

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        plan = self.plan()
        groups = {}
        for line in plan:
            groups.setdefault(line[1].get('team', ''), []).append(line)
        for number, (team, lines) in enumerate(sorted(groups.items(), key=lambda g: (not g[0], g[0].casefold()))):
            node = f'team{number}'
            unclear = sum(line[2] == team_batch.UNCLEAR for line in lines)
            self.tree.insert('', 'end', node, open=True, text=f'{team or self.t("tb_noteam")} ({len(lines)})',
                             values=('', '', f'{self.t("tb_" + team_batch.UNCLEAR)}: {unclear}' if unclear else ''))
            for key, row, state, _build, _folder in lines:
                player = f"{row.get('name') or ''} ({row.get('id') or '–'})"
                check = row.get('check')
                grade = self.t('q_' + check[0]) if check else '–'
                self.tree.insert(node, 'end', key, text=os.path.basename(row.get('source_photo') or row['photo']),
                                 values=(player, grade, self.t('tb_' + state)), tags=(check[0],) if check else ())
        build = sum(line[3] for line in plan)
        unclear = sum(line[2] == team_batch.UNCLEAR for line in plan)
        self.summary.configure(text=self.t('tb_summary', teams=sum(bool(g) for g in groups), photos=len(plan),
                                           build=build, unclear=unclear, skip=len(plan) - build - unclear))
        weak = sum(bool(line[3] and line[1].get('check') and line[1]['check'][0] == 'bad') for line in plan)
        if weak:
            self.summary.configure(text=self.summary.cget('text') + '\n' + self.t('tb_weak', n=weak))
        self.show_reasons()
        waiting = any('photo_check:' + i in self.app.timed_tasks for i in self.items)
        self.start_button.configure(state='normal' if build and not waiting else 'disabled')
        if waiting:                                   # a replaced photo is still being checked
            self.win.after(300, lambda: self.win.winfo_exists() and self.refresh())

    def show_reasons(self):
        """Why the photo of the selected line is rated as it is."""
        keys = [k for k in self.tree.selection() if k in self.app.rows]
        check = self.app.rows[keys[0]].get('check') if len(keys) == 1 else None
        self.reasons.configure(text=describe(check[1], self.app.cfg['lang']) if check else '')

    def selected(self):
        """Photo rows of the selection; a selected team stands for all its photos."""
        keys = []
        for key in self.tree.selection():
            keys += self.tree.get_children(key) if key in self.tree.get_children() else (key,)
        return [k for k in dict.fromkeys(keys) if k in self.app.rows]

    def set_team(self):
        for key in self.selected():
            self.app.rows[key]['team'] = self.team.get().strip()
        self.refresh()

    def exclude(self):
        gone = set(self.selected())
        self.items = [i for i in self.items if i not in gone]
        self.refresh()

    def pick(self):
        keys = self.selected()
        if len(keys) == 1:
            self.win.wait_window(self.app.find_player(keys[0]))
            if self.win.winfo_exists():
                self.refresh()

    def replace_photo(self):
        """Another photo for the selected player; name and ID stay, the photo is checked again."""
        keys = self.selected()
        if len(keys) != 1:
            return
        path = filedialog.askopenfilename(parent=self.win, filetypes=[
            ('Fotos / photos', '*.jpg *.jpeg *.png *.webp *.bmp'), ('*', '*')])
        if path:
            self.app.replace_photo(keys[0], path)
            self.refresh()
            self.tree.selection_set(keys[0])

    def start(self):
        plan = self.plan()
        self.win.destroy()
        self.on_start(plan)
