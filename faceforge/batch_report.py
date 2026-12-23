"""After a batch by team: what was built, what was not, and why.  The list is also saved as a text file."""
import json
import os
import time
import tkinter as tk
from tkinter import ttk

from .photocheck import describe

BUILT, FAILED, STOPPED = 'built', 'failed', 'stopped'


def hints(folder, face_id):
    """Codes of what does not match the photo yet (<id>_info.json of a built face)."""
    try:
        with open(os.path.join(folder, f'{face_id}_info.json'), encoding='utf-8') as stream:
            return (json.load(stream).get('check') or {}).get('hints') or []
    except (OSError, ValueError, AttributeError):
        return []


def entries(plan, rows, t, lang):
    """One dict per planned photo; `plan` comes from team_batch.plan."""
    result = []
    for item, row, state, build, folder in plan:
        row = rows.get(item, row)
        notes = []
        if build:
            key = row.get('status_key')
            outcome = key if key == FAILED else BUILT if key == 'done' else STOPPED
            label = t('br_' + outcome)
            folder = row.get('out') or folder
            if outcome == FAILED and row.get('error'):
                notes.append(row['error'])
            if outcome == BUILT:
                notes += [t('hint_' + code) for code in hints(folder, row.get('id'))]
        else:
            outcome, label = state, t('tb_' + state)
        check = row.get('check')
        if check and check[1]:
            notes.append(f"{t('col_check')}: {describe(check[1], lang)}")
        result.append(dict(item=item, team=row.get('team', ''), name=row.get('name') or '', id=row.get('id') or '',
                           photo=os.path.basename(row.get('source_photo') or row.get('photo') or ''),
                           outcome=outcome, label=label, notes=notes, folder=folder))
    order = {FAILED: 0, STOPPED: 1}
    result.sort(key=lambda e: (order.get(e['outcome'], 2 if e['outcome'] != BUILT else 3),
                               e['team'].casefold(), e['name'].casefold()))
    return result


def as_text(found):
    lines = []
    for e in found:
        lines.append(f"{e['label']}\t{e['team']}\t{player(e)}\t{e['photo']}")
        lines += ['\t' + ' '.join(note.split()) for note in e['notes']]
    return '\n'.join(lines) + '\n'


def player(e):
    return f"{e['name']} ({e['id']})" if e['id'] else e['name']


def save(out, found):
    """The report file next to the faces, or '' when it cannot be written."""
    path = os.path.join(out, time.strftime('batch_report_%Y%m%d-%H%M%S.txt'))
    try:
        with open(path, 'w', encoding='utf-8') as stream:
            stream.write(as_text(found))
    except OSError:
        return ''
    return path


class BatchReport:
    def __init__(self, app, found, path, background='#101a2b', retry=None):
        """retry(items): build the failed ones again."""
        self.app, self.found = app, found
        t = app.t
        win = self.win = tk.Toplevel(app.root)
        win.title(t('br_title'))
        win.transient(app.root)
        win.configure(bg=background)
        win.geometry('780x520')
        body = ttk.Frame(win, padding=10)
        body.pack(fill='both', expand=True)
        counts = {}
        for e in found:
            counts[e['label']] = counts.get(e['label'], 0) + 1
        ttk.Label(body, text=' · '.join(f'{label}: {n}' for label, n in counts.items()),
                  wraplength=740, justify='left').pack(anchor='w')
        bottom = ttk.Frame(body)
        bottom.pack(side='bottom', fill='x', pady=(6, 0))
        ttk.Button(bottom, text=t('br_folder'), command=self.open_folder).pack(side='left')
        ttk.Button(bottom, text=t('br_show'), command=self.show_row).pack(side='left', padx=6)
        ttk.Button(bottom, text=t('help_close'), command=win.destroy).pack(side='right')
        failed = [e['item'] for e in found if e['outcome'] in (FAILED, STOPPED)]
        if failed and retry:
            ttk.Button(bottom, text=t('br_retry', n=len(failed)), style='Accent.TButton',
                       command=lambda: (win.destroy(), retry(failed))).pack(side='right', padx=6)
        if path:
            ttk.Label(body, text=t('br_saved', p=path), wraplength=740, justify='left').pack(side='bottom', anchor='w')
        self.detail = ttk.Label(body, wraplength=740, justify='left')
        self.detail.pack(side='bottom', anchor='w', fill='x', pady=4)
        area = ttk.Frame(body)
        area.pack(fill='both', expand=True, pady=(6, 0))
        tree = self.tree = ttk.Treeview(area, columns=('team', 'player', 'result'), show='headings')
        for column, key, width in (('team', 'col_team', 180), ('player', 'col_name', 330), ('result', 'col_status', 200)):
            tree.heading(column, text=t(key))
            tree.column(column, width=width)
        bar = ttk.Scrollbar(area, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        tree.pack(side='left', fill='both', expand=True)
        bar.pack(side='right', fill='y')
        tree.tag_configure(FAILED, foreground=app.grade_colors['bad'])
        for number, e in enumerate(found):
            tree.insert('', 'end', str(number), values=(e['team'], player(e), e['label']),
                        tags=(e['outcome'],))
        tree.bind('<<TreeviewSelect>>', lambda _e: self.describe())
        tree.bind('<Double-1>', lambda _e: self.open_folder())
        if found:
            tree.selection_set('0')

    def chosen(self):
        selection = self.tree.selection()
        return self.found[int(selection[0])] if selection else None

    def describe(self):
        e = self.chosen()
        self.detail.configure(text='\n'.join([e['photo']] + e['notes']) if e else '')

    def open_folder(self):
        e = self.chosen()
        if e:
            face = os.path.join(e['folder'], str(e['id']))
            target = face if os.path.isdir(face) else e['folder']
            if os.path.isdir(target):
                os.startfile(target)

    def show_row(self):
        e = self.chosen()
        if e and e['item'] in self.app.rows:
            self.app.tree.selection_set(e['item'])
            self.app.tree.see(e['item'])
            self.app.show_preview()
            self.app.root.lift()
