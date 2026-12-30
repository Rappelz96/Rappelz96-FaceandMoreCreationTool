"""Window of the gap finder: which players of a list still have no face, with the way to a photo of each."""
import os
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import squad_list
from .ui_style import column_width


class GapFinder:
    def __init__(self, app, data_folder):
        """app: the main window; data_folder: the program's Data folder (the list is remembered there)."""
        self.app, self.t = app, app.t
        self.store = os.path.join(data_folder, 'squad-list.json')
        self.photos = os.path.join(data_folder, 'web-photos')
        self.players, self.found, self.shown, self.job = [], [], [], 0
        self.win = win = tk.Toplevel(app.root)
        win.title(self.t('sg_btn'))
        win.transient(app.root)
        win.geometry(f'{min(980, win.winfo_screenwidth() - 80)}x{min(640, win.winfo_screenheight() - 120)}')
        top = ttk.Frame(win, padding=(8, 8, 8, 4))
        top.pack(fill='x')
        ttk.Button(top, text=self.t('sg_load'), style='Accent.TButton', command=self.choose).pack(side='left')
        self.team = ttk.Combobox(top, state='readonly', width=36)
        self.team.pack(side='left', padx=10)
        self.team.bind('<<ComboboxSelected>>', lambda _: self.show())
        self.teams = [None]
        self.states = {}
        for state in squad_list.STATES:
            self.states[state] = tk.BooleanVar(value=state not in squad_list.DONE)
            ttk.Checkbutton(top, text=self.t('sg_' + state), variable=self.states[state],
                            command=self.show).pack(side='left', padx=(0, 8))
        self.summary = ttk.Label(win, padding=(8, 0, 8, 4))
        self.summary.pack(anchor='w')
        self.bar = ttk.Progressbar(win, mode='determinate')
        self.bar.pack(fill='x', padx=8)
        bottom = ttk.Frame(win, padding=8)
        bottom.pack(side='bottom', fill='x')
        self.search_button = ttk.Button(bottom, text=self.t('ps_front'), command=self.search)
        self.paste_button = ttk.Button(bottom, text=self.t('ps_paste'), command=self.paste)
        self.save_button = ttk.Button(bottom, text=self.t('sg_save'), command=self.save)
        self.teams_button = ttk.Button(bottom, text=self.t('sg_teams'), command=self.adopt)
        for button in (self.search_button, self.paste_button, self.save_button, self.teams_button):
            button.pack(side='left', padx=(0, 6))
        ttk.Button(bottom, text=self.t('mc_close'), command=win.destroy).pack(side='right')
        self.hint = ttk.Label(win, text=self.t('sg_hint'), padding=(8, 4), wraplength=940, justify='left')
        self.hint.pack(side='bottom', fill='x')
        frame = ttk.Frame(win, padding=(8, 8, 8, 0))
        frame.pack(fill='both', expand=True)
        columns = (('id', 'col_id', 90), ('name', 'col_name', 260), ('team', 'col_team', 240),
                   ('rating', 'sg_rating', 80), ('state', 'col_status', 200))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show='headings', selectmode='browse')
        for column, key, width in columns:
            self.tree.heading(column, text=self.t(key).rstrip(':'))
            self.tree.column(column, width=column_width(self.tree, width), minwidth=50, stretch=column == 'name')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', lambda _: self.picked())
        self.tree.bind('<Double-1>', lambda _: self.search())
        win.bind('<Control-v>', lambda _: self.paste())
        win.bind('<Escape>', lambda _: win.destroy())
        self.use(squad_list.load(self.store) or squad_list.from_teams(app.face_teams(), app.players))

    # ------------------------------------------------------------ the list
    def choose(self):
        path = filedialog.askopenfilename(parent=self.win, title=self.t('sg_load'),
                                          filetypes=[('CSV / TXT', '*.csv *.txt *.tsv'), ('*', '*')])
        if not path:
            return
        try:
            from .player_match import PlayerIndex
            players = squad_list.complete(squad_list.read(path), PlayerIndex(self.app.players) if self.app.players else None)
            squad_list.store(self.store, players)
        except (OSError, ValueError, UnicodeError, squad_list.csv.Error) as error:
            messagebox.showerror(self.t('sg_btn'), f"{self.t('sg_bad')}\n{error}", parent=self.win)
            return
        self.use(players)

    def use(self, players):
        """Compare the list with the faces (in the background: the face folders can hold thousands)."""
        self.players = players
        self.job += 1
        job, app = self.job, self.app
        out, roots = app.cfg['out'], list(app.active_face_roots(app.cfg))
        photos = {str(row.get('id', '')) for row in app.rows.values()}
        outs = {out, *(row['out'] for row in app.rows.values() if row.get('out'))}
        self.summary.configure(text=self.t('qc_running'))

        def work():
            built, packs = set(), set()
            for folder in outs:
                built |= squad_list.face_ids(folder, 2)          # <out>/<league>/<team>/<id>
            for folder in roots:
                packs |= squad_list.face_ids(folder)
            found = squad_list.compare(players, built, photos, packs)
            app.q.put(('call', lambda: self.compared(job, found)))
        threading.Thread(target=work, daemon=True).start()

    def compared(self, job, found):
        if job != self.job or not self.win.winfo_exists():
            return
        chosen = self.teams[max(0, self.team.current())] if self.found else None
        self.found = found
        teams = squad_list.teams(found)
        self.teams = [None] + [team for team, _, _ in teams]
        done = sum(p['state'] in squad_list.DONE for p in found)
        self.team.configure(values=[f"{self.t('sq_all')} ({done}/{len(found)})"] + [
            f"{team or self.t('sq_noteam')} ({ready}/{count})" for team, ready, count in teams])
        self.team.current(self.teams.index(chosen) if chosen in self.teams else 0)
        self.show()

    def show(self):
        team = self.teams[max(0, self.team.current())]
        whole = [p for p in self.found if team is None or p['team'] == team]
        self.shown = [p for p in whole if self.states[p['state']].get()]
        self.tree.delete(*self.tree.get_children())
        for number, p in enumerate(self.shown):
            self.tree.insert('', 'end', iid=str(number), values=(
                p['id'] or '?', p['name'], p['team'], '' if p['rating'] is None else f"{p['rating']:g}",
                self.t('sg_' + p['state'])))
        done = sum(p['state'] in squad_list.DONE for p in whole)
        self.bar.configure(maximum=max(1, len(whole)), value=done)
        self.summary.configure(text=self.t('sg_count', done=done, total=len(whole), missing=len(whole) - done)
                               if whole else '')
        self.save_button.state(['!disabled' if self.shown else 'disabled'])
        self.picked()

    def adopt(self):
        """Give the players of the chosen team (or of the whole list) their teams in the program, after asking."""
        import shutil
        from . import team_folders
        team = self.teams[max(0, self.team.current())]
        path = self.app.TEAMS_FILE
        teams, new, changed = squad_list.adopt_teams(
            team_folders.load(path), [p for p in self.found if team is None or p['team'] == team])
        if not new and not changed:
            self.hint.configure(text=self.t('sg_teams_same'))
            return
        if not messagebox.askyesno(self.t('sg_btn'), self.t('sg_teams_ask', new=len(new), changed=len(changed)),
                                   parent=self.win):
            return
        try:
            if os.path.isfile(path):
                shutil.copy2(path, path + '.bak')
            team_folders.save(path, teams)
        except OSError as error:
            messagebox.showerror(self.t('sg_btn'), str(error), parent=self.win)
            return
        self.app._face_teams = None                      # read again by face_teams()
        touched = {*new, *changed}
        for item, row in self.app.rows.items():
            if str(row.get('id', '')) in touched:
                self.app.set_row(item)
        self.hint.configure(text=self.t('sg_teams_done', n=len(touched)))

    # ------------------------------------------------------------ one player
    def chosen(self):
        selection = self.tree.selection()
        return self.shown[int(selection[0])] if selection else None

    def picked(self):
        player = self.chosen()
        self.search_button.state(['!disabled' if player and player['name'] else 'disabled'])
        self.paste_button.state(['!disabled' if player and player['id'] else 'disabled'])

    def search(self):
        from .photo_search import searches
        player = self.chosen()
        if player and player['name']:
            webbrowser.open(searches(f"{player['name']} {player['team']}".strip())[0][1])

    def paste(self):
        """The picture in the clipboard becomes this player's photo in the editor list."""
        from . import photo_search
        player = self.chosen()
        if not player or not player['id']:
            return
        image = photo_search.clipboard_image()
        if image is None:
            self.hint.configure(text=self.t('ps_nothing'))
            return
        path = photo_search.save(image, self.photos, f"{player['id']} {player['name']}")
        self.app.add_row(path, player['id'], player['name'])
        self.hint.configure(text=f"{player['name']}: {self.t('ps_front_added')}")
        self.use(self.players)

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.win, defaultextension='.csv', initialfile='players.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            squad_list.write_csv(path, self.shown)
        except OSError as error:
            messagebox.showerror(self.t('sg_btn'), str(error), parent=self.win)
