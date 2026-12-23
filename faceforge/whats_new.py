"""What changed in the installed version, read from CHANGELOG.md (always English) and shown once after an update."""
import os
import re
import tkinter as tk
from tkinter import ttk

CATEGORIES = ('New Features', 'Improvements', 'Performance', 'Bug Fixes', 'Technical Changes')
MISSING = 'No release notes are available for this version.'


def notes(path, version):
    """(date or '', [(category, [lines])]) of one version; empty when the file or the entry is missing."""
    try:
        with open(path, encoding='utf-8-sig', errors='replace') as stream:
            text = stream.read()
    except OSError:
        return '', []
    head = re.search(r'^# v%s(?![\w.-])(.*)$' % re.escape(version), text, re.M)
    if not head:
        return '', []
    date = re.search(r'\d{4}-\d{2}-\d{2}', head[1])
    body = re.split(r'^# ', text[head.end():], maxsplit=1, flags=re.M)[0]
    sections = {}
    current = None
    for line in body.splitlines():
        title = re.match(r'##\s+(.+?)\s*$', line)
        if title:
            current = title[1] if title[1] in CATEGORIES else None
        elif current and line.startswith('- '):
            sections.setdefault(current, []).append(line[2:].strip())
    return (date[0] if date else ''), [(name, sections[name]) for name in CATEGORIES if name in sections]


def due(cfg, version):
    """True once after an update.  A new installation (setup not finished yet) only remembers the version."""
    if cfg.get('changelog_seen') == version:
        return False
    cfg['changelog_seen'] = version
    return bool(cfg.get('setup_done'))


def system_info(version, models_folder):
    """Facts for a bug report, in English, without names or paths."""
    import platform
    from . import gpu_raster
    try:
        import numpy
        numpy_version = numpy.__version__
    except ImportError:
        numpy_version = 'missing'
    try:
        models = len([name for name in os.listdir(models_folder) if not name.startswith('.')])
    except OSError:
        models = 0
    return '\n'.join((f'Rappelz96 FaceandMoreCreationTool {version}', f'{platform.system()} {platform.release()} '
                      f'({platform.version()})', f'Python {platform.python_version()}, numpy {numpy_version}',
                      f'Graphics card for the 3D view: {gpu_raster.renderer_name() or "not used"}',
                      f'Files in the models folder: {models}'))


def show(root, title, close_text, path, version, colours):
    date, sections = notes(path, version)
    background, field, foreground = colours
    win = tk.Toplevel(root)
    win.title(title)
    win.configure(bg=background)
    win.transient(root)
    win.geometry('640x520')
    body = ttk.Frame(win, padding=18)
    body.pack(fill='both', expand=True)
    heading = f'Version {version}' + (f'  \u00b7  {date}' if date else '')
    ttk.Label(body, text=heading, style='HeadSub.TLabel').pack(anchor='w', pady=(0, 10))
    ttk.Button(body, text=close_text, command=win.destroy).pack(side='bottom', anchor='e', pady=(10, 0))
    text = tk.Text(body, wrap='word', bg=field, fg=foreground, font=('Segoe UI', 10), relief='flat', padx=10, pady=8)
    bar = ttk.Scrollbar(body, orient='vertical', command=text.yview)
    text.configure(yscrollcommand=bar.set)
    bar.pack(side='right', fill='y')
    text.pack(side='left', fill='both', expand=True)
    text.tag_configure('category', font=('Segoe UI Semibold', 11))
    for name, lines in sections:
        text.insert('end', name + '\n', 'category')
        text.insert('end', ''.join(f'\u2022 {line}\n' for line in lines) + '\n')
    if not sections:
        text.insert('end', MISSING)
    text.configure(state='disabled')
    win.bind('<Escape>', lambda _: win.destroy())
    return win
