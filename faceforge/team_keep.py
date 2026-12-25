"""What stays in a team folder after "whole team": asked before the start, carried out after a successful run.

The faces (<id>/) and the Screenshots folder always stay.  Only files the program wrote for the faces of this
run are removed, and only for a team whose faces were all built."""
import os
import shutil
import tkinter as tk
from tkinter import ttk

KINDS = ('previews', 'hair', 'info', 'logs', 'mini')


def extras(folder, ids, remove, root):
    """Existing files and folders of the chosen kinds.  root: the output folder itself (photos without a team),
    whose logs may belong to other runs and therefore stay."""
    found = []
    for pid in ids:
        names = {'previews': [pid + '_vorschau.png'],
                 'hair': [pid + '_haar_vorschlaege.png', os.path.join('_varianten', pid)],
                 'info': [pid + '_info.json'],
                 'mini': [os.path.join('minifaces', f'player_{pid}.dds')]}
        found += [os.path.join(folder, name) for kind in remove for name in names.get(kind, ())]
    logs = os.path.join(folder, 'logs')
    if 'logs' in remove and os.path.normcase(os.path.abspath(folder)) != os.path.normcase(os.path.abspath(root)) \
            and os.path.isdir(logs):
        found += [os.path.join(logs, name) for name in os.listdir(logs) if name.lower().endswith('.log')]
    return [path for path in found if os.path.exists(path)]


def clean(folder, ids, remove, root, screenshots=False):
    """Remove the chosen extras of one team.  Returns the number removed; nothing when a face is missing.
    screenshots: pictures were to be made, so the previews stay as long as the overview is not there."""
    if not all(os.path.isfile(os.path.join(folder, pid, '#Win', 'face.fpk')) for pid in ids):
        return 0
    remove = set(remove)
    if screenshots and not os.path.isfile(os.path.join(folder, 'Screenshots', 'squad_overview.png')):
        remove.discard('previews')
    removed = 0
    for path in extras(folder, ids, remove, root):
        try:
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            removed += 1
        except OSError:
            pass
    for name in ('logs', 'minifaces', '_varianten'):
        try:
            os.rmdir(os.path.join(folder, name))          # only when empty
        except OSError:
            pass
    return removed


def ask(app, remove):
    """Modal window before a team run.  Returns the kinds to remove afterwards, None when cancelled."""
    win = tk.Toplevel(app.root)
    win.title(app.t('tk_title'))
    win.transient(app.root)
    win.resizable(False, False)
    body = ttk.Frame(win, padding=12)
    body.pack(fill='both', expand=True)
    ttk.Label(body, text=app.t('tk_intro'), wraplength=520, justify='left').pack(anchor='w', pady=(0, 8))
    keep = {}
    for kind in KINDS:
        keep[kind] = tk.BooleanVar(win, kind not in remove)
        ttk.Checkbutton(body, text=app.t('tk_' + kind), variable=keep[kind]).pack(anchor='w', pady=2)
    answer = []
    bar = ttk.Frame(body)
    bar.pack(fill='x', pady=(12, 0))

    def start():
        answer.append([kind for kind in KINDS if not keep[kind].get()])
        win.destroy()

    ttk.Button(bar, text=app.t('tb_start'), style='Accent.TButton', command=start).pack(side='right')
    ttk.Button(bar, text=app.t('bp_cancel'), command=win.destroy).pack(side='right', padx=6)
    win.bind('<Escape>', lambda _: win.destroy())
    win.grab_set()
    app.root.wait_window(win)
    return answer[0] if answer else None
