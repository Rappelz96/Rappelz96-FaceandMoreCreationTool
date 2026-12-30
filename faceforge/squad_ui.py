"""Window of the squad overview: pictures with a traffic light, the faces that need work first; a click opens the
editor.  Nothing is changed here."""
import os
import threading
import tkinter as tk
from tkinter import ttk

from . import squad

COLUMNS, PICTURE = 6, 140
SHOWN = 60                      # faces per page
COLOURS = {squad.GOOD: '#2e9e5b', squad.FAIR: '#d69a1c', squad.BAD: '#cf4242', squad.UNKNOWN: '#7a828e'}
SIGNS = {squad.GOOD: '\u2713', squad.FAIR: '!', squad.BAD: '\u2717', squad.UNKNOWN: '?'}     # not by colour alone


class SquadOverview:
    def __init__(self, app, rows):
        self.app, self.t, self.rows = app, app.t, rows
        self.job, self.closed, self.rest, self.count = 0, False, [], 0
        self.entries = squad.overview(rows, getattr(app, 'team_label', lambda pid: ''))
        self.win = win = tk.Toplevel(app.root)
        win.title(self.t('sq_btn'))
        win.transient(app.root)
        top = ttk.Frame(win, padding=(8, 8, 8, 4))
        top.pack(fill='x')
        self.teams = [None] + [team for team, _ in squad.teams(self.entries)]
        numbers = dict(squad.teams(self.entries))
        names = [f"{self.t('sq_all')} ({len(self.entries)})"] + [
            f"{team or self.t('sq_noteam')} ({numbers[team]})" for team in self.teams[1:]]
        self.team = ttk.Combobox(top, state='readonly', width=34, values=names)
        self.team.current(0)
        self.team.pack(side='left', padx=(0, 12))
        self.team.bind('<<ComboboxSelected>>', lambda _: self.show())
        self.levels, self.boxes = {}, {}
        for level in squad.LEVELS:
            self.levels[level] = tk.BooleanVar(value=True)
            tk.Label(top, text=SIGNS[level], width=2, bg=COLOURS[level], fg='white').pack(side='left')
            self.boxes[level] = ttk.Checkbutton(top, variable=self.levels[level], command=self.show)
            self.boxes[level].pack(side='left', padx=(2, 10))
        self.summary = ttk.Label(win, padding=(8, 0, 8, 4))
        self.summary.pack(anchor='w')
        bottom = ttk.Frame(win, padding=8)
        bottom.pack(side='bottom', fill='x')
        self.hint = ttk.Label(bottom, text=self.t('sq_hint'), wraplength=620, justify='left')
        self.hint.pack(side='left')
        ttk.Button(bottom, text=self.t('mc_close'), command=win.destroy).pack(side='right')
        self.more = ttk.Button(bottom, text=self.t('beard_more'), command=self.page)
        self.more.pack(side='right', padx=6)
        height = min(560, win.winfo_screenheight() - 260)
        self.canvas = canvas = tk.Canvas(win, width=COLUMNS * (PICTURE + 18), height=height, highlightthickness=0)
        bar = ttk.Scrollbar(win, orient='vertical', command=canvas.yview)
        self.grid = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=self.grid, anchor='nw')
        self.grid.bind('<Configure>', lambda _: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        win.bind('<MouseWheel>', lambda event: canvas.yview_scroll(-event.delta // 120, 'units'))
        win.bind('<Escape>', lambda _: win.destroy())
        win.bind('<Destroy>', self.gone)
        self.show()

    def gone(self, event):
        if event.widget is self.win:
            self.closed = True

    def show(self):
        """The chosen team and levels from the top."""
        self.job += 1
        self.count = 0
        for child in self.grid.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)
        team = self.teams[self.team.current()]
        whole = squad.pick(self.entries, team)
        for level, box in self.boxes.items():
            box.configure(text=f"{self.t('sq_' + level)} ({len(squad.pick(whole, levels=(level,)))})")
        mean = squad.average(whole)
        self.summary.configure(text='' if mean is None else '\u00d8 ' + self.t('qc_score', n=mean))
        self.rest = squad.pick(whole, levels=[level for level, on in self.levels.items() if on.get()])
        self.page()

    def page(self):
        now, self.rest = self.rest[:SHOWN], self.rest[SHOWN:]
        self.more.state(['!disabled' if self.rest else 'disabled'])
        labels = [(e, self.tile(e)) for e in now]
        threading.Thread(target=self.load, args=(self.job, labels), daemon=True).start()

    def tile(self, e):
        """One face without its picture; returns the label the picture goes into."""
        row, colour = e['row'], COLOURS[e['level']]
        frame = tk.Frame(self.grid, bg=colour, padx=3, pady=3, cursor='hand2')
        frame.grid(row=self.count // COLUMNS, column=self.count % COLUMNS, padx=6, pady=6, sticky='n')
        self.count += 1
        score = '\u2013' if e['score'] is None else str(e['score'])
        head = tk.Label(frame, text=f"{SIGNS[e['level']]}  {score}", bg=colour, fg='white')
        picture = tk.Label(frame, text='\u2026', bg='#26282d', fg='white')
        name = tk.Label(frame, text=(row.get('name') or row['id'])[:22], bg=colour, fg='white')
        for part in (head, picture, name):
            part.pack(fill='x')
        for part in (frame, head, picture, name):
            part.bind('<Button-1>', lambda _, r=row: self.open(r))
            part.bind('<Enter>', lambda _, about=e: self.about(about))
        return picture

    def about(self, e):
        """What does not match, for the face under the mouse."""
        row = e['row']
        text = f"{row['id']}  {row.get('name') or ''}".strip()
        self.hint.configure(text=text + ''.join('  \u00b7  ' + self.t(key) for key in e['issues'])
                            if e['issues'] else text + '  \u00b7  ' + self.t('sq_hint'))

    def load(self, job, labels):
        from PIL import Image
        for e, label in labels:
            if self.closed or job != self.job:
                return
            row = e['row']
            try:
                with Image.open(os.path.join(row['out'], row['id'] + '_vorschau.png')) as image:
                    image = squad.front_view(image.convert('RGB')).resize((PICTURE, PICTURE), Image.LANCZOS)
            except (OSError, ValueError):
                image = None
            self.app.q.put(('call', lambda l=label, i=image: self.fill(job, l, i)))

    def fill(self, job, label, image):
        if self.closed or job != self.job or not label.winfo_exists():
            return
        if image is None:
            label.configure(text='\u2013')
            return
        from PIL import ImageTk
        label.image = ImageTk.PhotoImage(image, master=self.win)
        label.configure(image=label.image, text='')

    def open(self, row):
        app = self.app
        wanted = (os.path.normcase(row['out']), row['id'])
        item = next((i for i, r in app.rows.items()
                     if (os.path.normcase(r.get('out', app.cfg['out'])), r.get('id')) == wanted), None)
        if item is None:
            self.hint.configure(text=self.t('qc_notlisted'))
            return
        app.sidebar.show('editor')
        app.tree.selection_set(item)
        app.tree.see(item)
        app.touch_up()
