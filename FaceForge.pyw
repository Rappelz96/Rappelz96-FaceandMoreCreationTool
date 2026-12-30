"""FaceForge beta: 3D faces for PES 2021 / Football Life from photos.

Window in German or English.  Photos of several players are imported at once,
the player ID comes from the file name or Player.bin where available; otherwise
FaceForge assigns an unused face ID, and all faces
are built one after the other with tools/photo2face.py.
"""
import json
import shutil
import os
import queue
import re
import subprocess
import sys
import threading
from functools import partial
import time
import tkinter as tk
import webbrowser
from tkinter import ttk, filedialog, messagebox, simpledialog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from faceforge.players import read_player_bin, search, from_filename  # noqa: E402

C_BG, C_PANEL, C_FIELD = '#1e1e1e', '#252526', '#303033'
C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = '#1683d8', '#66c5ff', '#f0f0f0', '#b5b5b5', '#414145'
from faceforge.pause import Gate
from faceforge.ui_style import PALETTES as THEME_PALETTES

DONATE_URL = 'https://www.paypal.com/paypalme/RobinWiedemann'
VERSION = '0.112.0'
FLAME_MODEL = os.path.join(HERE, 'models', 'flame2023_open.npz')
PHOTO_TYPES = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.dds', '.jng')
HAIR_PREVIEW_COUNTS = ('6', '24', '100')

from faceforge.texts import T, W, LANGS, LANG_DE  # noqa: E402
from faceforge import language  # noqa: E402
from faceforge.language import lang_label, LanguagePicker, lang_text  # noqa: E402
language.background = lambda: C_BG   # the picker follows the theme colour
from faceforge.options import (COLOURS, BEARDS, beard_labels, beard_label, beard_key, base_key,  # noqa: E402,F401
                               colour_labels, colour_label, colour_key)
from faceforge.settings import APP_NAME, SETTINGS, DEFAULTS, load_settings  # noqa: E402,F401
from faceforge import task_list  # noqa: E402
from faceforge import setup_wizard  # noqa: E402
from faceforge.setup_wizard import SetupWizard  # noqa: E402,F401


def flow(frame, gap=4):
    """Re-lay a row of side-by-side widgets so they wrap onto new lines
    instead of being cut off (long labels in some languages)."""
    kids = frame.pack_slaves()
    for k in kids:
        k.pack_forget()
    last = [0]

    def relay(e=None):
        w = frame.winfo_width()
        if w < 50 or w == last[0]:
            return
        last[0] = w
        x = y = rowh = 0
        for k in kids:
            kw, kh = k.winfo_reqwidth(), k.winfo_reqheight()
            if x and x + kw > w:
                x, y, rowh = 0, y + rowh + 2, 0
            k.place(x=x, y=y)
            x += kw + gap
            rowh = max(rowh, kh)
        frame.configure(height=y + rowh + 2)

    frame.configure(height=max((k.winfo_reqheight() for k in kids), default=24) + 2)
    frame.bind('<Configure>', relay)
    return frame


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_settings()
        from faceforge import performance
        self.pc_class = performance.detect_class(root.winfo_screenwidth())
        self.cfg['performance'] = performance.with_preset(self.cfg.get('performance'), self.pc_class)
        performance.apply(self.cfg['performance'])          # the 3D views read the quality and GPU settings from here
        self.players = {}
        self.rows = {}          # tree item -> {'photo','id','name','status'}
        self.q = queue.Queue()
        self.check_q = queue.Queue()
        threading.Thread(target=self.check_worker, daemon=True).start()
        self.worker = None
        self.stop_flag = threading.Event()
        self.procs, self.proc_lock = set(), threading.Lock()
        self.run_started = None
        self._update_check_running = False
        self.update_notice_version = None
        from faceforge.update_ui import UpdateUI
        self.updater = UpdateUI(self, HERE, VERSION)
        self.root.protocol('WM_DELETE_WINDOW', self.close_app)
        self._img = None
        self.timed_tasks = {}
        self.background = {}        # shown in the footer only; unlike timed_tasks it blocks nothing
        self.activity_percent = {}           # key -> (done, total) of tasks that know how far they are
        self._outcome = None                 # 'done' / 'failed', shown for a moment after the last task
        self._elapsed_after = None
        self._progress_spinning = False
        self._etas, self._eta_key = {}, None     # remaining-time estimates, see track_eta()
        root.bind_all('<F1>', lambda e: self.open_help())
        from faceforge.ui_style import apply_window_size
        apply_window_size(root, self.cfg.get('window_size', 'auto'), center=True)
        if self.cfg.get('window_size', 'auto') == 'auto':
            try:                                 # "automatic" fills the screen; restoring gives the size set above
                root.state('zoomed')
            except tk.TclError:                  # not every window system knows this state
                pass
        from faceforge.project_ui import ProjectManager
        self.projects = ProjectManager(self, os.path.join(HERE, 'Data', 'Projects'))
        self.build_ui()
        try:
            from faceforge import dropfiles
            dropfiles.enable(self.root, self.drop_paths)
        except ImportError:
            pass
        self.load_players()
        if self.cfg.get('setup_done'):
            root.after(250, self.restore_session)
            root.after(350, self.projects.recover)
        root.after(100, self.poll)
        if not self.cfg.get('setup_done'):
            root.after(300, self.open_wizard)
        else:
            root.after(1500, self.check_updates)
            root.after(900, self.start_whats_new)
            self.start_donate_prompt()

    def start_whats_new(self):
        """Once after an update: show what is new (never blocks the start)."""
        from faceforge import whats_new
        try:
            if whats_new.due(self.cfg, VERSION):
                self.persist_options()
                self.show_whats_new()
        except Exception:  # noqa: BLE001 (release notes must never stop the program)
            pass

    def show_whats_new(self):
        from faceforge import whats_new
        whats_new.show(self.root, self.t('whats_new'), self.t('help_close'), os.path.join(HERE, 'CHANGELOG.md'),
                       VERSION, (C_BG, C_FIELD, C_TEXT))

    def copy_system_info(self):
        from faceforge import whats_new
        text = whats_new.system_info(VERSION, os.path.join(HERE, 'models'))
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo(self.t('copy_sysinfo'), text, parent=self.root)

    def start_donate_prompt(self):
        """Count this start; once in a while (not on the first starts) show the gentle donation reminder."""
        from faceforge import donate_prompt
        try:
            donate_prompt.count_launch(self.cfg)
            self.persist_options()
            if donate_prompt.should_show(self.cfg):
                self.root.after(6000, self.show_donate_prompt)
        except Exception:  # noqa: BLE001 (a reminder must never stop the program from starting)
            pass

    def show_donate_prompt(self):
        from faceforge.donate_prompt_ui import DonatePrompt
        try:
            DonatePrompt(self.root, self.t, self.cfg, DONATE_URL, self.persist_options)
        except Exception:  # noqa: BLE001
            pass

    def open_wizard(self):
        def done(cfg):
            self.cfg.update(cfg)
            self.cfg.setdefault('changelog_seen', VERSION)
            json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            self.build_ui()
            self.load_players()
            self.root.after(1500, self.check_updates)
        SetupWizard(self, done)

    # ------------------------------------------------------------ helpers
    def t(self, key, **kw):
        s = lang_text(self.cfg['lang'], key, T)
        return s.format(**kw) if kw else s

    def set_beard_colour(self, key):
        self.beard_colour_var.set(colour_label(key, self.cfg['lang']))

    def set_hair_colour(self, key):
        self.colour_var.set(colour_label(key, self.cfg['lang']))

    def log(self, msg):
        self.logbox.configure(state='normal')
        self.logbox.insert('end', msg.rstrip() + '\n')
        self.logbox.see('end')
        self.logbox.configure(state='disabled')

    def use_base_head(self, folder):
        """Base head for the next faces, chosen in the comparison window: the folder's ID when it lies in one of the
        face folders, else its full path.  Saved at once.  Returns the text now shown in the 'Base head' box."""
        folder = os.path.abspath(folder)
        roots = [os.path.normcase(os.path.abspath(r)) for r in self.active_face_roots(self.cfg)]
        value = os.path.basename(folder) if os.path.normcase(os.path.dirname(folder)) in roots else folder
        self.base_var.set(value)
        self.persist_options()
        return value

    def persist_options(self):
        self.read_form()
        temporary = SETTINGS + '.tmp'
        with open(temporary, 'w', encoding='utf-8') as stream:
            json.dump(self.cfg, stream, indent=1, ensure_ascii=False)
        os.replace(temporary, SETTINGS)

    def close_app(self):
        if self.updater.active or self.updater.handing_off or (self.worker and self.worker.is_alive()):
            return
        projects = getattr(self, 'projects', None)
        if projects and projects.busy:
            return
        if projects and projects.active:
            projects.flush_then(lambda: None, lambda _: self._close_saved())
            return
        self._close_saved()

    SESSION_FILE = os.path.join(HERE, 'Data', 'session.json')

    def save_session(self):
        """Remember the photo list so it is back after the next start."""
        try:
            rows = []
            for item in self.tree.get_children():
                r = self.rows.get(item)
                if not r or r.get('project'):
                    continue
                rows.append({k: r[k] for k in ('source_photo', 'photo', 'id', 'name', 'out', 'status_key', 'sides', 'imported', 'match', 'team')
                             if k in r and r[k] not in (None, '')})
            os.makedirs(os.path.dirname(self.SESSION_FILE), exist_ok=True)
            tmp = self.SESSION_FILE + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump({'rows': rows}, f, indent=1, ensure_ascii=False)
            os.replace(tmp, self.SESSION_FILE)
        except Exception:
            pass

    def restore_session(self):
        if self.rows or not os.path.isfile(self.SESSION_FILE):
            return
        try:
            with open(self.SESSION_FILE, encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            return
        n = 0
        for r in data.get('rows', []):
            photo = r.get('source_photo') or r.get('photo')
            if not photo or not os.path.isfile(photo):
                continue
            before = set(self.rows)
            self.add_row(photo, str(r.get('id', '')), r.get('name', ''))
            for item in set(self.rows) - before:
                extra = {k: r[k] for k in ('out', 'status_key', 'imported', 'match', 'team') if k in r}
                self.rows[item].update(extra)
                if r.get('match'):
                    self.set_row(item, status=self.match_status(r.get('id'), r['match']))
                for side in r.get('sides', []):
                    if os.path.isfile(side):
                        self.attach_side(item, side)
                if r.get('status_key'):
                    self.set_row(item, status=self.t(r['status_key']))
                n += 1
        if n:
            self.log(self.t('session_restored', n=n))

    def _close_saved(self):
        self.save_session()
        self.persist_options()
        if self.projects.active:
            self.projects.active.release()
        self.root.destroy()

    def background_progress(self, key, text, done=0, total=0):
        """Work beside the user's own tasks (reading the library): the footer shows it while nothing else runs."""
        self.background[key] = (text, done, total)
        self._refresh_activity_state()

    def background_done(self, key):
        if self.background.pop(key, None):
            self._refresh_activity_state()

    def begin_activity(self, key, task):
        self.timed_tasks[key] = (task, time.monotonic())
        self._outcome = None
        self._refresh_activity_state()
        if self._elapsed_after is None:
            self.update_elapsed()

    def activity_progress(self, key, done, total):
        """A real count of a running task: the footer bar then shows the percentage."""
        if key in self.timed_tasks and total > 0:
            self.activity_percent[key] = (min(done, total), total)
            self.track_eta(key, done, total)
            self._refresh_activity_state()

    def outcome_text(self, ok):
        from faceforge.job_errors import _MESSAGES
        messages = _MESSAGES.get(self.cfg['lang'], _MESSAGES['en'])
        return '\u2713 ' + messages['finished'] if ok else '\u2717 ' + self.t('failed')

    def _forget_outcome(self, outcome):
        if self._outcome is outcome:
            self._outcome = None
            self._refresh_activity_state()

    def end_activity(self, key, ok=True):
        finished = self.timed_tasks.pop(key, None)
        self.activity_percent.pop(key, None)
        if finished and not key.startswith('photo_check:'):
            self._outcome = outcome = [self.outcome_text(ok)]
            self.root.after(8000, lambda: self._forget_outcome(outcome))
            self.log(outcome[0])
        self._refresh_activity_state()
        if self._elapsed_after is None:
            self.update_elapsed()

    def _refresh_activity_state(self):
        page = getattr(self, 'export_page', None)
        if page and page.progress.winfo_exists():
            page.set_running(any(key in ('manual_export', 'blender_export', 'blender_import')
                                 for key in self.timed_tasks))
        if not hasattr(self, 'progress') or not self.progress.winfo_exists():
            return
        task_list.refresh(self)
        if getattr(self, 'run_started', None) is not None:
            return
        keys = list(self.timed_tasks)
        background = getattr(self, 'background', None)
        if not keys and background:
            text, done, total = next(iter(background.values()))
            if self._progress_spinning:
                self.progress.stop()
                self._progress_spinning = False
            self.progress.configure(mode='determinate', maximum=1000, value=1000 * done / total if total else 0)
            self.status_lbl.configure(text=f'{text} {done}/{total}' if total else text)
            return
        counted = self.activity_percent.get(keys[0]) if len(keys) == 1 else None
        if keys and counted is None:
            self.status_lbl.configure(text=self.t('working'))
            if not self._progress_spinning and self.cfg.get('performance', {}).get('animations', True):
                self.progress.configure(mode='indeterminate')
                self.progress.start(12)
                self._progress_spinning = True
            return
        if self._progress_spinning:
            self.progress.stop()
            self._progress_spinning = False
        if counted:
            share = counted[0] / counted[1]
            self.progress.configure(mode='determinate', maximum=1000, value=1000 * share)
            self.status_lbl.configure(text=f"{self.t('working')} {int(100 * share)} %")
        else:
            self.progress.configure(mode='determinate', value=0)
            self.status_lbl.configure(text=self._outcome[0] if self._outcome else self.t('idle'))

    # ------------------------------------------------------------ layout
    def style(self):
        """Apply the shared FaceForge design system to the selected theme."""
        global C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE
        from faceforge.ui_style import apply
        theme = self.cfg.get('theme', 'cyber')
        C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = THEME_PALETTES.get(theme, THEME_PALETTES['cyber'])
        setup_wizard.set_colours(C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE)
        self.grade_colors = apply(self.root, theme)

    def header(self, parent=None):
        parent = parent or self.root
        h = ttk.Frame(parent, style='Head.TFrame', padding=(16, 5))
        h.pack(fill='x')
        self._header = h
        logo = os.path.join(HERE, 'assets', 'logo.png')
        if os.path.exists(logo):
            try:
                from PIL import Image, ImageTk
                im = Image.open(logo).convert('RGBA')
                im.thumbnail((64, 64))
                small = im.copy()
                small.thumbnail((34, 34))
                self._logo, self._logo_small = ImageTk.PhotoImage(im), ImageTk.PhotoImage(small)
                self._logo_label = ttk.Label(h, image=self._logo, style='Head.TLabel')
                self._logo_label.pack(side='left', padx=(0, 12))
            except Exception:                  # noqa: BLE001 (logo is decoration)
                pass
        txt = ttk.Frame(h, style='Head.TFrame')
        txt.pack(side='left')
        ttk.Label(txt, text='Rappelz96 FaceandMore CreationTool', style='Head.TLabel').pack(anchor='w')
        subtitle = ttk.Label(txt, text=self.t('title').split('– ')[-1], style='HeadSub.TLabel')
        subtitle.pack(anchor='w')
        right = ttk.Frame(h, style='Head.TFrame')
        right.pack(side='right', anchor='ne')
        badge = ttk.Label(right, text=VERSION, style='Badge.TLabel', justify='right')
        badge.pack(anchor='e')
        actions = ttk.Frame(right, style='Head.TFrame')
        actions.pack(anchor='e', pady=(3, 0))
        ttk.Button(actions, text=self.t('donate'), style='Donate.TButton',
                   command=lambda: webbrowser.open(DONATE_URL)).pack(side='left', padx=(0, 4))
        ttk.Button(actions, text=self.t('credits'), command=self.show_credits).pack(side='left')
        hint = ttk.Label(right, text=self.t('donate_hint'), style='HeadVer.TLabel')
        hint.pack(anchor='e')
        self._header_extras = (subtitle, hint), (badge, actions)
        if self.cfg.get('theme') in ('studio', 'studiodark', 'graphite'):
            tk.Frame(parent, height=1, bg=C_LINE).pack(fill='x')
        else:
            tk.Frame(parent, height=2, bg=C_ACCENT).pack(fill='x')

    def show_credits(self):
        win = tk.Toplevel(self.root)
        win.title(self.t('credits'))
        win.configure(bg=C_BG)
        win.transient(self.root)
        body = ttk.Frame(win, padding=20)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='Robin Wiedemann alias Rappelz96', style='HeadSub.TLabel').pack(pady=(0, 10))
        ttk.Button(body, text='Support: robin.wiedemann@protonmail.com',
                   command=lambda: webbrowser.open('mailto:robin.wiedemann@protonmail.com')).pack(pady=5)
        ttk.Label(body, text='Made in Germany with Love', style='Hint.TLabel').pack(pady=(10, 0))

    def build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(f"{APP_NAME}  ({VERSION})")
        self.style()
        self._main_scrollbar_visible = False
        self._main_hscrollbar_visible = False
        self._main_scroll_pending = False
        self._active_dimensions = None
        self.compact, self._intros, self._group_cards = False, [], []
        # Progress bar, status and timers live in a footer outside the scrolled
        # area, so they stay visible on every page and window size.  Packed first
        # so the bottom edge is reserved before the other widgets claim space.
        self.footer = ttk.Frame(self.root, padding=(12, 4, 12, 6))
        self.footer.pack(side='bottom', fill='x')
        self.progress = ttk.Progressbar(self.footer, mode='determinate', maximum=1000,
                                        style='Glow.Horizontal.TProgressbar')
        self.progress.pack(fill='x')
        status_row = ttk.Frame(self.footer)
        status_row.pack(fill='x', pady=(2, 0))
        self.elapsed_lbl = ttk.Label(status_row, text='', style='Hint.TLabel')
        self.elapsed_lbl.pack(side='right')
        self.status_lbl = ttk.Label(status_row, text=self.t('idle'), style='Status.TLabel')
        self.status_lbl.pack(side='left')
        self.update_notice = ttk.Button(status_row, command=self.open_update_settings)
        self.show_update_notice(self.update_notice_version)
        self.header(self.root)          # over the whole width, so logo and name sit at the very left
        self.sidebar_slot = ttk.Frame(self.root, style='Nav.TFrame')
        self.sidebar_slot.pack(side='left', fill='y')
        self.main_canvas = tk.Canvas(self.root, bg=C_BG, highlightthickness=0, yscrollincrement=24,
                                     xscrollincrement=24)
        # the vertical bar is always there, also full screen: it takes its place before the pages do
        self.main_vscroll = ttk.Scrollbar(self.root, orient='vertical', command=self.main_canvas.yview)
        self.main_vscroll.pack(side='right', fill='y')
        self.main_canvas.pack(side='left', fill='both', expand=True)
        self.main_hscroll = ttk.Scrollbar(self.root, orient='horizontal', command=self.main_canvas.xview)
        self.main_canvas.configure(yscrollcommand=self.main_vscroll.set, xscrollcommand=self.main_hscroll.set)
        self.main_content = ttk.Frame(self.main_canvas)
        self.main_window = self.main_canvas.create_window((0, 0), window=self.main_content, anchor='nw')
        self.main_content.bind('<Configure>', self._schedule_main_scroll)
        self.main_canvas.bind('<Configure>', self._resize_main_content)
        self.root.bind('<MouseWheel>', self._main_mousewheel)
        self.root.bind('<Shift-MouseWheel>', self._main_mousewheel)
        self.root.bind('<Button-4>', self._main_mousewheel)
        self.root.bind('<Button-5>', self._main_mousewheel)
        self.root.bind('<Shift-Button-4>', self._main_mousewheel)
        self.root.bind('<Shift-Button-5>', self._main_mousewheel)
        from faceforge.performance_ui import ResourceGraph
        self.resource_graph = ResourceGraph(self.main_content, self.t)
        nb = ttk.Notebook(self.main_content, style='Shell.TNotebook')
        nb.pack(fill='both', expand=True, padx=8, pady=4)
        keys = ('home', 'editor', 'assets', 'workspace', 'export', 'settings')
        pages = {key: ttk.Frame(nb) for key in keys}
        p, s, assets = pages['editor'], pages['settings'], pages['assets']
        self.project_notebook, self.project_photo_tab = nb, p
        if self.cfg.get('performance', {}).get('monitor'):
            self.resource_graph.pack(before=nb, fill='x', padx=12, pady=(2, 0))
        for key in keys:
            nb.add(pages[key])
        for key in keys:
            intro = ttk.Label(pages[key], text=self.t('ui_intro_' + key), style='Hint.TLabel',
                              padding=(10, 6), justify='left', wraplength=600)
            intro.pack(fill='x')
            self._intros.append(intro)
            intro.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))
        self.history_file = os.path.join(HERE, 'Data', 'export-history.json')
        from faceforge.pages import HomePage, WorkspacePage, ExportPage
        self.export_page = ExportPage(self, pages['export'])
        self.build_photos(p)
        self.build_export_options(self.export_page.options)
        self.build_settings(s)
        self.home_page = HomePage(self, pages['home'])
        self.home_page.version = VERSION
        projects = ttk.Frame(pages['home'])
        projects.pack(fill='both', expand=True)
        self.projects.build(projects)
        from faceforge.asset_browser import AssetBrowser
        self.asset_browser = AssetBrowser(self, assets, nb, p, HERE)
        self.asset_browser.frame.after(1200, lambda browser=self.asset_browser: browser.detect_packs('startup'))
        self.workspace_page = WorkspacePage(self, pages['workspace'])
        from faceforge.shell import Sidebar
        self.sidebar = Sidebar(self.sidebar_slot, self.t, nb, pages,
                               extras=(('\u2753', 'tut_btn', self.open_tutorial),),
                               top=(('one_click', self.one_click),))
        self.sidebar.pack(fill='y', expand=True)
        for number, key in enumerate(keys, 1):
            self.root.bind(f'<Control-Key-{number}>', lambda e, name=key: self.sidebar.show(name))
        self.root.bind('<Control-o>', lambda e: self.quick_add())
        nb.bind('<<NotebookTabChanged>>', self.refresh_page, add='+')
        nb.bind('<<NotebookTabChanged>>', self._schedule_main_scroll, add='+')
        self.root.after(800, self.refresh_page)
        from faceforge.ui_style import fit_texts
        fit_texts(self.root)
        self._schedule_main_scroll()

    def refresh_page(self, _event=None):
        if not hasattr(self, 'sidebar') or not self.sidebar.winfo_exists():
            return
        from faceforge.ui_style import fit_texts
        fit_texts(self.project_notebook)
        page = {'home': self.home_page, 'workspace': self.workspace_page,
                'export': self.export_page}.get(self.sidebar.current())
        if page:
            page.refresh()
            self._schedule_main_scroll()

    def drop_paths(self, paths):
        """Photos or folders dragged from Explorer onto the window."""
        photos = []
        for path in paths:
            if os.path.isdir(path):
                photos += [os.path.join(path, fn) for fn in sorted(os.listdir(path)) if fn.lower().endswith(PHOTO_TYPES)]
            elif path.lower().endswith(PHOTO_TYPES):
                photos.append(path)
        if not photos:
            self.log(self.t('drop_none'))
            return
        self.sidebar.show('editor')
        for path in sorted(photos, key=lambda p: any(w in self.SIDE_WORDS for w in self._name_words(p))):
            self.add_row(os.path.normpath(path))
        self.log(self.t('drop_added', n=len(photos)))

    def quick_add(self):
        self.sidebar.show('editor')
        self.add_files()

    def quick_new_project(self):
        self.projects.create()

    def missing_setup(self):
        missing = []
        if not os.path.isfile(self.cfg.get('player_bin', '')):
            missing.append('Player.bin')
        if not os.path.isfile(os.path.join(HERE, 'models', 'face_landmarker.task')):
            missing.append('face_landmarker.task')
        if not any(os.path.isdir(folder) for folder in self.cfg.get('faces', [])):
            missing.append(self.t('ui_cat_faces'))
        return missing

    def _resize_main_content(self, event=None):
        if not hasattr(self, 'main_canvas') or not hasattr(self, 'main_window'):
            return
        # header and page area together: the sum does not change when the header gets tighter, so it cannot flip
        self.apply_density(self.main_canvas.winfo_height() + self._header.winfo_height())
        width = self.main_content.winfo_reqwidth()
        if not self._main_hscrollbar_visible:
            width = max(width, self.main_canvas.winfo_width())
        self.main_canvas.itemconfigure(self.main_window, width=max(1, width))
        self._schedule_main_scroll()

    def apply_density(self, height):
        """Lay the window out tighter while it is low, so that the pages need no scrolling."""
        from faceforge import ui_style
        compact = 100 < height < ui_style.COMPACT_BELOW
        if compact == self.compact or not hasattr(self, 'export_page'):
            return
        self.compact = compact
        below, (badge, actions) = self._header_extras
        for widget in below:
            ui_style.shown(widget, not compact)
        ui_style.shown(badge, not compact, before=actions)
        if hasattr(self, '_logo_label'):
            self._logo_label.configure(image=self._logo_small if compact else self._logo)
        for intro in self._intros:
            others = [child for child in intro.master.pack_slaves() if child is not intro]
            ui_style.shown(intro, not compact, **({'before': others[0]} if others else {}))
        ui_style.side_titles(self._group_cards, compact)
        ui_style.side_titles([self.home_page.diag_card], compact)
        self.home_page.diag_card.configure(padding=3 if compact else 8)
        self.export_page.history.configure(height=2 if compact else 3)
        self.export_page.faces.canvas.configure(height=80 if compact else 110)
        if getattr(self, 'sidebar', None) and self.sidebar.current() == 'home':
            self.home_page.refresh()
        self._active_dimensions = None
        self._schedule_main_scroll()

    def _watch_page_size(self):
        """A page can grow while its place stays the same (a preview picture appears); full screen nothing else
        would notice, and the bottom of the page could not be scrolled to."""
        notebook = getattr(self, 'project_notebook', None)
        if notebook is None or not notebook.select():
            return
        page = notebook.nametowidget(notebook.select())
        if (page.winfo_reqwidth(), page.winfo_reqheight()) != getattr(self, '_active_dimensions', None):
            self._schedule_main_scroll()

    def _schedule_main_scroll(self, event=None):
        if getattr(self, '_main_scroll_pending', False) or not hasattr(self, 'main_canvas'):
            return
        self._main_scroll_pending = True
        self.root.after_idle(self._update_main_scroll)

    def _update_main_scroll(self):
        self._main_scroll_pending = False
        if not self.main_canvas.winfo_exists():
            return
        self.root.update_idletasks()
        # Notebook normally requests the largest hidden tab; size it to the active one.
        nb = self.project_notebook
        active = nb.nametowidget(nb.select()) if nb.select() else None
        if active is not None:
            dimensions = (active.winfo_reqwidth(), active.winfo_reqheight())
            if getattr(self, '_active_dimensions', None) != dimensions:
                self._active_dimensions = dimensions
                nb.configure(width=dimensions[0], height=dimensions[1])
                self.root.update_idletasks()
        req_w, req_h = self.main_content.winfo_reqwidth(), self.main_content.winfo_reqheight()
        vis_w, vis_h = self.main_canvas.winfo_width(), self.main_canvas.winfo_height()
        show_h = req_w > vis_w + 2
        show_v = req_h > vis_h + 2
        if show_h != self._main_hscrollbar_visible or show_v != self._main_scrollbar_visible:
            self._main_hscrollbar_visible, self._main_scrollbar_visible = show_h, show_v
            if show_h:
                self.main_hscroll.pack(side='bottom', fill='x')
            else:
                self.main_hscroll.pack_forget()
            self._schedule_main_scroll()
            return
        width, height = max(req_w, vis_w), max(req_h, vis_h)
        self.main_canvas.itemconfigure(self.main_window, width=width, height=height)
        self.main_canvas.configure(scrollregion=(0, 0, width, height))
        if not show_h:
            self.main_canvas.xview_moveto(0)
        if not show_v:
            self.main_canvas.yview_moveto(0)

    def _main_mousewheel(self, event):
        shift = bool(event.state & 0x0001)
        horizontal = shift or getattr(event, 'num', None) in (6, 7)
        visible = self._main_hscrollbar_visible if horizontal else self._main_scrollbar_visible
        if not visible:
            return
        num = getattr(event, 'num', None)
        if num in (4, 6):
            amount = -3
        elif num in (5, 7):
            amount = 3
        else:
            amount = -int(event.delta / 120) if event.delta else 0
        if amount:
            self.main_canvas.xview_scroll(amount, 'units') if horizontal else self.main_canvas.yview_scroll(amount, 'units')
            return 'break'

    def build_photos(self, f):
        bar = ttk.Frame(f, style='Toolbar.TFrame', padding=3)
        bar.pack(fill='x', pady=(4, 2))
        def button(key, cmd):
            ttk.Button(bar, text=self.t(key), command=cmd).pack(side='left', padx=2)

        def group(key, entries):
            """One button that opens the related commands as a menu, so that the bar stays in one row."""
            opener = ttk.Menubutton(bar, text=self.t(key))
            menu = tk.Menu(opener, tearoff=False)
            for label, cmd in entries:
                menu.add_command(label=self.t(label), command=cmd)
            opener.configure(menu=menu)
            opener.pack(side='left', padx=2)

        group('menu_add_photos', (('add_files', self.add_files), ('add_folder', self.add_folder),
                              ('photo_sources', self.open_photo_sources), ('import_output', self.import_output),
                              ('batch', self.batch)))
        group('menu_edit_photo', (('add_side', self.add_side), ('optimize_img', self.optimize_image),
                                ('pt_title', self.photo_tools)))
        button('find_id', self.find_player)
        button('remove', self.remove_sel)
        button('clear', self.clear)
        ttk.Label(bar, text=self.t('edit_hint'), style='Hint.TLabel').pack(side='left', padx=4)
        flow(bar)

        from faceforge.ui_style import column_width
        mid = ttk.PanedWindow(f, orient='horizontal')
        mid.pack(fill='both', expand=True)
        left = ttk.Frame(mid)
        cols = ('photo', 'id', 'name', 'team', 'check', 'status')
        self.tree = ttk.Treeview(left, columns=cols, show='headings', selectmode='extended', height=5)
        for c, wdt in zip(cols, (150, 60, 140, 70, 80, 130)):
            self.tree.heading(c, text=self.t('col_' + c))
            self.tree.column(c, width=column_width(f, wdt), anchor='w')
        sb = ttk.Scrollbar(left, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(left, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='left', fill='y')
        hsb.pack(side='bottom', fill='x')
        self.tree.bind('<Double-1>', self.edit_row)
        self.tree.bind('<<TreeviewSelect>>', lambda e: self.show_preview())
        self.tree.bind('<Delete>', lambda e: self.remove_sel())
        self.tree.bind('<Control-v>', lambda e: self.paste_photo())
        menu = tk.Menu(self.tree, tearoff=False)
        for key, command in (('touchup', self.touch_up), ('build_sel', lambda: self.start(True)),
                             ('find_id', self.find_player), ('fteam_assign', self.assign_team),
                             ('bp_menu', self.apply_profile_to_selected),
                             ('open_out', self.open_out),
                             ('remove', self.remove_sel)):
            menu.add_command(label=self.t(key), command=command)

        def context(event):
            item = self.tree.identify_row(event.y)
            if not item:
                return
            if item not in self.tree.selection():
                self.tree.selection_set(item)
            menu.tk_popup(event.x_root, event.y_root)
        self.tree.bind('<Button-3>', context)
        from faceforge.ui_style import configure_row_stripes
        configure_row_stripes(self.tree)
        self.tree.tag_configure('good', foreground=self.grade_colors['good'])
        self.tree.tag_configure('ok', foreground=self.grade_colors['ok'])
        self.tree.tag_configure('bad', foreground=self.grade_colors['bad'])
        mid.add(left, weight=3)
        right = ttk.LabelFrame(mid, text=self.t('preview'))
        pbar = ttk.Frame(right)
        pbar.pack(fill='x', padx=4, pady=(2, 0))
        self.pv_mode = tk.StringVar(value='cmp')
        self.pv_light = tk.DoubleVar(value=0)
        self.pv_guides = tk.BooleanVar(value=False)
        self._guides = {}
        ttk.Checkbutton(pbar, text=self.t('pv_guides'), variable=self.pv_guides,
                        command=self.show_preview).pack(side='left')
        self.prev = ttk.Label(right, text=self.t('no_preview'), anchor='center')
        self.prev.pack(fill='both', expand=True)
        self.check_lbl = ttk.Label(right, text='', wraplength=380, justify='left')
        self.check_lbl.pack(fill='x', padx=6, pady=(2, 0))
        ttk.Label(right, text=self.t('q_hint'), style='Hint.TLabel', wraplength=380,
                  justify='left').pack(fill='x', padx=6, pady=(2, 6))
        mid.add(right, weight=2)
        for item, r in list(self.rows.items()):          # language switch: refill
            self.rows.pop(item)
            self.add_row(r['photo'], r['id'], r['name'], r['status'], r.get('check'))
            new_item = next(it for it, row in self.rows.items() if row['photo'] == r['photo'])
            self.rows[new_item].update({k: r[k] for k in ('out', 'status_key', 'source_photo', 'project', 'match', 'team') if k in r})
            if r.get('project'):
                self.projects.item = new_item
            if r.get('status_key'):
                self.set_row(new_item, status=self.t(r['status_key']))
            if r.get('sides'):
                new = next(it for it, x in self.rows.items() if x['photo'] == r['photo'])
                self.rows[new]['sides'] = list(r['sides'])
                self.set_row(new)

        groups = ttk.Frame(f)
        groups.pack(fill='x', pady=4)
        from faceforge.shell import card
        rows = {}
        for key in ('base', 'hair', 'shape', 'output'):
            outer, body = card(groups, self.t('ui_group_' + key))
            outer.pack(fill='x', pady=2)
            rows[key] = body
            self._group_cards.append(outer)
        style = ttk.Style(f)
        panel = style.lookup('Panel.TFrame', 'background')
        style.configure('Card.TCheckbutton', background=panel)
        style.map('Card.TCheckbutton', background=[('active', panel)],
                  indicatorbackground=[('selected', C_ACCENT)])
        opt = rows['base']
        ttk.Label(opt, text=self.t('base')).pack(side='left')
        self.base_var = tk.StringVar(value=self.t('base_auto') if self.cfg['base'] == 'auto' else self.cfg['base'])
        ttk.Combobox(opt, textvariable=self.base_var, width=11,
                     values=(self.t('base_auto'), '196381')).pack(side='left', padx=(2, 12))
        # free team fields: the team ID (and name) typed here goes to the faces marked in the list
        ttk.Label(opt, text=self.t('fteam_id')).pack(side='left')
        self.team_id_var, self.team_name_var = tk.StringVar(), tk.StringVar()
        team_id_entry = ttk.Entry(opt, textvariable=self.team_id_var, width=9)
        team_id_entry.pack(side='left', padx=(2, 6))
        ttk.Label(opt, text=self.t('fteam_name')).pack(side='left')
        team_name_entry = ttk.Entry(opt, textvariable=self.team_name_var, width=18)
        team_name_entry.pack(side='left', padx=(2, 4))
        ttk.Button(opt, text=self.t('take'), width=8, command=self.apply_team_fields).pack(side='left', padx=(0, 12))
        for entry in (team_id_entry, team_name_entry):
            entry.bind('<Return>', lambda _e: self.apply_team_fields())
        from faceforge import photo_compare_ui
        photo_compare_ui.use_head = self.use_base_head
        opt = rows['hair']
        ttk.Label(opt, text=self.t('hair'), style='Panel.TLabel').pack(side='left')
        self.hair_var = tk.StringVar(value={'auto': self.t('hair_auto'), 'buzz': self.t('hair_buzz'), 'tail': self.t('hair_tail'), 'bald': self.t('hair_bald'), 'undercut': self.t('hair_undercut'), '': self.t('hair_base')}
                                     .get(self.cfg['hair'], self.cfg['hair']))
        ttk.Combobox(opt, textvariable=self.hair_var, width=16,
                     values=(self.t('hair_auto'), self.t('hair_buzz'), self.t('hair_tail'), self.t('hair_undercut'), self.t('hair_bald'), self.t('hair_base'))).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('colour')).pack(side='left')
        self.colour_var = tk.StringVar(value=colour_label(self.cfg.get('hair_colour', ''), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.colour_var, width=12, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('dbeard')).pack(side='left')
        self.dbeard_var = tk.StringVar(value=beard_label(self.cfg.get('donor_beard', 'auto'), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.dbeard_var, width=11, state='readonly',
                     values=beard_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('pack_beard_colour')).pack(side='left')
        self.beard_colour_var = tk.StringVar(value=colour_label(self.cfg.get('beard_colour', ''), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.beard_colour_var, width=12, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        self.rec_var = tk.BooleanVar(value=self.cfg['recolour'])
        ttk.Checkbutton(opt, text=self.t('recolour'), variable=self.rec_var).pack(side='left', padx=4)
        self.own_hair_var = tk.BooleanVar(value=self.cfg.get('own_hair', True))
        ttk.Checkbutton(opt, text=self.t('own_hair'), variable=self.own_hair_var).pack(side='left', padx=4)
        ttk.Label(opt, text=self.t('scalp_mode')).pack(side='left')
        self.scalp_labels = {self.t('scalp_' + key): key for key in ('auto', 'donor', 'photo')}
        scalp_key = self.cfg.get('scalp_mode', 'auto')
        self.scalp_var = tk.StringVar(value=self.t('scalp_' + scalp_key)
                                      if scalp_key in self.scalp_labels.values() else self.t('scalp_auto'))
        ttk.Combobox(opt, textvariable=self.scalp_var, values=list(self.scalp_labels),
                     width=20, state='readonly').pack(side='left', padx=(2, 12))
        opt = rows['shape']
        self.shape_var = tk.BooleanVar(value=self.cfg['reshape'])
        ttk.Checkbutton(opt, text=self.t('reshape'), variable=self.shape_var).pack(side='left', padx=4)
        self.flame_var = tk.BooleanVar(value=self.cfg.get('use_flame', False) and os.path.isfile(FLAME_MODEL))
        self.flame_check = ttk.Checkbutton(opt, text=self.t('flame_fit'), variable=self.flame_var,
                                          command=self.persist_options)
        self.flame_check.pack(side='left', padx=4)
        if not os.path.isfile(FLAME_MODEL):
            self.flame_check.state(['disabled'])
        self.geometry_light_var = tk.BooleanVar(value=self.cfg.get('geometry_light', False))
        ttk.Checkbutton(opt, text=self.t('geometry_light'), variable=self.geometry_light_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.skin_even_var = tk.BooleanVar(value=self.cfg.get('skin_even', True))
        ttk.Checkbutton(opt, text=self.t('skin_even'), variable=self.skin_even_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.skin_smooth_var = tk.BooleanVar(value=self.cfg.get('skin_smooth', False))
        ttk.Checkbutton(opt, text=self.t('skin_smooth'), variable=self.skin_smooth_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.eye_rings_var = tk.BooleanVar(value=self.cfg.get('eye_rings', False))
        ttk.Checkbutton(opt, text=self.t('eye_rings'), variable=self.eye_rings_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.skin_fit_var = tk.BooleanVar(value=self.cfg.get('skin_fit', True))
        ttk.Checkbutton(opt, text=self.t('skin_fit'), variable=self.skin_fit_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.brow_soften_var = tk.BooleanVar(value=self.cfg.get('brow_soften', True))
        ttk.Checkbutton(opt, text=self.t('brow_soften'), variable=self.brow_soften_var,
                        command=self.persist_options).pack(side='left', padx=4)
        opt = rows['output']
        self.best_of_var = tk.BooleanVar(value=self.cfg.get('best_of', False))
        ttk.Checkbutton(opt, text=self.t('best_of'), variable=self.best_of_var,
                        command=self.persist_options).pack(side='left', padx=4)
        self.render_result_var = tk.BooleanVar(value=self.cfg.get('render_result', False))
        self.render_hair_var = tk.BooleanVar(value=self.cfg.get('render_hair', False))
        for key, variable in (('render_result', self.render_result_var), ('render_hair', self.render_hair_var)):
            ttk.Checkbutton(opt, text=self.t(key), variable=variable, command=self.persist_options).pack(side='left', padx=4)
        self.mini_var = tk.BooleanVar(value=self.cfg.get('miniface', True))
        ttk.Checkbutton(opt, text=self.t('miniface'), variable=self.mini_var).pack(side='left', padx=4)
        ttk.Label(opt, text=self.t('hair_preview_count')).pack(side='left', padx=(6, 2))
        count = str(self.cfg.get('hair_previews', 24))
        self.hair_preview_var = tk.StringVar(value=count if count in HAIR_PREVIEW_COUNTS else '24')
        ttk.Combobox(opt, textvariable=self.hair_preview_var, values=HAIR_PREVIEW_COUNTS,
                     width=4, state='readonly').pack(side='left', padx=(0, 4))
        for body in rows.values():
            for child in body.winfo_children():
                if isinstance(child, ttk.Checkbutton):
                    child.configure(style='Card.TCheckbutton')
                elif isinstance(child, ttk.Label):
                    child.configure(style='Panel.TLabel')
            flow(body)

        act = ttk.Frame(f)
        act.pack(fill='x', pady=2)
        ttk.Button(act, text=self.t('build'), style='Accent.TButton',
                   command=lambda: self.start(False)).pack(side='left', padx=2)
        ttk.Button(act, text=self.t('build_sel'), command=lambda: self.start(True)).pack(side='left', padx=2)
        self.gate = Gate()
        self.pause_button = ttk.Button(act, text=self.t('pa_pause'), command=self.toggle_pause)
        self.pause_button.pack(side='left', padx=2)
        ttk.Button(act, text=self.t('stop'), style='Danger.TButton', command=self.stop).pack(side='left', padx=2)
        self.shutdown_var = tk.BooleanVar(value=False)  # never saved: off at every start
        ttk.Checkbutton(act, text=self.t('shutdown_after'), variable=self.shutdown_var).pack(side='left', padx=4)
        ttk.Button(act, text=self.t('touchup'), style='Accent.TButton',
                   command=self.touch_up).pack(side='left', padx=(14, 2))
        flow(act)

        note = ttk.Label(f, text=self.t('beta_note') + '  ' + self.t('install_hint'), style='Note.TLabel')
        note.pack(fill='x', pady=(2, 0))
        from faceforge.ui_style import wrapping
        wrapping(note)

        self.logbox = tk.Text(f, height=3, state='disabled', font=('Consolas', 9), bg=C_FIELD, fg=C_TEXT,
                              insertbackground=C_TEXT, relief='flat', highlightthickness=1,
                              highlightbackground=C_LINE)
        self.logbox.pack(fill='x', pady=(4, 0))

    def build_export_options(self, parent):
        from faceforge.shell import card
        outer, ex = card(parent, self.t('export_dir').rstrip(':'))
        outer.pack(fill='x', padx=8)
        ex.columnconfigure(1, weight=1)
        ttk.Label(ex, text=self.t('export_dir'), style='Panel.TLabel').grid(row=0, column=0, sticky='w', pady=2)
        self.export_var = tk.StringVar(value=self.cfg.get('export_dir', ''))
        ttk.Entry(ex, textvariable=self.export_var).grid(row=0, column=1, sticky='ew')
        ttk.Button(ex, text=self.t('browse'), command=lambda: self._pick_dir(self.export_var)).grid(row=0, column=2, padx=2)
        ttk.Label(ex, text=self.t('export_hint') + '\n' + self.t('export_help'), style='CardHint.TLabel',
                  wraplength=900, justify='left').grid(row=1, column=1, sticky='w')
        ttk.Label(ex, text=self.t('layout'), style='Panel.TLabel').grid(row=2, column=0, sticky='w', pady=2)
        self.layout_var = tk.StringVar(value=self.t('layout_' + self.cfg.get('layout', 'C')))
        ttk.Combobox(ex, textvariable=self.layout_var, state='readonly', width=60,
                     values=[self.t('layout_' + k) for k in 'ABCD']).grid(row=2, column=1, sticky='w')
        ttk.Label(ex, text=self.t('sider_dir'), style='Panel.TLabel').grid(row=3, column=0, sticky='w', pady=2)
        self.sider_var = tk.StringVar(value=self.cfg.get('sider_dir', '') or self.guess_sider())
        ttk.Entry(ex, textvariable=self.sider_var).grid(row=3, column=1, sticky='ew')
        ttk.Button(ex, text=self.t('browse'), command=lambda: self._pick_dir(self.sider_var)).grid(row=3, column=2, padx=2)
        self.team_folders_var = tk.BooleanVar(value=bool(self.cfg.get('team_folders')))
        ttk.Checkbutton(ex, text=self.t('fteam_folders'), variable=self.team_folders_var).grid(
            row=4, column=1, sticky='w', pady=(4, 0))
        ttk.Button(ex, text=self.t('save'), command=self.persist_options).grid(row=5, column=1, sticky='w',
                                                                               pady=(8, 0))

    def build_settings(self, f):
        explain = ttk.Label(f, style='Note.TLabel', padding=(10, 0), justify='left', wraplength=600)
        explain.pack(fill='x')
        explain.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))
        categories = ttk.Notebook(f)
        self.settings_tabs = categories
        categories.pack(fill='both', expand=True, padx=4, pady=4)
        tabs = {key: ttk.Frame(categories, padding=10) for key in
                ('general', 'paths', 'packs', 'performance', 'program')}
        for key, frame in tabs.items():
            categories.add(frame, text=self.t('pack_title' if key == 'packs' else 'ui_cat_' + key))
        names = list(tabs)
        def describe(_event=None):
            explain.configure(text=self.t('ui_sub_' + names[categories.index('current')]))
        categories.bind('<<NotebookTabChanged>>', describe)
        describe()
        g = tabs['paths']
        g.columnconfigure(1, weight=1)
        general = tabs['general']
        general.columnconfigure(1, weight=1)
        ttk.Label(general, text=self.t('lang')).grid(row=0, column=0, sticky='w', pady=4)
        self.lang_picker = LanguagePicker(general, self.cfg['lang'], self.switch_lang, width=30)
        self.lang_picker.grid(row=0, column=1, sticky='w')

        ttk.Label(g, text=self.t('player_bin')).grid(row=1, column=0, sticky='w', pady=4)
        self.pb_var = tk.StringVar(value=self.cfg['player_bin'])
        ttk.Entry(g, textvariable=self.pb_var).grid(row=1, column=1, sticky='ew')
        ttk.Button(g, text=self.t('browse'), command=self.pick_player_bin).grid(row=1, column=2, padx=2)
        ttk.Button(g, text=self.t('player_bin_std'),
                   command=lambda: self.pb_var.set(DEFAULTS['player_bin'])).grid(row=1, column=3, padx=2)

        ttk.Label(g, text=self.t('out')).grid(row=2, column=0, sticky='w', pady=4)
        self.out_var = tk.StringVar(value=self.cfg['out'])
        ttk.Entry(g, textvariable=self.out_var).grid(row=2, column=1, sticky='ew')
        ttk.Button(g, text=self.t('browse'), command=lambda: self._pick_dir(self.out_var)).grid(row=2, column=2)

        ttk.Label(g, text=self.t('faces')).grid(row=4, column=0, columnspan=3, sticky='w', pady=(10, 2))
        ttk.Button(g, text=self.t('browse'), command=self.pick_face_folder).grid(row=4, column=3, sticky='e', padx=2)
        faces_frame = ttk.Frame(g)
        faces_frame.grid(row=5, column=0, columnspan=4, sticky='ew')
        self.faces_box = tk.Text(faces_frame, height=3, bg=C_FIELD, fg=C_TEXT, insertbackground=C_TEXT, relief='flat',
                                 highlightthickness=1, highlightbackground=C_LINE)
        faces_scroll = ttk.Scrollbar(faces_frame, command=self.faces_box.yview)
        def faces_scrolled(first, last):
            faces_scroll.set(first, last)
            if float(first) > 0 or float(last) < 1:
                if not faces_scroll.winfo_manager():
                    faces_scroll.pack(side='right', fill='y')
            elif faces_scroll.winfo_manager():
                faces_scroll.pack_forget()
        self.faces_box.configure(yscrollcommand=faces_scrolled)
        self.faces_box.pack(side='left', expand=True, fill='both')
        self.faces_box.insert('1.0', '\n'.join(self.cfg['faces']))
        ttk.Label(general, text=self.t('theme')).grid(row=1, column=0, sticky='w', pady=(10, 2))
        theme_keys = ('graphite', 'cyber', 'studio', 'studiodark', 'original', 'dark', 'light')
        self.theme_labels = {self.t('theme_' + k): k for k in theme_keys}
        selected_theme = self.cfg.get('theme', 'cyber')
        if selected_theme not in theme_keys:
            selected_theme = 'cyber'
        self.theme_var = tk.StringVar(value=self.t('theme_' + selected_theme))
        theme_cb = ttk.Combobox(general, textvariable=self.theme_var, state='readonly', width=28,
                                values=list(self.theme_labels))
        theme_cb.grid(row=1, column=1, sticky='w', pady=(10, 2))
        theme_cb.bind('<<ComboboxSelected>>', lambda e: self.switch_theme())
        ttk.Button(g, text=self.t('audit_faces'), command=self.audit_face_folders).grid(row=7, column=0,
                                                                                         sticky='w', pady=(8, 2))
        ttk.Label(g, text=self.t('audit_hint'), style='Hint.TLabel', wraplength=650,
                  justify='left').grid(row=7, column=1, columnspan=3, sticky='w')
        ttk.Label(g, text=self.t('memory_limit')).grid(row=8, column=0, sticky='w', pady=(10, 2))
        memory_keys = ('dynamic', '2', '4', '6', '8', '16')
        self.memory_labels = {self.t('memory_' + k): k for k in memory_keys}
        selected_memory = str(self.cfg.get('memory_limit_gb', 'dynamic'))
        if selected_memory not in memory_keys:
            selected_memory = 'dynamic'
        self.memory_var = tk.StringVar(value=self.t('memory_' + selected_memory))
        ttk.Combobox(g, textvariable=self.memory_var, state='readonly', width=22,
                     values=list(self.memory_labels)).grid(row=8, column=1, sticky='w', pady=(10, 2))
        ttk.Label(g, text=self.t('memory_hint'), style='Hint.TLabel', wraplength=650,
                  justify='left').grid(row=9, column=1, columnspan=3, sticky='w')
        self.sound_var = tk.BooleanVar(value=self.cfg.get('sound', True))
        ttk.Checkbutton(general, text=self.t('sound'), variable=self.sound_var).grid(row=10, column=0, columnspan=2,
                                                                                     sticky='w', pady=(12, 2))
        ttk.Label(general, text=self.t('sound_file')).grid(row=11, column=0, columnspan=4, sticky='w')
        self.sound_file_var = tk.StringVar(value=self.cfg.get('sound_file', ''))
        ttk.Entry(general, textvariable=self.sound_file_var).grid(row=12, column=0, columnspan=2, sticky='ew')
        ttk.Button(general, text=self.t('browse'), command=lambda: self.sound_file_var.set(
            filedialog.askopenfilename(filetypes=[('WAV', '*.wav')]) or self.sound_file_var.get())
        ).grid(row=12, column=2, padx=2)
        ttk.Button(general, text=self.t('sound_test'), command=lambda: (self.read_form(), self.play_jingle(True))
                   ).grid(row=12, column=3, padx=2)
        footer = ttk.Frame(f)
        footer.pack(fill='x', padx=8, pady=6)
        ttk.Button(footer, text=self.t('save'), style='Accent.TButton', command=self.save_settings).pack(side='left')
        self.set_status = ttk.Label(footer, text='')
        self.set_status.pack(side='left', padx=8)
        from faceforge.face_packs import DEFAULTS as PACK_DEFAULTS
        pack = ttk.Frame(tabs['packs'])
        pack.pack(anchor='nw')
        values = dict(PACK_DEFAULTS, **self.cfg.get('face_packs', {}))
        self.pack_vars = {}
        for index, key in enumerate(k for k, value in PACK_DEFAULTS.items() if isinstance(value, bool)):
            variable = tk.BooleanVar(value=values[key])
            self.pack_vars[key] = variable
            label = 'pack_confirm_setting' if key == 'confirm' else 'pack_' + key
            ttk.Checkbutton(pack, text=self.t(label), variable=variable).grid(row=index // 2, column=index % 2, sticky='w')
        self.pack_modes = {self.t('pack_' + key): key for key in ('all', 'new', 'manual')}
        self.pack_mode_var = tk.StringVar(value=self.t('pack_' + values.get('mode', 'manual')))
        ttk.Label(pack, text=self.t('pack_mode')).grid(row=4, column=0, sticky='w')
        ttk.Combobox(pack, textvariable=self.pack_mode_var, values=list(self.pack_modes), state='readonly').grid(row=4, column=1, sticky='w')
        self.pack_limit_var = tk.StringVar(value=values.get('active_limit', 0))
        self.pack_interval_var = tk.StringVar(value=values.get('scan_minutes', 5))
        for row, key, variable, low, high in ((5, 'pack_active_limit', self.pack_limit_var, 0, 9999),
                                               (6, 'pack_scan_minutes', self.pack_interval_var, 1, 60)):
            ttk.Label(pack, text=self.t(key)).grid(row=row, column=0, sticky='w', pady=2)
            ttk.Spinbox(pack, from_=low, to=high, textvariable=variable, width=8).grid(row=row, column=1, sticky='w', pady=2)
        ttk.Button(pack, text=self.t('pack_scan_now'), command=self.open_pack_management).grid(row=7, column=0, columnspan=2, sticky='ew', pady=(6, 2))
        ttk.Button(pack, text=self.t('zp_btn'), command=self.import_zip_pack).grid(row=8, column=0, columnspan=2, sticky='ew', pady=2)
        from faceforge.performance_ui import SettingsPanel
        self.performance_panel = SettingsPanel(tabs['performance'], self)
        self.performance_panel.pack(anchor='nw', fill='x')
        display = ttk.LabelFrame(general, text=self.t('window_options'), padding=5)
        display.grid(row=13, column=0, columnspan=4, sticky='ew', pady=(14, 0))
        from faceforge.ui_style import WINDOW_SIZES
        self.window_labels = {self.t('window_auto'): 'auto', **{size: size for size in WINDOW_SIZES if size != 'auto'}}
        self.window_vars = {}
        for column, key, label in ((0, 'window_size', 'window_main'), (2, 'editor_size', 'window_editor')):
            value = self.cfg.get(key, 'auto')
            variable = tk.StringVar(value=self.t('window_auto') if value == 'auto' else value)
            self.window_vars[key] = variable
            ttk.Label(display, text=self.t(label)).grid(row=0, column=column, sticky='w', padx=4, pady=2)
            ttk.Combobox(display, textvariable=variable, values=list(self.window_labels), width=20).grid(row=0, column=column+1, sticky='ew', pady=2)
        ttk.Label(display, text=self.t('window_hint'), wraplength=600, style='Hint.TLabel').grid(row=1, column=0, columnspan=5, sticky='w', pady=2)
        self.sharp_var = tk.BooleanVar(value=bool(self.cfg.get('sharp_display')))
        ttk.Checkbutton(display, text=self.t('sharp_display'), variable=self.sharp_var,
                        command=self.persist_options).grid(row=2, column=0, columnspan=5, sticky='w', padx=4, pady=(6, 0))
        ttk.Label(display, text=self.t('sharp_display_hint'), wraplength=600, style='Hint.TLabel').grid(row=3, column=0, columnspan=5, sticky='w', pady=2)
        program = self.program_tab = tabs['program']
        program.columnconfigure(0, weight=1)
        ttk.Button(g, text=self.t('wizard'), command=self.open_wizard).grid(row=13, column=0, sticky='w', pady=12)
        ttk.Button(g, text=self.t('flame_import'), command=self.import_flame).grid(row=14, column=0, sticky='w')
        self.flame_status = ttk.Label(g, text=self.t('flame_ready' if os.path.isfile(FLAME_MODEL) else 'flame_missing'))
        self.flame_status.grid(row=14, column=1, sticky='w')
        ttk.Label(program, text=f'{APP_NAME} {VERSION}', style='Hint.TLabel').grid(row=1, column=0, sticky='w', pady=12)
        updates = ttk.LabelFrame(program, text=self.ut('updates'), padding=6)
        updates.grid(row=0, column=0, sticky='ew', pady=4)
        updates.columnconfigure(1, weight=1)
        ttk.Label(updates, text=self.ut('repository')).grid(row=0, column=0, sticky='w', padx=(0, 8))
        self.update_repo_var = tk.StringVar(value=self.cfg.get('update_repository', ''))
        ttk.Entry(updates, textvariable=self.update_repo_var).grid(row=0, column=1, columnspan=2, sticky='ew')
        self.update_start_var = tk.BooleanVar(value=self.cfg.get('check_updates_on_start', True))
        self.update_beta_var = tk.BooleanVar(value=self.cfg.get('update_prereleases', False))
        ttk.Checkbutton(updates, text=self.ut('startup'), variable=self.update_start_var,
                        command=self.persist_options).grid(row=1, column=0, columnspan=3, sticky='w', pady=(8, 0))
        ttk.Checkbutton(updates, text=self.ut('beta'), variable=self.update_beta_var,
                        command=self.persist_options).grid(row=2, column=0, columnspan=3, sticky='w')
        self.update_button = ttk.Button(updates, text=self.ut('check'), command=lambda: self.check_updates(manual=True))
        self.update_button.grid(row=3, column=0, sticky='w', pady=(8, 0))
        self.update_status = ttk.Label(updates, text='', wraplength=540)
        self.update_status.grid(row=3, column=1, columnspan=2, sticky='w', padx=8)
        self.updater.build(updates, flow)
        for control in g.grid_slaves():
            control.grid_configure(pady=2)
        if self._update_check_running:
            self.update_button.state(['disabled'])
            self.update_status.configure(text=self.ut('checking'))

    # ------------------------------------------------------------ settings
    def ut(self, key, **values):
        from faceforge.updates import update_text
        return update_text(self.cfg.get('lang', 'en'), key).format(**values)

    def check_updates(self, manual=False):
        from faceforge import updates
        from faceforge.updates import check_release, repository_name, UpdateError
        if self._update_check_running:
            return
        if manual:
            self.persist_options()
        elif not self.cfg.get('check_updates_on_start', True):
            return
        if not manual and not updates.check_due(self.cfg, time.time()):
            release = updates.pending_release(self.cfg, VERSION)        # no new query within 12 hours
            if release:
                self.updater.release = release
                self.update_status.configure(text=self.ut('available', version=release['version']))
                self.show_update_notice(release['version'])
            return
        repo = self.cfg.get('update_repository', '').strip()
        if not repo and not manual:
            return
        try:
            repo = repository_name(repo)
        except ValueError:
            if manual:
                messagebox.showinfo(APP_NAME, self.ut('configure'), parent=self.root)
            return
        self._update_check_running = True
        self.update_button.state(['disabled'])
        self.update_status.configure(text=self.ut('checking'))
        self.updater.release = None
        beta = self.cfg.get('update_prereleases', False)

        def work():
            try:
                result = check_release(repo, VERSION, include_prereleases=beta)
            except UpdateError as ex:
                self.q.put(('update_done', manual, None, str(ex)))
            except Exception:
                self.q.put(('update_done', manual, None, 'network'))
            else:
                self.q.put(('update_done', manual, result, None))
        threading.Thread(target=work, daemon=True).start()

    def finish_update_check(self, manual, result, error):
        self._update_check_running = False
        self.update_button.state(['!disabled'])
        if error:
            text = self.ut('missing' if error == 'repository_missing' else
                           'rate' if error == 'rate_limit' else 'error')
        elif result['state'] == 'available':
            text = self.ut('available', version=result['version'])
        else:
            text = self.ut('empty' if result['state'] == 'empty' else 'current')
        self.update_status.configure(text=text)
        self.log(text)
        if not error:                                    # only a successful check counts for the 12 hours
            from faceforge import updates
            updates.remember_check(self.cfg, result, time.time())
            self.persist_options()
            self.show_update_notice(result['version'] if result['state'] == 'available' else None)
        if not error and result['state'] == 'available':
            self.updater.release = result
            if manual:
                if result.get('asset'):
                    if messagebox.askyesno(APP_NAME, text + '\n\n' + self.ut('download') + '?', parent=self.root):
                        self.updater.download()
                elif messagebox.askyesno(APP_NAME, text + '\n\n' + self.ut('open'), parent=self.root):
                    webbrowser.open(result['url'])
        elif manual:
            messagebox.showinfo(APP_NAME, text, parent=self.root)

    def import_flame(self):
        source = filedialog.askopenfilename(parent=self.root, title=self.t('flame_import'),
                                             filetypes=[('FLAME 2023 Open', '*.zip *.pkl')])
        if not source:
            return
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'import_flame.py'), source]
        try:
            result = subprocess.run(cmd, cwd=HERE, capture_output=True, encoding='utf-8', errors='replace',
                                    timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.TimeoutExpired) as ex:
            messagebox.showerror(APP_NAME, str(ex), parent=self.root)
            return
        if result.returncode:
            messagebox.showerror(APP_NAME, result.stderr.strip(), parent=self.root)
            return
        self.flame_check.state(['!disabled'])
        self.flame_var.set(True)
        self.persist_options()
        self.flame_status.configure(text=self.t('flame_ready'))

    def open_help(self):
        lang = self.cfg.get('lang', 'en')
        filename = 'Kurzanleitung-DE.pdf' if lang == 'de' else 'Quick-Guide-EN.pdf'
        pdf_path = os.path.join(HERE, 'docs', filename) if lang in ('de', 'en') else ''
        win = tk.Toplevel(self.root)
        win.title(self.t('help_title'))
        win.configure(bg=C_BG)
        win.transient(self.root)
        from faceforge.ui_style import fit_geometry
        fit_geometry(win, 760, 620)
        from faceforge.window_memory import remember
        remember(win, 'help')
        body = ttk.Frame(win, padding=18)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('help_title'), style='HeadSub.TLabel').pack(anchor='w', pady=(0, 10))
        buttons = ttk.Frame(body)
        buttons.pack(side='bottom', fill='x', pady=(10, 0))
        text = tk.Text(body, wrap='word', height=22, width=88, bg=C_FIELD, fg=C_TEXT, font=('Segoe UI', 10),
                       insertbackground=C_TEXT, relief='flat', padx=10, pady=8,
                       highlightthickness=1, highlightbackground=C_LINE)
        sb = ttk.Scrollbar(body, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=sb.set)
        text.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        text.tag_configure('area', font=('Segoe UI Semibold', 11))
        for area, title in (('home', 'ui_home'), ('editor', 'ui_editor'), ('assets', 'ab_tab'),
                            ('workspace', 'ui_3d'), ('export', 'ui_export'), ('settings', 'tab_settings')):
            text.insert('end', self.t(title) + '\n', 'area')
            text.insert('end', self.t('ui_intro_' + area) + ' ' + self.t('ui_help_' + area) + '\n\n')
        for title, area in (('ui_cat_general', 'general'), ('ui_cat_paths', 'paths'), ('pack_title', 'packs'),
                            ('ui_cat_performance', 'performance'), ('ui_cat_program', 'program'),
                            ('touchup', 'editor'), ('optimize_img', 'enhance'), ('sculpt_mode', 'brush')):
            text.insert('end', self.t(title).rstrip(' \u2026.') + '\n', 'area')
            text.insert('end', self.t('ui_sub_' + area) + '\n\n')
        text.insert('end', self.t('ui_help_keys') + '\n\n')
        text.insert('end', self.t('ui_help_new') + '\n\n')
        for key in ('help_intro', 'help_workflow', 'help_quality', 'help_limits', 'help_troubleshoot', 'tp_help'):
            text.insert('end', self.t(key) + '\n\n')
        text.configure(state='disabled')
        if pdf_path and os.path.isfile(pdf_path):
            ttk.Button(buttons, text=self.t('help_pdf'), command=lambda: os.startfile(pdf_path)).pack(side='left')
        ttk.Button(buttons, text=self.t('help_close'), command=win.destroy).pack(side='right')
        ttk.Button(buttons, text=self.t('whats_new'), command=self.show_whats_new).pack(side='right', padx=(0, 6))
        ttk.Button(buttons, text=self.t('copy_sysinfo'), command=self.copy_system_info).pack(side='right', padx=(0, 6))

    def read_form(self):
        self.cfg['update_repository'] = self.update_repo_var.get().strip()
        self.cfg['check_updates_on_start'] = bool(self.update_start_var.get())
        self.cfg['update_prereleases'] = bool(self.update_beta_var.get())
        self.cfg['player_bin'] = self.pb_var.get().strip()
        self.cfg['out'] = self.out_var.get().strip() or DEFAULTS['out']
        self.cfg['faces'] = [l.strip() for l in self.faces_box.get('1.0', 'end').splitlines() if l.strip()]
        self.cfg['base'] = base_key(self.base_var.get())
        h = self.hair_var.get().strip()
        names = {self.t(k): v for k, v in (('hair_auto', 'auto'), ('hair_buzz', 'buzz'), ('hair_tail', 'tail'),
                                         ('hair_bald', 'bald'), ('hair_undercut', 'undercut'), ('hair_base', ''))}
        h = names.get(h, h)
        self.cfg['hair'] = {T['hair_auto'][0]: 'auto', T['hair_auto'][1]: 'auto',
                            T['hair_buzz'][0]: 'buzz', T['hair_buzz'][1]: 'buzz',
                            T['hair_tail'][0]: 'tail', T['hair_tail'][1]: 'tail',
                            T['hair_bald'][0]: 'bald', T['hair_bald'][1]: 'bald',
                            T['hair_undercut'][0]: 'undercut', T['hair_undercut'][1]: 'undercut',
                            T['hair_base'][0]: '', T['hair_base'][1]: ''}.get(h, h)
        self.cfg['recolour'] = bool(self.rec_var.get())
        self.cfg['own_hair'] = bool(self.own_hair_var.get())
        self.cfg['hair_colour'] = colour_key(self.colour_var.get())
        self.cfg['beard_colour'] = colour_key(self.beard_colour_var.get())
        self.cfg['scalp_mode'] = self.scalp_labels.get(self.scalp_var.get(), 'auto')
        self.cfg['donor_beard'] = beard_key(self.dbeard_var.get())
        self.cfg['reshape'] = bool(self.shape_var.get())
        self.cfg['use_flame'] = bool(self.flame_var.get()) and os.path.isfile(FLAME_MODEL)
        self.cfg['geometry_light'] = bool(self.geometry_light_var.get())
        self.cfg['skin_even'] = bool(self.skin_even_var.get())
        self.cfg['skin_smooth'] = bool(self.skin_smooth_var.get())
        self.cfg['eye_rings'] = bool(self.eye_rings_var.get())
        self.cfg['skin_fit'] = bool(self.skin_fit_var.get())
        self.cfg['brow_soften'] = bool(self.brow_soften_var.get())
        self.cfg['best_of'] = bool(self.best_of_var.get())
        self.cfg['render_result'] = bool(self.render_result_var.get())
        self.cfg['render_hair'] = bool(self.render_hair_var.get())
        self.cfg['miniface'] = bool(self.mini_var.get())
        self.cfg['hair_previews'] = int(self.hair_preview_var.get())
        self.cfg['memory_limit_gb'] = self.memory_labels.get(self.memory_var.get(), 'dynamic')
        self.cfg['export_dir'] = self.export_var.get().strip()
        self.cfg['layout'] = next((k for k in 'ABCD' if self.t('layout_' + k) == self.layout_var.get()), 'C')
        self.cfg['team_folders'] = bool(self.team_folders_var.get())
        self.cfg['sider_dir'] = self.sider_var.get().strip()
        self.cfg['sound'] = bool(self.sound_var.get())
        from faceforge.face_packs import bounded_integer
        self.cfg.setdefault('face_packs', {}).update({key: bool(var.get()) for key, var in self.pack_vars.items()})
        self.cfg['face_packs']['mode'] = self.pack_modes.get(self.pack_mode_var.get(), 'manual')
        self.cfg['face_packs']['active_limit'] = bounded_integer(self.pack_limit_var.get(), 0, 0, 9999)
        self.cfg['face_packs']['scan_minutes'] = bounded_integer(self.pack_interval_var.get(), 5, 1, 60)
        self.cfg['performance'] = self.performance_panel.values()
        from faceforge import performance
        performance.apply(self.cfg['performance'])
        from faceforge.ui_style import normalize_window_size
        for key, variable in self.window_vars.items():
            self.cfg[key] = normalize_window_size(self.window_labels.get(variable.get(), variable.get()))
        self.cfg['sound_file'] = self.sound_file_var.get().strip()
        self.cfg['theme'] = self.theme_labels.get(self.theme_var.get(), 'original')
        self.cfg['sharp_display'] = bool(self.sharp_var.get())

    def import_zip_pack(self):
        """A face pack the user downloaded as a ZIP: unpacked into a folder of its own and added to the face folders."""
        from faceforge import pack_zip
        if getattr(self, '_zip_thread', None) is not None and self._zip_thread.is_alive():
            return
        source = filedialog.askopenfilename(parent=self.root, title=self.t('zp_btn'), filetypes=[('ZIP', '*.zip')])
        if not source:
            return
        destination = filedialog.askdirectory(parent=self.root, title=self.t('zp_target'))
        if not destination:
            return
        state = {'count': (0, 0)}

        def work():
            try:
                state['result'] = pack_zip.import_pack(source, destination,
                                                       progress=lambda done, total: state.update(count=(done, total)))
            except Exception as error:  # noqa: BLE001 (shown below)
                state['error'] = error

        def poll():
            if self._zip_thread.is_alive():
                self.background_progress('zip', self.t('zp_btn'), *state['count'])
                self.root.after(300, poll)
                return
            self.background_done('zip')
            if 'result' not in state:
                error = state['error']
                known = isinstance(error, pack_zip.PackZipError)
                messagebox.showerror(APP_NAME, self.t('zp_' + error.args[0]) if known else str(error), parent=self.root)
                return
            folder, faces = state['result']
            from pathlib import Path
            lines = [l.strip() for l in self.faces_box.get('1.0', 'end').splitlines() if l.strip()]
            if not any(folder.resolve().is_relative_to(Path(l).resolve()) for l in lines):
                self.faces_box.insert('end', ('\n' if lines else '') + str(folder))
            self.persist_options()
            messagebox.showinfo(APP_NAME, self.t('zp_done', n=faces, p=str(folder)), parent=self.root)
            self.open_pack_management()

        self._zip_thread = threading.Thread(target=work, daemon=True)
        self._zip_thread.start()
        poll()

    def open_pack_management(self):
        self.persist_options()
        self.asset_browser.open_packs()

    @staticmethod
    def active_face_roots(cfg):
        from faceforge.face_packs import active_roots
        from faceforge.asset_catalog import read_dict
        from pathlib import Path
        rows = read_dict(Path(HERE) / 'Data' / 'face-packs.json')
        return active_roots(cfg.get('faces', []), cfg.get('face_packs', {}), rows)

    @staticmethod
    def task_environment(cfg, **extra):
        env = dict(os.environ, FACEFORGE_FACES=os.pathsep.join(App.active_face_roots(cfg)), **extra)
        from faceforge.performance import environment, threads
        env.update(environment(cfg.get('performance')))
        count = str(threads(cfg.get('performance')))
        env['OMP_NUM_THREADS'] = count
        env['OPENBLAS_NUM_THREADS'] = count
        env['FACEFORGE_MEMORY_LIMIT_GB'] = str(cfg.get('memory_limit_gb', 'dynamic'))
        return env

    def show_update_notice(self, version):
        """A quiet button in the status line while a newer version is known."""
        self.update_notice_version = version
        if version:
            self.update_notice.configure(text=self.ut('available', version=version))
            self.update_notice.pack(side='right', padx=(0, 10))
        else:
            self.update_notice.pack_forget()

    def open_update_settings(self):
        self.sidebar.show('settings')
        self.settings_tabs.select(self.program_tab)

    def save_settings(self):
        old_pb = self.cfg['player_bin']
        # Window-size preferences are persisted for the next window creation.
        # Applying them here resets Tk geometry and can resize/reposition the
        # active application window merely because the user pressed Save.
        self.persist_options()
        self.set_status.configure(text=self.t('saved'))
        self.asset_browser.filter_changed()
        self.asset_browser.schedule_detection()
        self._schedule_main_scroll()
        if self.cfg['player_bin'] != old_pb:
            self.load_players()

    def switch_theme(self):
        self.read_form()
        json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        self.build_ui()

    def audit_face_folders(self):
        self.read_form()
        roots = [r for r in self.cfg.get('faces', []) if os.path.isdir(r)]
        if not roots:
            messagebox.showinfo(APP_NAME, self.t('no_faces'), parent=self.root)
            return
        self.begin_activity('face_audit', 'working')

        def work():
            from faceforge.setupcheck import scan_face_folders
            try:
                results = scan_face_folders(roots, lambda i, total: self.q.put(('audit_progress', i, total)))
                self.q.put(('face_audit_done', results))
            except Exception as ex:
                self.q.put(('face_audit_error', str(ex)))

        threading.Thread(target=work, daemon=True).start()

    def show_face_audit(self, results):
        win = tk.Toplevel(self.root)
        win.title(self.t('audit_title'))
        from faceforge.ui_style import fit_geometry
        fit_geometry(win, 860, 560)
        from faceforge.window_memory import remember
        remember(win, 'face_audit')
        win.transient(self.root)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        bad = [r for r in results if r.get('issues')]
        ttk.Label(body, text=self.t('audit_summary', total=len(results), ok=len(results) - len(bad),
                                    bad=len(bad)), style='HeadSub.TLabel').pack(anchor='w', pady=(0, 8))
        text = tk.Text(body, wrap='none', bg=C_FIELD, fg=C_TEXT, insertbackground=C_TEXT,
                       relief='flat', highlightthickness=1, highlightbackground=C_LINE)
        ys = ttk.Scrollbar(body, orient='vertical', command=text.yview)
        xs = ttk.Scrollbar(body, orient='horizontal', command=text.xview)
        text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        text.pack(side='top', fill='both', expand=True)
        ys.pack(side='right', fill='y')
        xs.pack(side='bottom', fill='x')
        if not bad:
            text.insert('end', self.t('audit_no_incomplete') + '\n')
        for result in results:
            text.insert('end', f"{result['id']}  {result['path']}\n")
            for issue in result.get('issues', []):
                text.insert('end', f'    • {issue}\n')
        text.configure(state='disabled')
        buttons = ttk.Frame(body)
        buttons.pack(side='bottom', fill='x', pady=(8, 0))
        ttk.Button(buttons, text=self.t('help_close'), command=win.destroy).pack(side='right')
        if bad:
            def move_incomplete():
                if not messagebox.askyesno(APP_NAME, self.t('audit_confirm', n=len(bad)), parent=win):
                    return
                move_btn.configure(state='disabled')
                self.begin_activity('face_audit_move', 'working')

                def move_work():
                    from faceforge.setupcheck import quarantine_incomplete
                    moved, errors, backups = quarantine_incomplete(bad)
                    self.q.put(('face_audit_moved', moved, errors, backups))
                threading.Thread(target=move_work, daemon=True).start()

            move_btn = ttk.Button(buttons, text=self.t('audit_move'), command=move_incomplete)
            move_btn.pack(side='left')

    def switch_lang(self, code):
        if self.run_started is not None or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        self.read_form()
        self.cfg['lang'] = code if code in dict(LANGS) else 'en'
        json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        self.build_ui()

    def pick_player_bin(self):
        p = filedialog.askopenfilename(filetypes=[('Player.bin', '*.bin'), ('*', '*')])
        if p:
            self.pb_var.set(p)

    def pick_face_folder(self):
        path = filedialog.askdirectory(title=self.t('faces'))
        if not path:
            return
        current = [line.strip() for line in self.faces_box.get('1.0', 'end').splitlines() if line.strip()]
        normalized = os.path.normpath(path)
        if not any(os.path.normcase(os.path.normpath(x)) == os.path.normcase(normalized) for x in current):
            current.append(normalized)
        self.faces_box.delete('1.0', 'end')
        self.faces_box.insert('1.0', '\n'.join(current))
        self.asset_browser.detect_packs()

    def _pick_dir(self, var):
        p = filedialog.askdirectory()
        if p:
            var.set(os.path.normpath(p))

    def load_players(self):
        p = self.cfg['player_bin']
        try:
            self.players = read_player_bin(p)
            self.log(self.t('players_loaded', n=len(self.players), f=p))
        except FileNotFoundError:
            self.players = {}
            self.log(self.t('players_missing'))
        except (OSError, ValueError) as ex:
            self.players = {}
            self.log(self.t('players_missing') + f'  ({type(ex).__name__})')

    # ------------------------------------------------------------ photo list
    def replace_photo(self, item, path):
        self.end_activity('photo_check:' + item)
        self.rows[item].update(source_photo=path, photo=path, check=None)
        self.begin_activity('photo_check:' + item, 'task_photo_check')
        self.check_q.put(item)
        self.set_row(item)

    def add_row(self, photo, pid='', name='', status=None, check=None):
        if any(r.get('source_photo', r['photo']) == photo or photo in r.get('sides', []) for r in self.rows.values()):
            return
        owner = self.side_owner(photo)
        if owner:
            self.attach_side(owner, photo)
            return
        match = None
        if not pid or not name:
            fname = from_filename(photo)[0]
            if not pid:
                match = self.match_player(photo)
                pid, name = match['id'], name or match['name']
            elif pid.isdigit() and int(pid) in self.players:
                name = name or self.players[int(pid)]
            name = name or fname
        status = status or self.match_status(pid, match)
        stripe = 'row_even' if len(self.rows) % 2 == 0 else 'row_odd'
        item = self.tree.insert('', 'end', values=(os.path.basename(photo), pid, name, self.team_label(pid), '', status),
                                tags=(stripe,))
        self.rows[item] = {'source_photo': photo, 'photo': photo, 'id': pid, 'name': name, 'status': status, 'check': check}
        if match:
            self.rows[item]['match'] = {k: match[k] for k in ('status', 'score', 'total', 'taken', 'candidates') if k in match}
        if check:
            self.set_row(item)
        else:
            self.begin_activity('photo_check:' + item, 'task_photo_check')
            self.check_q.put(item)
            self.set_row(item)

    # ------------------------------------------------------------ which player is it
    PLAYER_MATCHES = os.path.join(HERE, 'Data', 'player-matches.json')

    def match_player(self, photo):
        """Player of a photo file (faceforge.player_match): remembered corrections first, then ID and name."""
        from faceforge import player_match
        if getattr(self, '_player_index', None) is None or self._player_index.players is not self.players:
            self._player_index = player_match.PlayerIndex(self.players)
            self._player_memory = player_match.load_memory(self.PLAYER_MATCHES)
            self.root.after(500, self.release_player_index)      # however the photos came in
        found = self._player_index.match(photo, self._player_memory)
        if found['status'] != 'manual' and found['id'] and any(r.get('id') == found['id'] for r in self.rows.values()):
            found['taken'] = True
        return found

    def release_player_index(self):
        self._player_index = None                   # the lookup tables (~60 MB) are only needed while adding

    def match_note(self, match):
        """Short text for the status column; '' when nothing needs to be said."""
        if not match:
            return ''
        if match.get('taken'):
            return self.t('match_taken')
        if match['status'] in ('auto', 'unsure'):
            return self.t('match_' + match['status'], score=match['score'])
        if match['status'] == 'ambiguous':
            return self.t('match_ambiguous', n=match['total'])
        return self.t('match_manual') if match['status'] == 'manual' else ''

    def match_status(self, pid, match):
        note = self.match_note(match)
        return (self.t('ready') if pid else self.t('no_id')) + (' · ' + note if note else '')

    def report_matches(self, before):
        """Log the recognition of the photos added since `before`: one line per doubtful one and a total."""
        rows = [r for item, r in self.rows.items() if item not in before and r.get('match')]
        if not rows or not self.players:
            return
        count = dict.fromkeys(('exact', 'auto', 'unsure', 'ambiguous', 'none', 'manual'), 0)
        for r in rows:
            match = r['match']
            count[match['status']] += 1
            note = self.match_note(match)
            if note:
                self.log(f"{os.path.basename(r['source_photo'])}: {r['name']} ({r['id'] or '–'}) · {note}")
        self.log(self.t('match_summary', ok=count['exact'] + count['auto'], unsure=count['unsure'],
                        many=count['ambiguous'], none=count['none'], manual=count['manual']))

    SIDE_WORDS = ('seite', 'seitlich', 'side', 'profil', 'profile', 'links', 'rechts', 'left', 'right')

    @staticmethod
    def _name_words(path):
        import re
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        return [w for w in re.split(r'[^a-z0-9äöüß]+', stem) if w and not w.isdigit()]

    def side_owner(self, photo):
        """A row whose photo has the same name words as this file without its
        side word ('atik seite.jpg' -> 'baris atik.png') or its number, or None."""
        words = self._name_words(photo)
        if not any(w in self.SIDE_WORDS for w in words):
            from faceforge.multi_photo import same_player       # 'max müller 2.jpg' -> 'max müller.jpg'
            items = list(self.rows)
            hit = same_player(photo, [self.rows[i].get('source_photo', self.rows[i]['photo']) for i in items])
            return None if hit is None else items[hit]
        rest = {w for w in words if w not in self.SIDE_WORDS}
        if not rest:
            return None
        hits = [it for it, r in self.rows.items() if rest <= set(self._name_words(r['photo']))]
        return hits[0] if len(hits) == 1 else None

    def attach_side(self, item, photo):
        r = self.rows[item]
        if photo not in r.setdefault('sides', []):
            r['sides'].append(photo)
        self.log(self.t('side_added', f=os.path.basename(photo), p=os.path.basename(r['photo'])))
        self.set_row(item)

    def pre_render(self, no_hair=False):
        if not self.cfg.get('render_result'):
            return
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        self.read_form()
        row = self.rows[sel[0]]
        suffix = '_vorab_ohne_haare.png' if no_hair else '_vorab.png'
        out = os.path.join(self.cfg['out'], '_previews', f"{row['id'] or 'player'}{suffix}")
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'prerender.py'),
               '--photo', row['photo'], '--base', self.cfg['base'], '--out', out]
        for side in row.get('sides', []):
            cmd += ['--side', side]
        if no_hair:
            cmd.append('--no-hair')
        if self.cfg['use_flame']:
            cmd.append('--flame')
        if self.cfg['geometry_light']:
            cmd.append('--geometry-light')
        env = self.task_environment(self.cfg)
        self.begin_activity('pre_render', 'task_prerender')
        def work():
            try:
                p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True, encoding='utf-8',
                                   errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                if p.returncode:
                    raise RuntimeError((p.stderr or p.stdout)[-1200:])
                self.root.after(0, lambda: (self.end_activity('pre_render'), os.startfile(out)))
            except Exception as e:
                error = str(e)
                self.root.after(0, lambda: (self.end_activity('pre_render', False),
                                            messagebox.showerror(APP_NAME, error)))
        threading.Thread(target=work, daemon=True).start()
    def optimize_image(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        item = sel[0]
        row = self.rows[item]
        src = row['photo']

        def save_copy(image):
            from faceforge.imageprep import save_enhanced_image
            folder = os.path.join(self.cfg['out'], '_optimized')
            stem = os.path.splitext(os.path.basename(src))[0] + '_optimized'
            dest = os.path.join(folder, stem + '.png')
            suffix = 2
            while os.path.exists(dest):
                dest = os.path.join(folder, f'{stem}_{suffix}.png')
                suffix += 1
            return save_enhanced_image(image, dest)

        def done(path):
            self.add_row(path, row.get('id', ''), row.get('name', ''))
            for new_item, new_row in self.rows.items():
                if new_row['photo'] == path:
                    self.tree.selection_set(new_item)
                    self.log('Enhanced copy added; original kept: ' + path)
                    break

        from faceforge.photo_enhance_ui import PhotoEnhanceDialog
        PhotoEnhanceDialog(self, src, save_copy, done)

    def photo_tools(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        item = sel[0]
        from faceforge.photo_tools_ui import PhotoToolsDialog
        try:
            PhotoToolsDialog(self, self.rows[item]['photo'], lambda path: self.replace_photo(item, path))
        except (OSError, ValueError) as error:
            messagebox.showerror(APP_NAME, str(error))

    def add_side(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('side_pick'))
            return
        for p in filedialog.askopenfilenames(filetypes=[('Fotos / photos', ' '.join('*' + e for e in PHOTO_TYPES)),
                                                         ('*', '*')]):
            self.attach_side(sel[0], os.path.normpath(p))

    def open_photo_sources(self):
        from faceforge import photo_search
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        row = self.rows[sel[0]]
        name = (row.get('name') or '').strip() or os.path.splitext(os.path.basename(row.get('photo', '')))[0]
        photo_search.open_dialog(self.root, self.t, name, self.paste_photo, C_BG)

    def paste_photo(self):
        """The picture in the clipboard goes to the marked player: a turned head as side photo, a front view as photo."""
        from faceforge import photo_search, landmarks
        image = photo_search.clipboard_image()
        if image is None:
            messagebox.showinfo(APP_NAME, self.t('ps_nothing'))
            return
        import numpy as np
        try:
            points = landmarks.detect(np.asarray(image))
        except (OSError, RuntimeError, ImportError):          # no landmark model
            points = None
        angle = photo_search.head_angle(points) if points is not None else None
        sel = self.tree.selection()
        item = sel[0] if sel else None
        row = dict(self.rows[item]) if item else {}
        path = photo_search.save(image, os.path.join(HERE, 'Data', 'web-photos'), row.get('name') or 'photo')
        path = os.path.normpath(path)
        if item and angle in (None, 'left', 'right'):
            self.attach_side(item, path)
            self.log(self.t('ps_noface' if angle is None else 'ps_side'))
            return
        if item and messagebox.askyesno(APP_NAME, self.t('ps_replace')):
            self.tree.selection_set(item)
            self.remove_sel()
            self.add_row(path, row.get('id', ''), row.get('name', ''))
            for new, entry in self.rows.items():      # stays marked, so side photos can follow
                if entry['photo'] == path:
                    self.tree.selection_set(new)
        else:
            self.add_row(path)
        self.log(self.t('ps_front_added'))

    def set_row(self, item, **kw):
        r = self.rows[item]
        r.update(kw)
        if r.get('project') and kw.keys() & {'name', 'id', 'photo', 'source_photo', 'sides'}:
            self.projects.mark()
        c = r.get('check')
        side_txt = self.t('sides_n', n=len(r['sides'])) if r.get('sides') else ''
        self.tree.item(item, values=(os.path.basename(r['photo']) + side_txt, r['id'], r['name'],
                                     self.team_label(r['id']),
                                     self.t('q_' + c[0]) if c else self.t('q_wait'), r['status']),
                       tags=(('row_even' if self.tree.index(item) % 2 == 0 else 'row_odd'), c[0]) if c else
                       (('row_even' if self.tree.index(item) % 2 == 0 else 'row_odd'),))

    def add_files(self):
        if self.projects.active and not self.projects.state.get('photo'):
            self.projects.add_photo()
            return
        files = filedialog.askopenfilenames(filetypes=[('Fotos / photos', ' '.join('*' + e for e in PHOTO_TYPES)),
                                                        ('*', '*')])
        before = set(self.rows)
        for p in sorted(files, key=lambda p: any(w in self.SIDE_WORDS for w in self._name_words(p))):
            self.add_row(os.path.normpath(p))
        self.report_matches(before)

    def batch(self):
        """Pick one or more folders (sub-folders = teams), add the photos and show what would be built."""
        if self.projects.busy or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        d = filedialog.askdirectory()
        if not d:
            return
        from faceforge import team_batch, team_folders
        team_folders.keep_old_folders(team_batch)
        chosen = [os.path.normpath(d)]
        while messagebox.askyesno(APP_NAME, self.t('batch_more', n=len(chosen))):
            more = filedialog.askdirectory(initialdir=os.path.dirname(chosen[-1]))
            if not more:
                break
            if os.path.normcase(os.path.normpath(more)) not in map(os.path.normcase, chosen):
                chosen.append(os.path.normpath(more))
        try:
            found = team_folders.join_scans([(f, team_batch.scan(f, PHOTO_TYPES)) for f in chosen])
        except OSError as error:
            messagebox.showerror(APP_NAME, str(error))
            return
        before = set(self.rows)
        for path, _team in sorted(found, key=lambda f: any(w in self.SIDE_WORDS for w in self._name_words(f[0]))):
            self.add_row(path)
        self.report_matches(before)
        # photos that were in the list already belong to the batch too: an interrupted batch goes on
        teams = dict(found)
        items = [i for i in self.tree.get_children() if self.rows[i].get('source_photo') in teams
                 and not self.rows[i].get('imported')]
        if not items:
            messagebox.showinfo(APP_NAME, self.t('batch_none'))
            return
        self.log(self.t('batch_log', n=len(items), d=', '.join(chosen)))
        for item in items:
            row = self.rows[item]
            stored = self.face_teams().get(str(row.get('id')), {}).get('name', '')
            row['team'] = teams[row['source_photo']] or stored
        self.preview_team_batch(items)

    def preview_team_batch(self, items):
        if any('photo_check:' + item in self.timed_tasks for item in items):
            self.root.after(150, lambda: self.preview_team_batch(items))
            return
        from faceforge.team_batch_ui import TeamBatchPreview
        self.persist_options()
        TeamBatchPreview(self, items, self.cfg['out'], self.ask_team_batch, C_BG)

    def start_team_batch(self, plan):
        chosen = [line for line in plan if line[3] and line[0] in self.rows]
        if not chosen:
            return
        self.tree.selection_set([line[0] for line in chosen])
        self.start(True, team_plan=plan)

    def ask_team_batch(self, plan):
        """"Whole team": ask first what should stay in the team folders afterwards."""
        from faceforge import team_keep
        remove = team_keep.ask(self, self.cfg.get('team_remove') or [])
        if remove is None:
            return
        self.cfg['team_remove'] = remove
        self.start_team_batch(plan)

    def build_when_checked(self, items, **options):
        """Build the rows `items` as soon as their photo check has finished; photos without a face are left out."""
        if any('photo_check:' + item in self.timed_tasks for item in items):
            self.root.after(150, lambda: self.build_when_checked(items, **options))
            return
        if not all(item in self.rows for item in items):
            return                                  # removed from the list while waiting
        usable = []
        for item in items:
            check = self.rows[item].get('check')
            if check and any(key == 'no_face' for key, _values in check[1]):
                self.log(self.t('one_click_no_face', name=os.path.basename(self.rows[item]['source_photo'])))
            else:
                usable.append(item)
        if not usable:
            messagebox.showinfo(APP_NAME, self.t('nothing'))
            return
        self.tree.selection_set(usable)
        self.start(True, **options)

    # everything automatic, whatever was chosen last in the options; nothing is saved or installed
    ONE_CLICK = {'base': 'auto', 'hair': 'auto', 'reshape': True, 'recolour': True, 'hair_colour': '',
                 'beard_colour': '', 'donor_beard': 'auto', 'best_of': False, 'render_result': True,
                 'own_hair': True}

    def one_click(self):
        """Pick photos and get finished faces: add, check and build with automatic settings."""
        if self.projects.busy or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        files = filedialog.askopenfilenames(filetypes=[('Fotos / photos', ' '.join('*' + e for e in PHOTO_TYPES)),
                                                        ('*', '*')])
        if not files:
            return
        self.sidebar.show('editor')
        files = [os.path.normpath(p) for p in files]
        before = set(self.rows)
        for p in sorted(files, key=lambda p: any(w in self.SIDE_WORDS for w in self._name_words(p))):
            self.add_row(p)
        self.report_matches(before)
        items = [i for i in self.tree.get_children() if self.rows[i].get('source_photo') in files]
        if items:
            self.tree.selection_set(items)
            self.build_when_checked(items, overrides=self.ONE_CLICK)

    def add_folder(self):
        d = filedialog.askdirectory()
        if d:
            before = set(self.rows)
            for fn in sorted(os.listdir(d), key=lambda fn: (any(w in self.SIDE_WORDS for w in self._name_words(fn)), fn)):
                if fn.lower().endswith(PHOTO_TYPES):
                    self.add_row(os.path.normpath(os.path.join(d, fn)))
            self.report_matches(before)
        return d

    def import_output(self):
        """Read an already built output folder (<id>/ + <id>_vorschau.png) back into the list."""
        self.read_form()
        init = self.cfg['out'] if os.path.isdir(self.cfg['out']) else None
        d = filedialog.askdirectory(initialdir=init, title=self.t('import_output'))
        if not d:
            return
        d = os.path.normpath(d)
        base, only = d, None
        if os.path.basename(d).isdigit():          # a single <id> folder was picked
            base, only = os.path.dirname(d), os.path.basename(d)
        known = {r.get('id') for r in self.rows.values() if r.get('out') == base}
        n = 0
        for fn in sorted(os.listdir(base)):
            if not fn.isdigit() or not os.path.isdir(os.path.join(base, fn)) or fn in known:
                continue
            if only and fn != only:
                continue
            # The original photo is listed in <id>_info.json; without it the row is only
            # shown and never rebuilt, so the finished face is not rebuilt from its own render.
            info = {}
            try:
                with open(os.path.join(base, fn + '_info.json'), encoding='utf-8') as f:
                    info = json.load(f)
            except Exception:
                pass
            source = info.get('photo') if isinstance(info, dict) else None
            source = source if isinstance(source, str) and os.path.isfile(source) else ''
            photo = source or os.path.join(base, fn + '_vorschau.png')
            if not os.path.isfile(photo):
                photo = os.path.join(base, fn)
            name = self.players.get(int(fn), '') if self.players else ''
            item = self.tree.insert('', 'end', values=('', fn, name, '', '', ''),
                                    tags=('row_even' if len(self.rows) % 2 == 0 else 'row_odd',))
            self.rows[item] = {'source_photo': photo, 'photo': photo, 'id': fn, 'name': name,
                               'status': self.t('done'), 'status_key': 'done', 'check': None, 'out': base}
            if not source:
                self.rows[item]['imported'] = True
            sides = info.get('sides') if isinstance(info, dict) else None
            if source and isinstance(sides, list):
                self.rows[item]['sides'] = [x for x in sides if isinstance(x, str) and os.path.isfile(x)]
            self.set_row(item)
            n += 1
        if n:
            self.log(self.t('import_output_done', n=n, d=base))
        else:
            messagebox.showinfo(APP_NAME, self.t('import_output_none'), parent=self.root)

    # ------------------------------------------------------------ teams
    TEAMS_FILE = os.path.join(HERE, 'Data', 'face-teams.json')

    def face_teams(self):
        if getattr(self, '_face_teams', None) is None:
            from faceforge import team_folders
            self._face_teams = team_folders.load(self.TEAMS_FILE)
        return self._face_teams

    def team_label(self, pid):
        from faceforge import team_folders
        return team_folders.label(self.face_teams().get(str(pid)))

    def team_folder(self, pid, cfg=None):
        """Sub-folder for exports, only when "one folder per team" is switched on: the team's name as in the game
        ("AC Sparta Praha"), its ID only without a name."""
        if not (cfg or self.cfg).get('team_folders'):
            return ''
        from faceforge import team_folders
        return team_folders.folder(self.face_teams().get(str(pid)))

    def team_out(self, row, out):
        """Output folder of a face: <out>\\<team name> with a team, else <out>."""
        from faceforge import team_batch, team_folders
        team_folders.keep_old_folders(team_batch)
        entry = self.face_teams().get(str(row.get('id')))
        if not entry:
            return out
        team = row.get('team', '')               # league/team from "Whole team": keep the league level
        if '/' in team and team.rsplit('/', 1)[-1].strip().casefold() == entry['name'].casefold():
            return team_batch.out_folder(out, team, self.face_teams())
        name = team_folders.place(out, entry)
        return os.path.join(out, name) if name else out

    def open_tutorial(self):
        """Beginner tutorial in the interface language (English if there is none)."""
        from faceforge.tutorial_ui import TutorialWindow
        window = getattr(self, '_tutorial', None)
        if window is not None and window.win.winfo_exists():
            window.win.lift()
            return
        self._tutorial = TutorialWindow(self.root, self.t, self.cfg.get('lang', 'en'), C_BG, C_TEXT, C_GLOW, C_PANEL,
                                        goto=self.sidebar.show)

    def apply_profile_to_selected(self):
        """Apply a saved editor profile to the selected faces (faceforge.batch_preset)."""
        from faceforge.batch_preset_ui import BatchPresetDialog
        from faceforge.editor import ProfileStore
        self.read_form()
        rows = [dict(self.rows[i], out=self.rows[i].get('out', self.cfg['out']))
                for i in self.tree.selection() if str(self.rows[i].get('id', '')).isdigit()]
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('fteam_need_id'), parent=self.root)
            return
        if (self.worker and self.worker.is_alive()) or self.timed_tasks:
            messagebox.showinfo(APP_NAME, self.t('busy'), parent=self.root)
            return
        BatchPresetDialog(self.root, self.t, rows, ProfileStore(os.path.join(HERE, 'Data', 'editor-profiles.json')),
                          C_BG)

    def apply_team_fields(self):
        """Give the marked faces the team typed into the free Team-ID / name fields (an empty team removes it)."""
        from faceforge import team_folders
        items = [i for i in self.tree.selection() if str(self.rows[i].get('id', '')).isdigit()]
        if not items:
            messagebox.showinfo(APP_NAME, self.t('fteam_need_id'), parent=self.root)
            return
        team_id, team_name = self.team_id_var.get().strip(), self.team_name_var.get().strip()
        if not team_folders.valid_team_id(team_id):
            messagebox.showerror(APP_NAME, self.t('fteam_bad_id'), parent=self.root)
            return
        if team_id and not team_name:                       # a team already in use keeps its name
            team_name = next((b for a, b in team_folders.known(self.face_teams()) if a == team_id and b), '')
        try:
            self._face_teams = team_folders.assign(self.TEAMS_FILE, [self.rows[i]['id'] for i in items], team_id, team_name)
        except (OSError, ValueError) as error:
            messagebox.showerror(APP_NAME, str(error), parent=self.root)
            return
        for item in items:
            self.set_row(item)
        self.log(self.t('fteam_removed', n=len(items)) if not (team_id or team_name)
                 else self.t('fteam_set', n=len(items), team=team_folders.label({'id': team_id, 'name': team_name})))

    def assign_team(self):
        """Let the user type the team (ID and/or name) of the selected faces."""
        from faceforge import team_folders
        items = [i for i in self.tree.selection() if str(self.rows[i].get('id', '')).isdigit()]
        if not items:
            messagebox.showinfo(APP_NAME, self.t('fteam_need_id'), parent=self.root)
            return
        ids = [self.rows[i]['id'] for i in items]
        current = self.face_teams().get(ids[0], {'id': '', 'name': ''})
        pairs = team_folders.known(self.face_teams())
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t('fteam_assign').rstrip(' …'))
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        dlg.resizable(False, False)
        body = ttk.Frame(dlg, padding=10)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('fteam_for', n=len(ids))).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 6))
        ttk.Label(body, text=self.t('fteam_id')).grid(row=1, column=0, sticky='w', pady=2)
        tid = tk.StringVar(value=current['id'])
        ttk.Entry(body, textvariable=tid, width=14).grid(row=1, column=1, sticky='w', pady=2)
        ttk.Label(body, text=self.t('fteam_name')).grid(row=2, column=0, sticky='w', pady=2)
        name = tk.StringVar(value=current['name'])
        box = ttk.Combobox(body, textvariable=name, width=34,
                           values=[team_folders.label({'id': a, 'name': b}) for a, b in pairs])
        box.grid(row=2, column=1, sticky='w', pady=2)

        def picked(_=None):
            index = box.current()
            if 0 <= index < len(pairs):
                tid.set(pairs[index][0])
                name.set(pairs[index][1])
        box.bind('<<ComboboxSelected>>', picked)
        ttk.Label(body, text=self.t('fteam_hint'), style='Hint.TLabel', wraplength=320, justify='left').grid(
            row=3, column=0, columnspan=2, sticky='w', pady=(6, 0))

        def apply(clear=False):
            team_id, team_name = ('', '') if clear else (tid.get().strip(), name.get().strip())
            if not team_folders.valid_team_id(team_id):
                messagebox.showerror(APP_NAME, self.t('fteam_bad_id'), parent=dlg)
                return
            try:
                self._face_teams = team_folders.assign(self.TEAMS_FILE, ids, team_id, team_name)
            except (OSError, ValueError) as error:
                messagebox.showerror(APP_NAME, str(error), parent=dlg)
                return
            for item in items:
                self.set_row(item)
            for page in (getattr(self, 'export_page', None), getattr(self, 'workspace_page', None)):
                if page is not None and hasattr(page, 'faces'):
                    try:
                        page.faces.refresh()
                    except tk.TclError:
                        pass
            self.log(self.t('fteam_removed', n=len(ids)) if clear or not (team_id or team_name)
                     else self.t('fteam_set', n=len(ids), team=team_folders.label({'id': team_id, 'name': team_name})))
            dlg.destroy()
        buttons = ttk.Frame(body)
        buttons.grid(row=4, column=0, columnspan=2, sticky='e', pady=(10, 0))
        ttk.Button(buttons, text=self.t('take'), command=apply).pack(side='left', padx=2)
        ttk.Button(buttons, text=self.t('fteam_clear'), command=lambda: apply(True)).pack(side='left', padx=2)
        ttk.Button(buttons, text=self.t('cancel'), command=dlg.destroy).pack(side='left', padx=2)
        dlg.bind('<Return>', lambda _: apply())
        dlg.bind('<Escape>', lambda _: dlg.destroy())
        box.focus_set()

    def remove_sel(self):
        for item in self.tree.selection():
            self.end_activity('photo_check:' + item)
            self.tree.delete(item)
            self.rows.pop(item, None)

    def clear(self):
        for item in list(self.rows):
            self.end_activity('photo_check:' + item)
            self.tree.delete(item)
        self.rows.clear()

    def edit_row(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        if event is not None and self.tree.identify_column(event.x) == '#4':       # the team column: assign a team
            self.assign_team()
            return
        self.find_player(sel[0])

    def find_player(self, item=None):
        item = item or (self.tree.selection() or [None])[0]
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t('search_title'))
        dlg.geometry('460x500')
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        ttk.Label(dlg, text=self.t('search_hint')).pack(anchor='w', padx=8, pady=(8, 2))
        q = tk.StringVar(value=self.rows[item]['name'] if item else '')
        e = ttk.Entry(dlg, textvariable=q)
        e.pack(fill='x', padx=8)
        lb = tk.Listbox(dlg, bg=C_FIELD, fg=C_TEXT, selectbackground=C_ACCENT, relief='flat',
                        highlightthickness=1, highlightbackground=C_LINE, font=('Consolas', 10))
        lb.pack(fill='both', expand=True, padx=8, pady=6)
        hits = []
        # the team of the player, next to the player ID: optional, typed here or picked from the teams already used
        from faceforge import team_folders
        teams = ttk.Frame(dlg)
        teams.pack(fill='x', padx=8, pady=(0, 6))
        team_id, team_name = tk.StringVar(), tk.StringVar()
        ttk.Label(teams, text=self.t('fteam_id')).grid(row=0, column=0, sticky='w')
        ttk.Label(teams, text=self.t('fteam_name')).grid(row=0, column=1, sticky='w', padx=(8, 0))
        known = team_folders.known(self.face_teams())
        id_box = ttk.Combobox(teams, textvariable=team_id, width=10, values=[a for a, _ in known if a])
        id_box.grid(row=1, column=0, sticky='w')
        name_box = ttk.Combobox(teams, textvariable=team_name, width=30, values=sorted({b for _, b in known if b}))
        name_box.grid(row=1, column=1, sticky='ew', padx=(8, 0))
        teams.columnconfigure(1, weight=1)

        def known_team(_event=None):
            for a, b in known:
                if a and a == team_id.get().strip() and not team_name.get().strip():
                    team_name.set(b)
        id_box.bind('<<ComboboxSelected>>', known_team)
        id_box.bind('<FocusOut>', known_team)
        current = self.face_teams().get(str(self.rows[item]['id'])) if item and self.rows[item].get('id') else None
        if current:
            team_id.set(current['id'])
            team_name.set(current['name'])

        offered = [(int(p), n) for p, n in (self.rows[item].get('match') or {}).get('candidates', ())] if item else []
        first = q.get()

        def refresh(*_):
            hits[:] = offered if offered and q.get() == first else search(self.players, q.get(), 200)
            if q.get().strip().isdigit() and not hits:
                hits.append((int(q.get().strip()), ''))
            lb.delete(0, 'end')
            for pid, name in hits:
                lb.insert('end', f'{pid:>8}   {name}')

        def take(*_):
            cur = lb.curselection()
            if not cur or item is None:
                dlg.destroy()
                return
            pid, name = hits[cur[0]]
            new_id, new_name = team_id.get().strip(), team_name.get().strip()
            if (new_id or new_name) and (current is None or (new_id, new_name) != (current['id'], current['name'])):
                if not team_folders.valid_team_id(new_id):
                    messagebox.showerror(APP_NAME, self.t('fteam_bad_id'), parent=dlg)
                    return
                try:
                    self._face_teams = team_folders.assign(self.TEAMS_FILE, [str(pid)], new_id, new_name)
                except (OSError, ValueError) as error:
                    messagebox.showerror(APP_NAME, str(error), parent=dlg)
                    return
            from faceforge import player_match
            try:
                player_match.remember(self.PLAYER_MATCHES, self.rows[item].get('source_photo') or
                                      self.rows[item]['photo'], pid)
            except OSError as error:
                self.log(str(error))
            self.set_row(item, id=str(pid), name=name or self.rows[item]['name'], status=self.t('ready'),
                         match={'status': 'manual', 'score': 100})
            dlg.destroy()
        q.trace_add('write', refresh)
        lb.bind('<Double-1>', take)
        e.bind('<Return>', lambda ev: (lb.selection_set(0), take()) if hits else None)
        ttk.Button(dlg, text=self.t('take'), command=take).pack(pady=(0, 8))
        refresh()
        e.focus_set()
        return dlg

    # ------------------------------------------------------------ preview
    def show_preview(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.show_check(sel[0])
        r = self.rows[sel[0]]
        p = os.path.join(r.get('out', self.cfg['out']), f"{r['id']}_vorschau.png")
        src = p if r['id'] and os.path.exists(p) else r['photo']
        try:
            from PIL import Image, ImageTk
            im = Image.open(src).convert('RGB')
            mode = self.pv_mode.get()
            photo_box = None
            if src == p and mode == 'photo':     # base | front | side | photo
                im = im.crop((1536, 0, im.width, 512))
                photo_box = (0, 0, im.width, im.height)
            elif src == p and mode == 'cmp':     # photo next to the front view
                ph_, fr = im.crop((1536, 0, im.width, 512)), im.crop((512, 0, 1024, 512))
                im = Image.new('RGB', (ph_.width + 512, 512), (128, 128, 128))
                im.paste(ph_, (0, 0)); im.paste(fr, (ph_.width, 0))
                photo_box = (0, 0, ph_.width, 512)
            elif src == p:
                im = im.crop((512, 0, 1536, 512))
            if src != p:
                photo_box = (0, 0, im.width, im.height)
            if photo_box and self.pv_guides.get():
                im = self.with_guides(im, (src, mode, os.path.getmtime(src)), photo_box)
            w = max(200, self.prev.winfo_width() - 10)
            im.thumbnail((w, 600))
            self._img = ImageTk.PhotoImage(im)
            self.prev.configure(image=self._img, text='')
        except Exception:                      # noqa: BLE001 (preview is optional)
            self.prev.configure(image='', text=self.t('no_preview'))

    def with_guides(self, im, key, box):
        """Guide lines over the photo part of the preview. Landmarks are found in a thread once per picture."""
        L = self._guides.get(key)
        if L is None:
            import numpy as np
            self._guides[key] = False        # marks the search as running
            part = np.asarray(im.crop(box))

            def work():
                from faceforge.landmarks import detect_any
                try:
                    found = detect_any(part)
                except Exception:           # noqa: BLE001 (guides are optional)
                    found = None
                self._guides[key] = found if found is not None else 'none'
                self.q.put(('call', self.show_preview))
            threading.Thread(target=work, daemon=True).start()
            return im
        if L is False or isinstance(L, str):
            return im
        from faceforge.photo_overlay import draw_guides
        out = im.copy()
        out.paste(draw_guides(im.crop(box), L), box[:2])
        return out

    def light_test(self):
        if not self.cfg.get('render_result'):
            return
        """Front view of the built face with a floodlight turned by the slider."""
        sel = self.tree.selection()
        if not sel:
            return
        r = self.rows[sel[0]]
        d = os.path.join(r.get('out', self.cfg['out']), r['id'])
        if not (r['id'] and os.path.isdir(d)):
            return
        ang = float(self.pv_light.get())
        self.prev.configure(text=self.t('pv_wait'))
        w = max(200, self.prev.winfo_width() - 10)
        self.begin_activity('light_test', 'task_light')

        def work():
            import math
            from PIL import Image
            from faceforge.head import Head
            try:
                a = math.radians(ang)
                img = Head(d).render(512, hair_layers=8, light_dir=(math.sin(a), 0.35, math.cos(a)))['image']
                im = Image.fromarray(img)
                im.thumbnail((w, 600))
            except Exception:                  # noqa: BLE001 (preview is optional)
                self.q.put(('call', lambda: self.end_activity('light_test')))
                return

            def show():
                from PIL import ImageTk
                self._img = ImageTk.PhotoImage(im)
                self.prev.configure(image=self._img, text='')
                self.end_activity('light_test')
            self.q.put(('call', show))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ photo check
    def check_worker(self):
        """Grades photos in the background (face detection takes a moment)."""
        while True:
            item = self.check_q.get()
            r = self.rows.get(item)
            if r is None:
                continue
            try:
                from PIL import Image
                from faceforge.photocheck import check, load_rgb, open_source_image   # numpy: on first photo
                source = r['photo']
                with open_source_image(source) as image:
                    mini = source.lower().endswith('.dds') or max(image.size) <= 320
                if mini:
                    from faceforge.imageprep import enhance_photo
                    import hashlib
                    key = hashlib.sha256(os.fsencode(source) + str(os.stat(source).st_mtime_ns).encode()).hexdigest()
                    source = enhance_photo(source, os.path.join(HERE, 'cache', 'enhanced', key + '.png'), self.cfg.get('performance'))
                grade, reasons, _ = check(load_rgb(source), mini=mini)
                self.q.put(('enhanced_photo', item, source))
            except Exception as ex:            # noqa: BLE001 (unreadable file)
                grade, reasons = 'bad', [('no_face', {})]
                self.q.put(('log', f"{os.path.basename(r['photo'])}: {ex}"))
            self.q.put(('check', item, (grade, reasons)))

    def show_check(self, item):
        from faceforge.photocheck import describe
        c = self.rows.get(item, {}).get('check')
        if not c:
            self.check_lbl.configure(text=self.t('q_wait'), foreground=C_DIM)
            return
        colour = self.grade_colors[c[0]]
        txt = describe(c[1], self.cfg['lang']) or self.t('q_all_good')
        self.check_lbl.configure(text=f"{self.t('q_' + c[0])}: {txt}", foreground=colour)

    # ------------------------------------------------------------ jingle
    def play_jingle(self, force=False):
        if not (self.cfg.get('sound', True) or force):
            return
        f = self.cfg.get('sound_file') or os.path.join(HERE, 'assets', 'jingle.wav')
        try:
            import winsound
            winsound.PlaySound(f, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:                      # noqa: BLE001 (no sound device)
            self.root.bell()

    def open_out(self):
        selected = self.selected_outputs()
        d = selected[0]['out'] if selected else self.cfg['out']
        os.makedirs(d, exist_ok=True)
        os.startfile(d)

    def guess_sider(self):
        """Sider folder from the face folders (…\\<sider>\\livecpk\\…) if it has a sider.ini."""
        for f in self.cfg.get('faces', []):
            low = f.lower()
            if '\\livecpk\\' in low:
                d = f[:low.index('\\livecpk\\')]
                if os.path.exists(os.path.join(d, 'sider.ini')):
                    return d
        return ''

    def selected_outputs(self):
        self.read_form()
        sidebar = getattr(self, 'sidebar', None)
        page = sidebar.current() if sidebar else 'editor'
        if page in ('export', 'workspace'):
            faces = (self.export_page if page == 'export' else self.workspace_page).faces
            return [dict(row) for row in faces.selected()]
        return [dict(self.rows[item], out=self.rows[item].get('out', self.cfg['out']))
                for item in self.tree.selection() if self.rows[item]['id'].isdigit()]

    def open_facepack(self, rows):
        """Window for a face pack ready to share (ZIP with picture, list and instructions)."""
        from faceforge.facepack_ui import FacepackWindow
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        FacepackWindow(self, rows, VERSION, os.path.join(HERE, 'Data'),
                       lambda target, ok: self.record_history('export_zip', target, ok))

    def record_history(self, kind, target, ok=True):
        from faceforge.pages import add_history
        add_history(self.history_file, kind, target, ok)
        page = getattr(self, 'export_page', None)
        if page and page.history.winfo_exists():
            page.refresh_history()

    def export_selected(self, as_zip=False):
        from faceforge.delivery import export_player, export_zip
        rows = self.selected_outputs()
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        target = (filedialog.asksaveasfilename(defaultextension='.zip', filetypes=[('ZIP', '*.zip')],
                                               initialfile='FaceForge-Faces.zip') if as_zip
                  else filedialog.askdirectory(title=self.t('save')))
        if not target:
            return
        replace = False
        if not as_zip:
            replace = messagebox.askyesno(APP_NAME, self.t('export_replace'), parent=self.root)
        cfg = dict(self.cfg)
        if not self.confirm_export(rows, target, cfg, replace, as_zip):
            return
        self.begin_activity('manual_export', 'working')

        def finish(error=None):
            self.end_activity('manual_export', not error)
            self.record_history('export_zip' if as_zip else 'export_selected', target, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                for row in rows:
                    self.projects.record_export(row, target, 'zip' if as_zip else 'pes')
                self.log(self.t('exported', p=target))
                messagebox.showinfo(APP_NAME, self.t('exported', p=target), parent=self.root)

        def work():
            try:
                for row in rows:
                    row['group'] = self.team_folder(row['id'], cfg)
                if as_zip:
                    export_zip(rows, target, 'A')
                else:
                    for done, row in enumerate(rows, 1):
                        export_player(row['out'], target, row['id'], row.get('name', ''),
                                      cfg.get('layout', 'C'), replace=replace, group=row['group'])
                        self.q.put(('call', lambda done=done: self.activity_progress('manual_export', done, len(rows))))
            except Exception as ex:
                self.q.put(('call', lambda error=str(ex): finish(error)))
            else:
                self.q.put(('call', finish))
        threading.Thread(target=work, daemon=True).start()

    def confirm_export(self, rows, target, cfg, replace, as_zip):
        """Check the export before anything is written: errors stop it, warnings ask first."""
        from faceforge.export_check import check_export, ERROR
        checked = []
        for row in rows:
            checked.append(dict(row, group=self.team_folder(row['id'], cfg)))
        roots = [r for r in cfg.get('faces', []) if os.path.isdir(r)]
        self.root.configure(cursor='watch')
        self.root.update_idletasks()
        try:
            findings, targets = check_export(checked, target, cfg.get('layout', 'C'), replace, as_zip, roots)
            try:                                  # the quality report's own checks, before anything is written
                from faceforge import quality_center
                own, _ = quality_center.run(
                    [row for row in checked if os.path.isdir(os.path.join(row['out'], row['id']))], roots)
                findings = list(findings) + [
                    (level, code, params) for _row, level, code, params, _fix in own
                    if code == 'qc_eyes' or (level == ERROR and code in ('qc_mesh', 'qc_texture'))]
            except Exception as ex:               # noqa: BLE001 (the export check above still applies)
                self.log(str(ex))
        finally:
            self.root.configure(cursor='')

        def line(level, code, params):
            text = self.t(code if code.startswith('qc_') else 'ec_' + code, **params)
            return ('\u2717 ' if level == ERROR else '\u26a0 ') + text
        errors = [f for f in findings if f[0] == ERROR]
        shown = errors or findings
        if not shown:
            return True
        lines = [line(*f) for f in shown[:12]]
        if len(shown) > 12:
            lines.append(self.t('ec_more', n=len(shown) - 12))
        if errors:
            messagebox.showerror(self.t('ec_title'), self.t('ec_errors') + '\n\n' + '\n'.join(lines), parent=self.root)
            return False
        return messagebox.askyesno(self.t('ec_title'), self.t('ec_warn') + '\n\n' + '\n'.join(lines), parent=self.root)

    def export_blender(self):
        from faceforge.blender_export import export_blender_zip
        rows = self.selected_outputs()
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        messagebox.showinfo(APP_NAME, self.t('blender_requirements'), parent=self.root)
        row = rows[0]
        target = filedialog.asksaveasfilename(defaultextension='.zip', initialfile=f"{row['id']}-Blender.zip",
                                             filetypes=[('ZIP', '*.zip')])
        if not target:
            return
        self.begin_activity('blender_export', 'working')
        def finish(error=None):
            self.end_activity('blender_export', not error)
            self.record_history('blender_export', target, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                messagebox.showinfo(APP_NAME, self.t('exported', p=target), parent=self.root)
        def work():
            try:
                export_blender_zip(os.path.join(row['out'], row['id']), target,
                                   instructions=self.t('blender_requirements'))
            except Exception as ex:
                self.q.put(('call', lambda error=str(ex): finish(error)))
            else:
                self.q.put(('call', finish))
        threading.Thread(target=work, daemon=True).start()

    def edit_in_blender(self):
        """One click: the marked face opens in Blender; what is saved there is offered back as a copy."""
        from faceforge import blender_bridge, blender_launch
        selected = self.workspace_page.faces.selected()
        if not selected:
            messagebox.showinfo(APP_NAME, self.t('ui_pick_face'), parent=self.root)
            return
        exe = blender_launch.find_blender(self.cfg.get('blender_path', ''))
        if not exe:
            exe = filedialog.askopenfilename(parent=self.root, title='blender.exe',
                                             filetypes=[('Blender', 'blender.exe'), ('*', '*.*')])
            if not exe:
                return
        face = os.path.join(selected[0]['out'], selected[0]['id'])
        try:
            work = blender_bridge.prepare(face, os.path.join(HERE, 'Data', 'blender'))
            process = blender_bridge.open_in_blender(exe, work)
        except Exception as error:  # noqa: BLE001 (unreadable face, Blender not startable)
            messagebox.showerror(APP_NAME, str(error), parent=self.root)
            return
        if self.cfg.get('blender_path') != exe:
            self.cfg['blender_path'] = exe
            self.persist_options()
        messagebox.showinfo(APP_NAME, self.t('bb_hint'), parent=self.root)
        self.watch_blender(work, face, process, None)

    def watch_blender(self, work, face, process, seen):
        from faceforge import blender_bridge
        running = process.poll() is None
        stamp = blender_bridge.changed_at(work)
        if stamp is not None and stamp != seen:
            seen = stamp
            self.offer_blender_result(work, face)
        if running:
            self.root.after(1500, self.watch_blender, work, face, process, seen)

    def offer_blender_result(self, work, face):
        """Every save in Blender gets an answer: refused with the reason, nothing moved, or the question to take over."""
        from faceforge import blender_bridge
        try:
            check = blender_bridge.inspect(work)
            notes = ''.join(f"\n• {self.t('bb_' + code)} ({', '.join(names[:4])}{' …' if len(names) > 4 else ''})"
                            for code, names in check.findings)
            if check.blocked:
                messagebox.showerror(APP_NAME, self.t('bb_blocked') + '\n' + notes, parent=self.root)
                return
            notes = '\n\n' + self.t('bb_ignored') + notes if notes else ''
            if not check.moved:
                messagebox.showinfo(APP_NAME, self.t('bb_nothing') + notes, parent=self.root)
                return
            if not messagebox.askyesno(APP_NAME, self.t('bb_ask', n=check.moved) + notes, parent=self.root):
                return
            target = blender_bridge.publish(check, os.path.join(HERE, 'Data', 'blender', 'results'))
        except (blender_bridge.BridgeError, OSError) as error:
            code = error.args[0] if isinstance(error, blender_bridge.BridgeError) else None
            messagebox.showerror(APP_NAME, self.t('bb_' + code) if code else str(error), parent=self.root)
            return

        def open_3d():
            from faceforge.workspace import Workspace
            window = tk.Toplevel(self.root)
            window.geometry('1280x800')
            Workspace(window, self.t, str(target))
        blender_bridge.show_result(self.root, self.t, face, target, os.path.join(HERE, 'cache', 'asset-library'), open_3d)

    def open_blender(self):
        """Start Blender (saved path, else a standard install, else the user picks blender.exe once)."""
        from faceforge import blender_launch
        exe = blender_launch.find_blender(self.cfg.get('blender_path', ''))
        if not exe:
            exe = filedialog.askopenfilename(parent=self.root, title='blender.exe',
                                             filetypes=[('Blender', 'blender.exe'), ('*', '*.*')])
            if not exe:
                return
        try:
            blender_launch.launch(exe)
        except OSError as error:
            messagebox.showerror(APP_NAME, str(error), parent=self.root)
            return
        if self.cfg.get('blender_path') != exe:
            self.cfg['blender_path'] = exe
            self.persist_options()

    def import_blender(self):
        from faceforge.blender_export import import_blender_copy
        player = filedialog.askdirectory(parent=self.root, title='Blender · FPK')
        if not player:
            return
        destination = filedialog.askdirectory(parent=self.root, title=self.t('save'))
        if not destination:
            return
        self.begin_activity('blender_import', 'working')
        def finish(result=None, error=None):
            self.end_activity('blender_import', not error)
            self.record_history('Blender \u2192 PES', result or destination, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                messagebox.showinfo(APP_NAME, self.t('exported', p=result), parent=self.root)
        def work():
            try:
                result = import_blender_copy(player, destination)
            except Exception as error:
                self.q.put(('call', lambda error=str(error): finish(error=error)))
            else:
                self.q.put(('call', lambda: finish(result)))
        threading.Thread(target=work, daemon=True).start()

    def export_face(self, r, cfg):
        from faceforge.delivery import export_player
        if cfg.get('export_dir'):
            return str(export_player(cfg['out'], cfg['export_dir'], r['id'], r.get('name', ''),
                                     cfg.get('layout', 'C'), replace=True, group=self.team_folder(r['id'], cfg)))

    def open_miniface_batch(self):
        """Create many minifaces from a CSV list into the output folder."""
        from faceforge.miniface_batch_ui import MinifaceBatch
        self.read_form()
        MinifaceBatch(self.root, self.t, self.cfg['out'], C_BG)

    def open_game_center(self):
        """Game Integration Center: install the selected faces into a chosen mod folder, with undo."""
        rows = self.selected_outputs()
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('install_pick'))
            return
        from faceforge.game_center_ui import GameCenter

        def remember(path):
            self.cfg['game_mod'] = path
            self.persist_options()
        GameCenter(self.root, self.t, rows, self.cfg.get('game_mod', ''), remember, self.record_history, C_BG,
                   sider=self.sider_var.get().strip() or self.guess_sider())

    # ------------------------------------------------------------ building
    def next_custom_id(self):
        """Choose an unused six-digit face ID when a source photo has no player ID."""
        used = {str(pid) for pid in self.players}
        used.update(str(r.get('id', '')) for r in self.rows.values())
        out = self.cfg.get('out', '')
        from faceforge.team_batch import used_ids
        used.update(used_ids(out))
        # Keep IDs from inactive libraries reserved as well.
        from faceforge.face_packs import available_roots
        from faceforge.asset_catalog import read_dict
        from pathlib import Path
        inventory = read_dict(Path(HERE) / 'Data' / 'face-packs.json')
        for root in available_roots(self.cfg.get('faces', []), inventory):
            if not os.path.isdir(root):
                continue
            try:
                used.update(e.name for e in os.scandir(root) if e.is_dir() and e.name.isdigit())
            except OSError:
                continue
        for number in range(900000, 1000000):
            if str(number) not in used:
                return str(number)
        raise RuntimeError('No free custom face IDs remain in 900000–999999.')

    def start(self, only_selected, team_plan=None, overrides=None):
        if self.projects.busy or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        self.persist_options()
        items = list(self.tree.selection()) if only_selected else list(self.tree.get_children())
        if not items:
            messagebox.showinfo(APP_NAME, self.t('nothing'))
            return
        imported = [i for i in items if self.rows[i].get('imported')]
        if imported:
            self.log(self.t('import_skipped', n=len(imported)))
            items = [i for i in items if i not in imported]
            if not items:
                return
        wanted = {**self.cfg, **(overrides or {})}
        if not self.active_face_roots(wanted) and any(not os.path.isdir(self.projects.options_for(
                self.rows[item], wanted).get('base', '')) for item in items):
            messagebox.showinfo(APP_NAME, self.t('no_faces'))
            return
        if any('photo_check:' + item in self.timed_tasks for item in items):
            messagebox.showinfo(APP_NAME, self.t('q_wait'))
            return
        try:
            for item in items:
                row = self.rows[item]
                if not str(row.get('id', '')).isdigit():
                    row['id'] = self.next_custom_id()
                    row['status'] = self.t('ready')
                    self.set_row(item)
                    self.log(self.t('custom_id_log', id=row['id']))
        except RuntimeError as ex:
            messagebox.showerror(APP_NAME, str(ex))
            return
        todo = [i for i in items if self.rows[i]['id'].isdigit()]
        if len(todo) < len(items):
            self.log(self.t('missing_ids', n=len(items) - len(todo)))
        for i in todo:
            self.set_row(i, status=self.t('waiting'))
        self.progress.stop()
        self.progress.configure(mode='determinate', value=0)
        self._progress_spinning = False
        self.stop_flag.clear()
        cfg = {**self.cfg, **(overrides or {})}
        done_cb, folders = None, {}
        self.team_cleanup = None
        self.batch_plan = team_plan
        if team_plan:
            for i in todo:
                self.rows[i].pop('error', None)
                self.rows[i]['status_key'] = ''
            folders, done_cb = self.prepare_team_batch(team_plan, todo, cfg)
        else:                                    # a face with a team is built into its club folder
            folders = {i: self.team_out(self.rows[i], cfg['out']) for i in todo if not self.rows[i].get('project')}
        jobs = [(i, self.build_cmd(self.rows[i], self.projects.options_for(
            self.rows[i], dict(cfg, out=folders.get(i, cfg['out']))))) for i in todo]
        self.run_started = time.monotonic()
        self.worker = threading.Thread(target=self.run_jobs, args=(jobs, cfg), kwargs={'done_cb': done_cb}, daemon=True)
        self.worker.start()

    def prepare_team_batch(self, plan, todo, cfg):
        """Remember the teams and give each face its team folder; returns ({item: folder}, after-build)."""
        from faceforge import team_batch, team_folders
        team_folders.keep_old_folders(team_batch)
        groups, folders = {}, {}
        for item, row, _state, build, _folder in plan:
            if item in self.rows and (build or _state == team_batch.BUILT) and str(row.get('id', '')).isdigit():
                groups.setdefault(row.get('team', ''), []).append(item)
        for team, items in groups.items():
            entry = team_batch.entry_for(team, self.face_teams())
            if entry:
                try:
                    self._face_teams = team_folders.assign(self.TEAMS_FILE, [self.rows[i]['id'] for i in items],
                                                           entry['id'], entry['name'])
                except (OSError, ValueError) as error:
                    self.log(str(error))
            folder = team_batch.out_folder(cfg['out'], team, self.face_teams())
            folders.update((i, folder) for i in items)
            for item in items:
                self.set_row(item)

        self.team_cleanup = [(folders[items[0]], [self.rows[i]['id'] for i in items], items)
                             for items in groups.values()]

        def overviews():
            for items in groups.values():
                if os.path.isdir(folders[items[0]]):
                    self.make_squad_overview(folders[items[0]], items)
        return folders, overviews if cfg['render_result'] else None

    def make_squad_overview(self, out_dir, items):
        """<team folder>\\Screenshots: one picture of every player and one of all of them, from the previews."""
        from PIL import Image, ImageDraw, ImageFont
        cards = []
        folder = os.path.join(out_dir, 'Screenshots')
        for item in items:
            row = self.rows.get(item, {})
            pid = row.get('id', '')
            preview = os.path.join(out_dir, f'{pid}_vorschau.png')
            if not os.path.isfile(preview):
                continue
            try:
                im = Image.open(preview).convert('RGB')
                # photo2face preview strip: base, generated front, side, source
                front = im.crop((512, 0, 1024, 512))
                os.makedirs(folder, exist_ok=True)
                name = re.sub(r'[^\w .-]+', '_', row.get('name') or '').strip(' ._')[:60]
                front.save(os.path.join(folder, f'{name}_{pid}.png' if name else f'{pid}.png'))
                face = front.resize((256, 256), Image.Resampling.LANCZOS)
                cards.append((face, f"{row.get('name') or pid}  |  {pid}"))
            except Exception:
                continue
        if not cards:
            self.log('Squad overview skipped: no generated player previews found.')
            return
        cols, cw, ch = 4, 280, 300
        rows = (len(cards) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cw, rows * ch), (18, 30, 52))
        draw = ImageDraw.Draw(sheet)
        for n, (face, label) in enumerate(cards):
            x, y = (n % cols) * cw, (n // cols) * ch
            sheet.paste(face, (x + 12, y + 8))
            draw.text((x + 12, y + 270), label[:38], fill=(240, 245, 255))
        path = os.path.join(folder, 'squad_overview.png')
        sheet.save(path)
        self.log(f'Squad overview saved: {path}')
    def python(self):
        py = os.path.join(HERE, '.venv', 'Scripts', 'python.exe')
        return py if os.path.exists(py) else sys.executable.replace('pythonw.exe', 'python.exe')

    def build_cmd(self, r, cfg):
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'photo2face.py'), '--photo', r['photo'],
               '--base', cfg['base'], '--id', r['id'], '--out', cfg['out'], '--name', r.get('name') or '',
               '--hair-previews', str(cfg.get('hair_previews', 24)), '--scalp-mode', cfg.get('scalp_mode', 'auto')]
        for sp in r.get('sides', []):
            cmd += ['--side', sp]
        if cfg['hair']:
            cmd += ['--hair', cfg['hair']]
        # only for a real player whose recognition is not in doubt
        if cfg['hair'] == 'auto' and cfg.get('own_hair', True) and str(r['id']).isdigit() \
                and int(r['id']) in self.players and (r.get('match') or {}).get('status') != 'unsure':
            cmd.append('--own-hair')
        if not cfg['recolour']:
            cmd.append('--keep-hair-colour')
        elif cfg.get('hair_colour'):
            cmd += ['--hair-colour', cfg['hair_colour']]
        if cfg.get('beard_colour'):
            cmd += ['--beard-colour', cfg['beard_colour']]
        if cfg.get('donor_beard', 'auto') != 'auto':
            cmd += ['--donor-beard', cfg['donor_beard']]
        if cfg.get('beard_from'):
            cmd += ['--beard-from', cfg['beard_from']]
            if cfg.get('beard_part'):
                cmd += ['--beard-part', cfg['beard_part']]
        if not cfg['reshape']:
            cmd.append('--no-reshape')
        elif cfg.get('use_flame'):
            cmd.append('--flame')
        if cfg.get('geometry_light'):
            cmd.append('--geometry-light')
        if not cfg.get('skin_even', True):
            cmd.append('--no-skin-even')
        if cfg.get('skin_smooth'):
            cmd += ['--skin-smooth', '0.7']
        if cfg.get('eye_rings'):
            cmd += ['--eye-rings', '1.0']
        if not cfg.get('skin_fit', True):
            cmd.append('--no-skin-fit')
        if not cfg.get('brow_soften', True):
            cmd += ['--brow-soften', '0']
        if cfg.get('best_of') and cfg['hair'] == 'auto':
            cmd += ['--best-of', '8']
        if cfg.get('render_result'):
            cmd.append('--render-result')
        if cfg.get('render_hair'):
            cmd.append('--render-hair')
        if not cfg.get('miniface', True):
            cmd.append('--no-miniface')
        return cmd, f"--- {r['id']} {r['name']} ({os.path.basename(r['photo'])})"

    # ------------------------------------------------------------ touch-up
    def touch_up(self):
        self.asset_browser.detect_packs('editor')
        sel = self.tree.selection()
        if not sel:
            return
        self.read_form()
        item = sel[0]
        r = self.rows[item]
        manager = getattr(self, 'projects', None)
        project = manager if manager and item == manager.item else None
        if project and project.busy:
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        stored_draft = (project.state.get('draft') or {}) if project else {}
        previous_editor = getattr(self, '_face_editor', None)
        if previous_editor is not None and previous_editor.winfo_exists():
            previous_editor.lift()
            return
        from faceforge.editor import COLOUR_CONTROLS, SHAPE_CONTROLS, History, ProfileStore
        from faceforge.editor_preview import EditorPreview
        from tools.touchup import PreviewRenderer

        player_out = r.get('out', self.cfg['out'])
        info_p = os.path.join(player_out, f"{r['id']}_info.json")
        if not r['id'] or not os.path.exists(info_p):
            messagebox.showinfo(APP_NAME, self.t('touch_none'))
            return
        try:
            with open(info_p, encoding='utf-8') as stream:
                info = json.load(stream)
            if not isinstance(info, dict):
                raise ValueError('face metadata')
        except (OSError, ValueError) as error:
            self.log(str(error))
            messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=self.root)
            return
        dlg = self._face_editor = tk.Toplevel(self.root)
        from faceforge.window_memory import remember
        remember(dlg, 'face_editor', size=False)
        dlg.title(self.t('touch_title', id=r['id'], name=r['name']))
        from faceforge.ui_style import apply_window_size
        W, H = apply_window_size(dlg, self.cfg.get('editor_size', 'auto'), center=True)
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        # right column first (so it is never squeezed out) and scrollable
        wrap = ttk.Frame(dlg)
        wrap.pack(side='right', fill='y')
        scv = tk.Canvas(wrap, bg=C_BG, highlightthickness=0, width=300)
        ssb = ttk.Scrollbar(wrap, orient='vertical', command=scv.yview)
        scv.configure(yscrollcommand=ssb.set)
        scv.pack(side='left', fill='y')
        side = ttk.Frame(scv, padding=6)
        scv.create_window(0, 0, window=side, anchor='nw')
        ttk.Label(side, text=self.t('ui_sub_editor'), style='Hint.TLabel', wraplength=290,
                  justify='left').pack(fill='x', pady=(0, 8))
        def fit_tools(_event=None):
            if not side.winfo_exists():
                return
            scv.configure(scrollregion=scv.bbox('all'), width=side.winfo_reqwidth())
            if side.winfo_reqheight() > scv.winfo_height() + 2:
                if not ssb.winfo_manager():
                    ssb.pack(side='right', fill='y')
            elif ssb.winfo_manager():
                ssb.pack_forget()
                scv.yview_moveto(0)
        side.bind('<Configure>', fit_tools)
        scv.bind('<Configure>', fit_tools)
        dlg.bind('<MouseWheel>', lambda e: scv.yview_scroll(int(-e.delta / 120), 'units'))
        left = ttk.Frame(dlg)
        left.pack(side='left', fill='both', expand=True, padx=6, pady=6)
        preview = EditorPreview(left, self.t, C_PANEL, C_GLOW)
        preview.pack(fill='both', expand=True)
        preview_status = ttk.Label(left, style='Hint.TLabel')
        preview_status.pack(anchor='w')
        editor_workspace = [None]
        def update_workspace(values, strokes):
            workspace = editor_workspace[0]
            if workspace is None or workspace.closed:
                return
            folder = os.path.join(player_out, r['id'])
            if os.path.normcase(os.path.abspath(workspace.folder)) != os.path.normcase(os.path.abspath(folder)):
                return
            retouch = retouch_data(strokes)
            def draft():
                from faceforge.model_viewer import Scene
                from tools.touchup import adjusted_head, preview_textures
                head = adjusted_head(player_out, r['id'], values)
                original = os.path.join(player_out, '_original', r['id'])
                return Scene(folder, head=head, texture_overrides=preview_textures(original, values, retouch))
            workspace.set_draft(draft)

        def open_workspace():
            from faceforge.workspace import Workspace
            workspace = editor_workspace[0]
            if workspace is None or workspace.closed:
                editor_workspace[0] = Workspace(dlg, self.t, os.path.join(player_out, r['id']))
            else:
                workspace.set_folder(os.path.join(player_out, r['id']))
                workspace.win.lift()
            update_workspace(slider_values(), editing['retouch'])
        ttk.Button(left, text='3D · ' + self.t('preview'), command=open_workspace).pack(anchor='w')
        ttk.Label(left, text=self.t('tp_more'), style='Hint.TLabel', wraplength=420).pack(anchor='w')

        gallery_visible = tk.BooleanVar(value=H >= 760)
        tiles_box = ttk.LabelFrame(left, padding=4)

        def toggle_gallery():
            if gallery_visible.get():
                tiles_box.pack(fill='x', pady=(3, 0))
            else:
                tiles_box.pack_forget()

        ttk.Checkbutton(left, text=self.t('hair_preview_gallery'), variable=gallery_visible,
                        command=toggle_gallery).pack(anchor='w')
        toggle_gallery()
        tiles_canvas = tk.Canvas(tiles_box, height=min(188, max(90, H // 4)), bg=C_BG, highlightthickness=0)
        tiles_scroll = ttk.Scrollbar(tiles_box, orient='vertical', command=tiles_canvas.yview)
        tiles_hscroll = ttk.Scrollbar(tiles_box, orient='horizontal', command=tiles_canvas.xview)
        tiles_canvas.configure(yscrollcommand=tiles_scroll.set, xscrollcommand=tiles_hscroll.set)
        tiles_scroll.pack(side='right', fill='y')
        tiles_hscroll.pack(side='bottom', fill='x')
        tiles_canvas.pack(side='left', fill='both', expand=True)
        tiles_inner = ttk.Frame(tiles_canvas)
        tiles_canvas.create_window((0, 0), window=tiles_inner, anchor='nw')
        tiles_inner.bind('<Configure>', lambda e: tiles_canvas.configure(scrollregion=tiles_canvas.bbox('all')))
        box = ttk.LabelFrame(side, text=self.t('colours'), padding=6)
        box.pack(fill='x')
        adj = stored_draft.get('values', info.get('adjust') or {})
        vars_ = {}
        scales = []

        def add_controls(frame, controls):
            for key, low, high in controls:
                ttk.Label(frame, text=self.t(key)).pack(anchor='w')
                value = tk.DoubleVar(value=adj.get(key, 0))
                row = ttk.Frame(frame)
                row.pack(fill='x')
                scale = ttk.Scale(row, from_=low, to=high, variable=value, length=220)
                scale.pack(side='left')
                display = tk.StringVar(value=str(round(value.get())))
                ttk.Label(row, textvariable=display, width=5).pack(side='left')
                value.trace_add('write', lambda *_args, v=value, d=display: d.set(str(round(v.get()))))
                vars_[key] = value
                scales.append(scale)

        add_controls(box, COLOUR_CONTROLS)
        sbox = ttk.LabelFrame(side, text=self.t('shape_box'), padding=6)
        add_controls(sbox, SHAPE_CONTROLS)
        status = ttk.Label(side, text='', style='Status.TLabel')
        dlg_bar = self.dlg_bar = ttk.Progressbar(side, mode='determinate', maximum=1000, length=260,
                                       style='Glow.Horizontal.TProgressbar')

        def run(cmd, title, after=None, cleanup=None):
            if (project and project.busy) or (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                messagebox.showinfo(APP_NAME, self.t('busy'), parent=dlg)
                if cleanup:
                    cleanup()
                return
            live['revision'] += 1
            status.configure(text=self.t('working'))
            if 'touchup.py' in cmd[4]:                 # no steps: running light
                dlg_bar.configure(mode='indeterminate')
                dlg_bar.start(12)
            self.progress.stop()
            self.progress.configure(mode='determinate', value=0)
            self._progress_spinning = False
            self.stop_flag.clear()

            def finish():
                if cleanup:
                    cleanup()
                succeeded = self.rows.get(item, {}).get('status') == self.t('done')
                self.progress.stop()
                self.progress.configure(mode='determinate', value=1000 if succeeded else 0)
                self._progress_spinning = False
                if dlg.winfo_exists():
                    status.configure(text='')
                    dlg_bar.stop()
                    dlg_bar.configure(mode='determinate', value=1000 if succeeded else 0)
                    if succeeded and after:
                        after()
                    if succeeded and project:
                        capture_project_draft()
                        project.next_save = time.monotonic() + 1
                    dlg.after(100, refresh_live)
                self.show_preview()
                if getattr(self, 'run_started', None) is None:
                    self.status_lbl.configure(text=self.t('idle'))

            self.run_started = time.monotonic()
            self.worker = threading.Thread(target=self.run_jobs, args=([(item, (cmd, title))], dict(self.cfg, out=player_out)),
                                           kwargs={'done_cb': finish}, daemon=True)
            self.worker.start()

        live = {'timer': None, 'revision': 0, 'running': False, 'original': None,
                'frame': None, 'generation': 0, 'key': None,
                'renderer': PreviewRenderer(player_out, r['id'])}
        editing = {'gesture': False, 'loading': False, 'retouch': tuple(
            tuple(group) for group in stored_draft.get('retouch', (info.get('retouch') or (),
                                                                   info.get('hair_retouch') or ())))}

        warned = set()

        def retouch_data(strokes):
            return dict(zip(('retouch', 'hair_retouch'), strokes))

        def close_editor():
            capture_project_draft()
            if live['timer'] is not None:
                dlg.after_cancel(live['timer'])
            dlg.destroy()

        dlg.protocol('WM_DELETE_WINDOW', close_editor)

        def report(key, error):
            self.log(f"{self.t(key)} {error}")
            messagebox.showerror(APP_NAME, self.t(key), parent=dlg)

        def slider_values():
            return {key: round(var.get()) for key, var in vars_.items()}

        def snapshot():
            return tuple(slider_values().values()), editing['retouch']

        history = History(snapshot())

        def deserialize(snapshot):
            values, strokes = snapshot
            if type(strokes) is int:
                strokes = stored_draft['history_brushes'][strokes]
            return tuple(values), tuple(tuple(group) for group in strokes)

        if project:
            history.past = [deserialize(entry) for entry in stored_draft.get('undo', [])[-64:]]
            history.future = [deserialize(entry) for entry in stored_draft.get('redo', [])[-64:]]
            viewport_state = stored_draft.get('viewport', {})
            preview.zoom = viewport_state.get('zoom')
            preview.pan = tuple(viewport_state.get('pan', (0, 0)))
            preview.divider = viewport_state.get('divider', .5)
            preview.mode.set(viewport_state.get('mode', 'off'))

        def capture_project_draft():
            if project:
                brush_states = []

                def pack_history(stack):
                    entries = []
                    for values, strokes in stack:
                        if strokes not in brush_states:
                            brush_states.append(strokes)
                        entries.append((values, brush_states.index(strokes)))
                    return entries

                draft = dict(values=slider_values(), retouch=editing['retouch'], undo=pack_history(history.past),
                             redo=pack_history(history.future), history_brushes=brush_states,
                             viewport=dict(zoom=preview.zoom, pan=preview.pan,
                                           divider=preview.divider, mode=preview.mode.get()))
                if 'draft_selection' in rebuild_capture:
                    draft['build'] = rebuild_capture['draft_selection']()
                    draft['build_codes'] = True
                project.mark(draft)

        rebuild_capture = {}
        preview.changed = capture_project_draft

        def update_history_buttons():
            undo_button.state(['!disabled' if history.past else 'disabled'])
            redo_button.state(['!disabled' if history.future else 'disabled'])

        def record():
            history.record(snapshot())
            update_history_buttons()
            capture_project_draft()

        def restore(values, retouch=None, record_change=True):
            editing['loading'] = True
            try:
                for key, value in values.items():
                    vars_[key].set(value)
                if retouch is not None:
                    editing['retouch'] = retouch
            finally:
                editing['loading'] = False
            if record_change:
                record()
            refresh_live()

        def travel(operation):
            values, strokes = operation()
            restore(dict(zip(vars_, values)), strokes, record_change=False)
            update_history_buttons()
            capture_project_draft()
            return 'break'

        def refresh_live(*_):
            live['revision'] += 1
            if live['timer'] is not None:
                dlg.after_cancel(live['timer'])
            live['timer'] = dlg.after(160, render_live)

        def render_live():
            live['timer'] = None
            if live['running']:
                return
            if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                live['timer'] = dlg.after(180, render_live)
                return
            revision, generation = live['revision'], live['generation']
            values = slider_values()
            strokes = editing['retouch']
            key = (generation, tuple(values.values()), strokes)
            if live['key'] == key:
                return
            update_workspace(values, strokes)
            original, frame = live['original'], live['frame']
            renderer = live['renderer']
            live['running'] = True

            def finish(image, before, view_frame, error=None):
                live['running'] = False
                if not dlg.winfo_exists():
                    return
                if generation == live['generation']:
                    live['original'], live['frame'] = before, view_frame
                if revision != live['revision']:
                    if live['timer'] is None:
                        refresh_live()
                    return
                if error:
                    live['key'] = None
                    preview.note = self.t('ed_preview_error')
                    preview_status.configure(text=preview.note if image is not None else '')
                    preview.set_images(image)
                    if error not in warned:
                        warned.add(error)
                        self.log(f"{preview.note} {error}")
                    return
                live['key'] = key
                preview_status.configure(text='')
                preview.set_images(image, before)

            def worker():
                before, view_frame = original, frame
                try:
                    if before is None:
                        before, view_frame = renderer.render({}, baseline=True)
                    if any(values.values()) or any(strokes):
                        image, _ = renderer.render(values, frame=view_frame, retouch=retouch_data(strokes))
                    else:
                        image = before
                except Exception as exc:
                    from PIL import Image
                    fallback = before
                    try:
                        path = os.path.join(player_out, r['id'] + '_vorschau.png')
                        if os.path.isfile(path):
                            with Image.open(path) as saved:
                                fallback = saved.crop((512, 0, 1024, 512)).convert('RGB')
                        elif fallback is None:
                            with Image.open(r['photo']) as source:
                                source.thumbnail((512, 512))
                                fallback = source.convert('RGB')
                    except (OSError, ValueError):
                        pass
                    self.q.put(('call', lambda error=str(exc): finish(fallback, before, view_frame, error)))
                else:
                    self.q.put(('call', lambda: finish(image, before, view_frame)))
            threading.Thread(target=worker, daemon=True).start()

        def value_changed(*_):
            if not editing['loading']:
                if not editing['gesture']:
                    record()
                else:
                    capture_project_draft()
                refresh_live()

        def begin_gesture(_):
            editing['gesture'] = True

        def end_gesture(_):
            editing['gesture'] = False
            record()

        for scale in scales:
            scale.bind('<ButtonPress-1>', begin_gesture, add='+')
            scale.bind('<ButtonRelease-1>', end_gesture, add='+')
        for var in vars_.values():
            var.trace_add('write', value_changed)

        def apply(sliders_only=False, retouch=None):
            if retouch is None and not sliders_only and rebuild_settings() != saved_settings:
                rebuild()
                return
            cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'touchup.py'),
                   '--out', player_out, '--id', r['id'], '--render-result']
            from pathlib import Path
            from tempfile import TemporaryDirectory
            from faceforge.editor import write_json
            if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                messagebox.showinfo(APP_NAME, self.t('busy'), parent=dlg)
                return
            try:
                payload = TemporaryDirectory(prefix='faceforge-editor-')
                with_file = Path(payload.name) / 'retouch.json'
                write_json(with_file, retouch_data(retouch if retouch is not None else editing['retouch']))
            except (OSError, ValueError) as error:
                report('ed_save_error', error)
                return
            if retouch is not None:
                restore({}, retouch)
            cmd.extend(('--retouch-file', str(with_file)))
            for key, value in slider_values().items():
                cmd += ['--' + key.replace('_', '-'), str(value)]

            def saved():
                live['key'] = None

            run(cmd, f"--- {r['id']} {self.t('touchup')}", after=saved, cleanup=payload.cleanup)

        actions = ttk.Frame(side)
        actions.pack(fill='x', before=box)
        ttk.Button(actions, text=self.t('apply'), command=apply,
                   style='Accent.TButton').pack(side='left')
        undo_button = ttk.Button(actions, text=self.t('rt_undo'), command=lambda: travel(history.undo))
        undo_button.pack(side='left', padx=4)
        redo_button = ttk.Button(actions, text=self.t('ed_redo'), command=lambda: travel(history.redo))
        redo_button.pack(side='left')
        update_history_buttons()
        dlg.bind('<Control-z>', lambda _: travel(history.undo))
        dlg.bind('<Control-y>', lambda _: travel(history.redo))
        from faceforge.ui_style import fit_texts
        dlg.after_idle(fit_texts, dlg)

        ttk.Button(box, text=self.t('reset'),
                   command=lambda: restore({key: 0 for key, _, _ in COLOUR_CONTROLS})).pack(anchor='w')
        ttk.Button(side, text=self.t('ed_restore'),
                   command=lambda: restore(dict.fromkeys(vars_, 0), ((), ()))).pack(anchor='w')
        sbox.pack(fill='x', pady=(8, 0))

        profile_box = ttk.LabelFrame(side, text=self.t('ed_profiles'), padding=6)
        profile_box.pack(fill='x', before=sbox)
        store = ProfileStore(os.path.join(HERE, 'Data', 'editor-profiles.json'))
        selection = tk.StringVar()
        profiles = ttk.Combobox(profile_box, textvariable=selection, state='readonly', width=25)
        profiles.pack(fill='x')

        def list_profiles(data, selected=''):
            profiles.configure(values=sorted(data, key=str.casefold))
            selection.set(selected if selected in data else next(iter(data), ''))

        def profile_action(action):
            name = selection.get()
            try:
                if action == 'load' and name:
                    restore(store.read()[name])
                elif action in ('new', 'rename') and (name or action == 'new'):
                    label = self.t('ed_rename' if action == 'rename' else 'save')
                    chosen = simpledialog.askstring(label, self.t('ed_profiles'), parent=dlg,
                                                    initialvalue=name if action == 'rename' else '')
                    if chosen is not None:
                        chosen = store.name(chosen)
                        data = (store.change(chosen, old=name) if action == 'rename'
                                else store.change(chosen, values=slider_values()))
                        list_profiles(data, chosen)
                elif action == 'delete' and name:
                    if messagebox.askyesno(APP_NAME, f"{self.t('ed_delete')} «{name}»?", parent=dlg):
                        list_profiles(store.change(None, old=name))
            except (OSError, ValueError, KeyError) as error:
                report('ed_profile_error', error)

        for row_actions in ((('ed_load', 'load'), ('save', 'new')),
                            (('ed_rename', 'rename'), ('ed_delete', 'delete'))):
            row = ttk.Frame(profile_box)
            row.pack(fill='x')
            for label, action in row_actions:
                ttk.Button(row, text=self.t(label), command=lambda a=action: profile_action(a)).pack(side='left')
        try:
            list_profiles(store.read())
        except (OSError, ValueError) as error:
            dlg.after_idle(lambda err=error: report('ed_profile_error', err))
        ttk.Button(side, text=self.t('retouch_btn'), style='Accent.TButton',
                   command=lambda: self.open_retouch(dict(r, out=player_out), dlg, apply, editing['retouch'], slider_values())).pack(anchor='w', pady=(8, 0))

        rb = ttk.LabelFrame(side, text=self.t('rebuild_box'), padding=6)
        rb.pack(fill='x', pady=(10, 0))
        ttk.Label(rb, text=self.t('base')).pack(anchor='w')
        base_v = tk.StringVar(value=os.path.basename(info.get('base', '')) or self.cfg['base'])
        base_list = list(dict.fromkeys([os.path.basename(info.get('base', '')), *info.get('base_suggestions', [])]))
        ttk.Combobox(rb, textvariable=base_v, width=18,
                     values=[b for b in base_list if b] + [self.t('base_auto')]).pack(anchor='w')
        ttk.Label(rb, text=self.t('hair')).pack(anchor='w', pady=(4, 0))
        cur_hair = os.path.basename(info.get('hair', ''))
        if info.get('hair_mode') in ('bald', 'undercut'):
            cur_hair = self.t('hair_' + info['hair_mode'])
        hair_v = tk.StringVar(value=cur_hair or self.t('hair_base'))
        hair_categories = {}
        try:
            from faceforge.hairmatch import INDEX as HAIR_INDEX, catalog as hair_catalog
            if os.path.isfile(HAIR_INDEX):
                hair_index = json.load(open(HAIR_INDEX, encoding='utf-8'))
                roots = self.active_face_roots(self.cfg)
                root_keys = {os.path.normcase(os.path.abspath(root)) for root in roots}
                hair_index['heads'] = {path: entry for path, entry in hair_index.get('heads', {}).items()
                                       if os.path.normcase(os.path.abspath(os.path.dirname(path))) in root_keys}
                hair_categories = hair_catalog(hair_index,
                                               exclude=[os.path.join(root, r['id']) for root in roots])
                hair_categories['beard'] = list({entry['id']: entry for group in hair_categories.values()
                                                  for entry in group if entry.get('beard', 0) > 0.02}.values())
        except Exception:  # noqa: BLE001 - manual donor IDs remain available without an index
            hair_categories = {}
        cat_keys = ('short', 'medium', 'long', 'high_volume', 'ponytail_bun', 'buzz', 'bald', 'beard')
        donor_by_cat = {k: list(dict.fromkeys(x.get('id', '') for x in hair_categories.get(k, []) if x.get('id')))
                        for k in cat_keys}
        all_donors = list(dict.fromkeys(x for k in cat_keys for x in donor_by_cat[k]))
        hair_cat_v = tk.StringVar(value=self.t('hair_cat_all'))
        cat_display = {self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k): k for k in cat_keys}
        cat_display[self.t('hair_cat_all')] = 'all'
        ttk.Label(rb, text=self.t('hair_category')).pack(anchor='w', pady=(4, 0))
        cat_cb = ttk.Combobox(rb, textvariable=hair_cat_v, width=22, state='readonly',
                              values=list(cat_display)[-1:] + list(cat_display)[:-1])
        cat_cb.pack(anchor='w')
        active_settings = self.cfg.get('face_packs', {})
        restrict_packs = active_settings.get('active_packs') is not None or bool(active_settings.get('active_limit'))
        suggestions = [pid for pid in info.get('suggestions', []) if not restrict_packs or pid in all_donors]
        all_ids = list(dict.fromkeys([*suggestions, *all_donors]))
        modes = {self.t('hair_' + k): '' if k == 'base' else k
                 for k in ('auto', 'buzz', 'tail', 'undercut', 'bald', 'base')}
        ttk.Label(rb, text=self.t('hair_donor_search')).pack(anchor='w', pady=(4, 0))
        donor_query = tk.StringVar()
        search_entry = ttk.Entry(rb, textvariable=donor_query, width=22)
        search_entry.pack(anchor='w')
        donor_sort = tk.BooleanVar(value=False)
        ttk.Checkbutton(rb, text=self.t('ab_sort') + ' (A–Z)', variable=donor_sort,
                        command=lambda: filter_donors()).pack(anchor='w')
        hair_cb = ttk.Combobox(rb, textvariable=hair_v, width=22)
        hair_cb.pack(anchor='w')
        match_label = ttk.Label(rb, style='Hint.TLabel', wraplength=260)
        match_label.pack(anchor='w')

        known = {os.path.basename(p): p for p in (info.get('base', ''), info.get('hair', ''),
                                                 *info.get('suggestion_dirs', []), *info.get('base_dirs', [])) if p}
        catalog_dirs = {entry['id']: entry['dir'] for group in hair_categories.values() for entry in group}

        def donor_folder(value):
            from faceforge.setupcheck import find_head
            for path in (known.get(value), value):
                if path and os.path.isfile(os.path.join(path, '#Win', 'face.fpk')):
                    return os.path.abspath(path)
            path = find_head(self.active_face_roots(self.cfg), value) if value.isdecimal() else None
            cached = catalog_dirs.get(value)
            if path:
                return path
            if cached and os.path.isfile(os.path.join(cached, '#Win', 'face.fpk')):
                return cached
            return None

        def pick_beard():
            from faceforge.hair_beard_ui import BeardPicker
            reference = donor_folder(info.get('base', '')) or donor_folder(info.get('hair', ''))
            if reference is None:
                messagebox.showinfo(APP_NAME, self.t('hair_donor_pick'), parent=dlg)
                return
            BeardPicker(self, dlg, all_ids, donor_folder, reference, beard_from_v.set,
                        self.active_face_roots(self.cfg), r.get('photo') or '')

        def preview_path(donor):
            category = cat_display.get(hair_cat_v.get(), 'all')
            exact = catalog_dirs.get(donor) if category != 'all' else None
            return exact if exact and os.path.isfile(os.path.join(exact, '#Win', 'face.fpk')) else donor_folder(donor)

        def open_donor_workspace():
            path = donor_folder(hair_v.get().strip())
            if path:
                from faceforge.workspace import Workspace
                Workspace(dlg, self.t, path)
            else:
                messagebox.showinfo(APP_NAME, self.t('hair_donor_pick'), parent=dlg)

        def choose_preview(donor, path):
            if path:
                known[donor] = path
            hair_v.set(donor)

        def apply_preview(donor, path):
            choose_preview(donor, path)
            edited = any((info.get('adjust') or {}).values()) or info.get('retouch') or info.get('hair_retouch')
            if not edited or messagebox.askyesno(APP_NAME, self.t('hair_replace_edits'), parent=dlg):
                rebuild()
            return 'break'

        from faceforge.editor_preview import HairCategoryGallery
        gallery = HairCategoryGallery(tiles_inner, self.t, hair_v, preview_path, choose_preview, apply_preview,
                                       os.path.join(HERE, 'cache', 'asset-library'),
                                       self.cfg.get('performance', {}).get('cache_mb', 256))
        gallery.pack(fill='both', expand=True)

        def filter_donors(*_):
            key = cat_display.get(hair_cat_v.get(), 'all')
            ids = all_ids if key == 'all' else donor_by_cat[key]
            query = donor_query.get().strip()
            matches = [pid for pid in ids if query in pid] if query else ids
            if donor_sort.get():
                matches = sorted(matches, key=str.casefold)
            if query in matches:
                matches = [query, *(pid for pid in matches if pid != query)]
            visible = matches[:100]
            hair_cb.configure(values=visible if query else [*modes, *visible])
            match_label.configure(text=self.t('hair_donor_matches', shown=len(visible), total=len(matches)))
            if key != 'all' or query:
                gallery_visible.set(True)
                toggle_gallery()
            sheet = os.path.join(player_out, f"{r['id']}_haar_vorschlaege.png") if key == 'all' else None
            gallery.set_items(matches, sheet, info.get('suggestions', []) if sheet else ())
            tiles_canvas.yview_moveto(0)
            tiles_canvas.xview_moveto(0)
            return matches

        def select_donor(_event):
            matches = filter_donors()
            query = donor_query.get().strip()
            if query and (len(matches) == 1 or matches and matches[0] == query):
                hair_v.set(matches[0])

        cat_cb.bind('<<ComboboxSelected>>', filter_donors)
        donor_query.trace_add('write', filter_donors)
        search_entry.bind('<Return>', select_donor)
        filter_donors()
        ttk.Label(rb, text=self.t('suggest_hint'), style='Hint.TLabel', wraplength=260).pack(anchor='w')
        ttk.Label(rb, text=self.t('colour')).pack(anchor='w', pady=(4, 0))
        col_v = tk.StringVar(value=colour_label(info.get('hair_colour', self.cfg.get('hair_colour', '')),
                                                self.cfg['lang']))
        ttk.Combobox(rb, textvariable=col_v, width=18, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(anchor='w')
        ttk.Label(rb, text=self.t('dbeard')).pack(anchor='w', pady=(4, 0))
        db_v = tk.StringVar(value=beard_label(info.get('donor_beard', 'auto'), self.cfg['lang']))
        ttk.Combobox(rb, textvariable=db_v, width=18, state='readonly',
                     values=beard_labels(self.cfg['lang'])).pack(anchor='w')
        ttk.Label(rb, text=self.t('pack_beard_colour')).pack(anchor='w', pady=(4, 0))
        beard_col_v = tk.StringVar(value=colour_label(info.get('beard_colour', ''), self.cfg['lang']))
        ttk.Combobox(rb, textvariable=beard_col_v, width=18, state='readonly', values=colour_labels(self.cfg['lang'])).pack(anchor='w')
        ttk.Label(rb, text=self.t('beard_from'), wraplength=260).pack(anchor='w', pady=(4, 0))
        beard_from_v = tk.StringVar(value=info.get('beard_from', ''))
        ttk.Entry(rb, textvariable=beard_from_v, width=20).pack(anchor='w')
        beard_parts = {'': self.t('hs_beard_all'), 'moustache': self.t('hs_beard_moustache'), 'chin': self.t('hs_beard_chin')}
        beard_part_codes = {label: code for code, label in beard_parts.items()}
        beard_part_v = tk.StringVar(value=beard_parts.get(info.get('beard_part', ''), beard_parts['']))
        ttk.Combobox(rb, textvariable=beard_part_v, width=22, state='readonly',
                     values=list(beard_parts.values())).pack(anchor='w', pady=(2, 2))
        ttk.Button(rb, text=self.t('beard_pick'), command=lambda: pick_beard()).pack(anchor='w')
        rec_v = tk.BooleanVar(value=info.get('recolour', True))
        ttk.Checkbutton(rb, text=self.t('recolour'), variable=rec_v).pack(anchor='w')
        ttk.Label(rb, text=self.t('scalp_mode')).pack(anchor='w', pady=(4, 0))
        scalp_key = info.get('scalp_mode', self.cfg['scalp_mode'])
        scalp_v = tk.StringVar(value=self.t('scalp_' + scalp_key)
                              if scalp_key in self.scalp_labels.values() else self.t('scalp_auto'))
        ttk.Combobox(rb, textvariable=scalp_v, values=list(self.scalp_labels), width=20,
                     state='readonly').pack(anchor='w')
        shp_v = tk.BooleanVar(value=info.get('reshape', True))
        ttk.Checkbutton(rb, text=self.t('reshape'), variable=shp_v).pack(anchor='w')
        flame_available = os.path.isfile(FLAME_MODEL)
        flame_v = tk.BooleanVar(value=flame_available and info.get('use_flame', self.cfg['use_flame']))
        flame_check = ttk.Checkbutton(rb, text=self.t('flame_fit'), variable=flame_v)
        flame_check.pack(anchor='w')
        if not flame_available:
            flame_check.state(['disabled'])
        geometry_light_v = tk.BooleanVar(value=info.get('geometry_light', self.cfg['geometry_light']))
        ttk.Checkbutton(rb, text=self.t('geometry_light'), variable=geometry_light_v).pack(anchor='w')

        def preview_donor():
            path = donor_folder(hair_v.get().strip())
            if path is None:
                messagebox.showinfo(APP_NAME, self.t('hair_donor_pick'), parent=dlg)
                return
            preview = tk.Toplevel(dlg)
            preview.title(self.t('hair_donor_caption', id=os.path.basename(path)))
            preview.transient(dlg)
            label = ttk.Label(preview, text=self.t('pv_wait'), padding=8)
            label.pack()
            preview_btn.state(['disabled'])

            def show_result(sheet=None, error=None):
                if preview_btn.winfo_exists():
                    preview_btn.state(['!disabled'])
                if not preview.winfo_exists():
                    return
                if error is not None:
                    label.configure(text=error, wraplength=520)
                    return
                from PIL import ImageTk
                label.image = ImageTk.PhotoImage(sheet)
                label.configure(image=label.image, text='')

            def work():
                try:
                    from PIL import Image
                    from faceforge.head import Head
                    from faceforge.reshape import _yaw
                    head = Head(path)
                    sheet = Image.new('RGB', (640, 320))
                    for x, angle in ((0, 0), (320, 45)):
                        rendered = head.render(320, rotation=_yaw(angle), hair_layers=8)
                        sheet.paste(Image.fromarray(rendered['image']), (x, 0))
                except Exception as ex:
                    self.q.put(('call', lambda error=str(ex): show_result(error=error)))
                else:
                    self.q.put(('call', lambda: show_result(sheet=sheet)))

            threading.Thread(target=work, daemon=True).start()

        preview_btn = ttk.Button(rb, text=self.t('hair_donor_preview'), command=preview_donor)
        preview_btn.pack(anchor='w', pady=(6, 0))
        ttk.Button(rb, text='3D · ' + self.t('hair_donor_preview'), command=open_donor_workspace).pack(anchor='w')


        def rebuild_settings():
            return (base_v.get(), hair_v.get(), rec_v.get(), shp_v.get(), flame_v.get(),
                    geometry_light_v.get(), scalp_v.get(), col_v.get(), db_v.get(), beard_col_v.get(),
                    beard_from_v.get(), beard_part_v.get())

        saved_settings = rebuild_settings()
        build_variables = (base_v, hair_v, rec_v, shp_v, flame_v, geometry_light_v, scalp_v, col_v, db_v, beard_col_v, beard_from_v,
                           beard_part_v)
        if project:
            stored_build = stored_draft.get('build', ())
            if len(stored_build) == len(build_variables) - 3:        # draft from before the beard colour
                stored_build = (*stored_build, '' if stored_draft.get('build_codes') else colour_label('', self.cfg['lang']))
            if len(stored_build) == len(build_variables) - 2:        # draft from before the second beard donor
                stored_build = (*stored_build, '')
            if len(stored_build) == len(build_variables) - 1:        # draft from before the beard part
                stored_build = (*stored_build, '' if stored_draft.get('build_codes') else beard_parts[''])
            if len(stored_build) == len(build_variables):
                if stored_draft.get('build_codes'):
                    b, h, rec, shp, flame, light, scalp, colour, beard, beard_colour, beard_from, part = stored_build
                    hair_codes = {code: label for label, code in modes.items()}
                    stored_build = (self.t('base_auto') if b == 'auto' else b, hair_codes.get(h, h),
                                    rec, shp, flame and flame_available, light, self.t('scalp_' + scalp),
                                    colour_label(colour, self.cfg['lang']), beard_label(beard, self.cfg['lang']),
                                    colour_label(beard_colour, self.cfg['lang']), beard_from,
                                    beard_parts.get(part, beard_parts['']))
                for variable, value in zip(build_variables, stored_build):
                    variable.set(value)

            def build_codes():
                b, h, rec, shp, flame, light, scalp, colour, beard, beard_colour, beard_from, part = rebuild_settings()
                return (base_key(b), modes.get(h, h), rec, shp, flame, light,
                        self.scalp_labels.get(scalp, 'auto'), colour_key(colour), beard_key(beard), colour_key(beard_colour), beard_from,
                        beard_part_codes.get(part, ''))

            rebuild_capture['draft_selection'] = build_codes
            for variable in build_variables:
                variable.trace_add('write', lambda *_: capture_project_draft())

        def rebuild_command():
            value = hair_v.get().strip()
            h = modes[value] if value in modes else donor_folder(value) or value
            b = base_key(base_v.get())
            base = known.get(b)
            cfg = dict(self.cfg, out=player_out, base=base if base and os.path.isdir(base) else b, hair=h,
                       recolour=rec_v.get(), reshape=shp_v.get(),
                       use_flame=flame_v.get(),
                       geometry_light=geometry_light_v.get(),
                       scalp_mode=self.scalp_labels.get(scalp_v.get(), 'auto'),
                       hair_colour=colour_key(col_v.get()), beard_colour=colour_key(beard_col_v.get()), donor_beard=beard_key(db_v.get()))
            donor = beard_from_v.get().strip()
            cfg['beard_from'] = donor_folder(donor) or donor
            cfg['beard_part'] = beard_part_codes.get(beard_part_v.get(), '')
            cfg['render_result'] = True
            cfg['render_hair'] = cfg['render_hair'] or os.path.isfile(
                os.path.join(player_out, r['id'] + '_haar_vorschlaege.png'))
            return self.build_cmd(r, cfg)

        def rebuild():
            options = rebuild_settings()
            cmd, title = rebuild_command()

            def restore_adjustments():
                nonlocal saved_settings
                saved_settings = options
                editing['retouch'] = ((), ())
                history.past.clear()
                history.future.clear()
                history.current = snapshot()
                update_history_buttons()
                live.update(original=None, frame=None, key=None, generation=live['generation'] + 1,
                            renderer=PreviewRenderer(player_out, r['id']))
                # Let the completed worker return before starting the slider pass.
                dlg.after(100, lambda: apply(sliders_only=True))
            run(cmd, title, after=restore_adjustments)
        ttk.Button(rb, text=self.t('rebuild'), command=rebuild).pack(anchor='w', pady=(6, 0))

        def show_hair():
            path = os.path.join(player_out, f"{r['id']}_haar_vorschlaege.png")
            if info.get('suggestions') and os.path.isfile(path):
                os.startfile(path)
                return
            cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'hair_gallery.py'),
                   '--out', player_out, '--id', r['id'], '--count', str(self.cfg['hair_previews'])]

            def refresh_gallery():
                with open(info_p, encoding='utf-8') as stream:
                    updated = json.load(stream)
                for key in ('suggestions', 'suggestion_dirs'):
                    info[key] = updated[key]
                known.update({os.path.basename(path): path for path in info['suggestion_dirs']})
                all_ids[:] = list(dict.fromkeys([*info['suggestions'], *all_donors]))
                filter_donors()
            run(cmd, self.t('show_hair'), after=refresh_gallery)
        ttk.Button(side, text=self.t('show_hair'), command=show_hair).pack(anchor='w', pady=(10, 0))

        def take_variant(folder):
            hair_v.set(folder)
            rebuild()

        def show_variants():
            try:
                with open(info_p, encoding='utf-8') as stream:
                    variants = json.load(stream).get('variants') or []
            except (OSError, ValueError):
                variants = []
            self.show_variants(dlg, variants, take_variant)
        ttk.Button(side, text=self.t('variants'), command=show_variants).pack(anchor='w', pady=(4, 0))

        def take_change(entry):
            change = entry['change']
            if 'donor_beard' in change:
                db_v.set(beard_label(change['donor_beard'], self.cfg['lang']))
            if 'beard_from' in change:
                beard_from_v.set(change['beard_from'] or '')
                beard_part_v.set(beard_parts[''])
            if 'recolour' in change:
                rec_v.set(change['recolour'])
                col_v.set(colour_label(change['colour'] or '', self.cfg['lang']))
            if 'geometry_light' in change:
                geometry_light_v.set(change['geometry_light'])
            rebuild()

        def change_text(entry):
            change = entry['change']
            lines = []
            if change.get('beard_from'):
                lines.append(self.t('ab_beard') + ': ' + os.path.basename(change['beard_from']))
            elif 'donor_beard' in change:
                lines.append(self.t('dbeard') + ' ' + beard_label(change['donor_beard'], self.cfg['lang']))
            if 'recolour' in change:
                lines.append(self.t('colour') + ' ' + colour_label(change['colour'] or '', self.cfg['lang']))
            if 'geometry_light' in change:
                lines.append(self.t('geometry_light') + (' ✓' if change['geometry_light'] else ' ✗'))
            return '\n'.join(lines) or self.t('refine_now')

        def show_refined():
            try:
                with open(info_p, encoding='utf-8') as stream:
                    found = json.load(stream).get('refined') or []
            except (OSError, ValueError):
                found = []
            if len(found) < 2:
                messagebox.showinfo(APP_NAME, self.t('refine_none' if found else 'quality_unmeasured'), parent=dlg)
                return
            self.show_variants(dlg, found, take_change, change_text)

        def improve():
            cmd, title = rebuild_command()
            run([*cmd, '--refine'], title, after=show_refined)
        ttk.Button(side, text=self.t('refine'), command=improve).pack(anchor='w', pady=(4, 0))

        def check_quality():
            from faceforge.quality import face_check
            try:
                with open(info_p, encoding='utf-8') as stream:
                    saved = json.load(stream)
            except (OSError, ValueError):
                saved = {}
            roots = [os.path.dirname(saved[k]) for k in ('base', 'hair') if saved.get(k)]
            rows = face_check(os.path.join(player_out, r['id']), saved.get('measures'), [player_out, *roots])
            text = '\n\n'.join(self.t(key, **detail) if isinstance(detail, dict) else
                               self.t(key) + (': ' + detail if detail else '') for key, detail in rows)
            messagebox.showinfo(APP_NAME, text, parent=dlg)
        ttk.Button(side, text=self.t('quality_check'), command=check_quality).pack(anchor='w', pady=(4, 0))
        dlg_bar.pack(anchor='w', pady=(14, 2))
        status.pack(anchor='w', pady=2)
        self.dlg_eta = ttk.Label(side, text='', style='Hint.TLabel')
        self.dlg_eta.pack(anchor='w')
        refresh_live()

    def show_variants(self, parent, variants, take, describe=None):
        """The built hair variants side by side, each with what does not match the photo.  describe(variant): text of
        a suggestion of --refine; the first of those is the face as it is, take() then gets the whole entry."""
        from faceforge.face_score import issues, score
        from PIL import Image, ImageTk
        variants = [v for v in variants if os.path.isfile(v.get('preview', ''))]
        if not variants:
            messagebox.showinfo(APP_NAME, self.t('variants_none'), parent=parent)
            return None
        win = tk.Toplevel(parent)
        win.title(APP_NAME + ' – ' + self.t('variants'))
        win.configure(bg=C_BG)
        columns = min(5, len(variants) + 1)
        win.images = []
        cell = ttk.Frame(win, padding=6)                       # the photo first, to compare against
        cell.grid(row=0, column=0, sticky='n')
        with Image.open(variants[0]['preview']) as strip:
            photo = strip.convert('RGB').crop((1536, 0, strip.width, 512))
        photo.thumbnail((220, 220), Image.Resampling.LANCZOS)
        win.images.append(ImageTk.PhotoImage(photo))
        ttk.Label(cell, image=win.images[-1]).pack()
        ttk.Label(cell, text=self.t('photo_enhance_before')).pack()
        for n, v in enumerate(variants, 1):
            cell = ttk.Frame(win, padding=6)
            cell.grid(row=n // columns, column=n % columns, sticky='n')
            with Image.open(v['preview']) as strip:           # base, built face, turned, photo
                face = strip.convert('RGB').crop((622, 10, 914, 302)).resize((220, 220), Image.Resampling.LANCZOS)
            win.images.append(ImageTk.PhotoImage(face))
            ttk.Label(cell, image=win.images[-1]).pack()
            text = describe(v) if describe else os.path.basename(v.get('hair', ''))
            if not describe and v.get('likeness') is not None:
                text += '  ·  ' + self.t('variants_likeness').replace('{v}', f"{v['likeness']:.2f}")
            ttk.Label(cell, text=text).pack()
            found = [self.t(k) for k in issues(v.get('measures')) or ['issue_none']]
            total = score(v.get('measures'))
            if total is not None:
                found.insert(0, self.t('qc_score', n=total))
            ttk.Label(cell, text='\n'.join(found), wraplength=220, style='Hint.TLabel').pack()
            if not describe or v['change']:
                ttk.Button(cell, text=self.t('variants_take'),
                           command=lambda chosen=v if describe else v['hair']: (win.destroy(), take(chosen))).pack(pady=(2, 0))
        return win

    # ------------------------------------------------------------ retouch brushes
    def open_retouch(self, r, parent, apply, strokes, values):
        out, pid = r.get('out', self.cfg['out']), r['id']
        if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
            messagebox.showinfo(APP_NAME, self.t('busy'), parent=parent)
            return
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from faceforge.editor import write_json
        try:
            draft = TemporaryDirectory(prefix='faceforge-brush-')
            file = Path(draft.name) / 'draft.json'
            write_json(file, {'values': values, 'strokes': dict(zip(('retouch', 'hair_retouch'), strokes))})
        except (OSError, ValueError) as error:
            self.log(str(error))
            messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=parent)
            return
        npz = os.path.join(out, '_retouch', pid + '.npz')
        wait = tk.Toplevel(parent)
        wait.title(APP_NAME)
        wait.configure(bg=C_BG)
        ttk.Label(wait, text=self.t('rt_wait'), padding=20).pack()
        state = {'closed': False}
        ttk.Button(wait, text=self.t('close_background'),
                   command=lambda: close_wait()).pack(pady=(0, 10))
        self.begin_activity('retouch_map', 'task_retouch_map')
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'retouch.py'),
               '--out', out, '--id', pid, '--map', '--editor', str(file)]
        res = {}

        def close_wait():
            state['closed'] = True
            self.log(self.t('task_started'))
            if wait.winfo_exists():
                wait.destroy()

        def work():
            try:
                p = subprocess.run(cmd, cwd=HERE, capture_output=True, encoding='utf-8', errors='replace',
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                res['ok'] = p.returncode == 0 and os.path.exists(npz)
                res['err'] = (p.stdout or '')[-400:] + (p.stderr or '')[-400:]
            except Exception as e:
                res['ok'], res['err'] = False, str(e)
            self.q.put(('call', done))

        def done():
            draft.cleanup()
            self.end_activity('retouch_map')
            if wait.winfo_exists():
                wait.destroy()
            if not res.get('ok'):
                self.log(res.get('err', ''))
                messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=self.root)
                return
            if state['closed'] or not parent.winfo_exists():
                self.log(self.t('background_done'))
                return
            try:
                self._retouch_window(r, parent, apply, npz, strokes)
            except (OSError, ValueError, KeyError) as error:
                self.log(str(error))
                messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=parent)
        threading.Thread(target=work, daemon=True).start()

    def _retouch_window(self, r, parent, apply, npz, strokes):
        import numpy as np
        from PIL import Image, ImageTk, ImageFilter, ImageDraw
        from faceforge.editor import History

        with np.load(npz) as data:
            base_img = Image.fromarray(data['image'])
            clear_img = Image.fromarray(data['clear_image'])
            uv, albedo = data['uv'], data['albedo']
            hair_uv, hair_id = data['hair_uv'], data['hair_id']
            hair_stems = [str(x) for x in data['hair_stems']]
            hair_tpp = data['hair_tpp']
            tpp = float(data['texels_per_px'])
        history = History((False, ()), limit=32)
        new = []
        state = {'img': base_img.copy(), 'colour': None}
        win = tk.Toplevel(parent)
        win.title(self.t('rt_title', name=r['name'] or r['id']))
        win.configure(bg=C_BG)
        win.transient(parent)
        win.grab_set()
        W, Hh = base_img.size
        side = ttk.Frame(win, padding=8)
        side.pack(side='right', fill='y')
        cv = tk.Canvas(win, width=min(W, max(180, win.winfo_screenwidth() - 380)),
                       height=min(Hh, max(180, win.winfo_screenheight() - 120)),
                       highlightthickness=0, bg=C_PANEL, cursor='circle')
        cv.pack(side='left', fill='both', expand=True, padx=6, pady=6)
        mode = tk.StringVar(value='erase')
        for k, m in (('rt_erase', 'erase'), ('rt_dab', 'dab'), ('rt_hair', 'hair'),
                     ('rt_hair_erase', 'hair_erase'), ('rt_hair_repair', 'hair_repair'), ('rt_pick', 'pick')):
            ttk.Radiobutton(side, text=self.t(k), value=m, variable=mode).pack(anchor='w')
        ttk.Label(side, text=self.t('rt_size')).pack(anchor='w', pady=(8, 0))
        size = tk.DoubleVar(value=8)
        ttk.Scale(side, from_=2, to=40, variable=size, length=200).pack(anchor='w')
        ttk.Label(side, text=self.t('rt_strength')).pack(anchor='w', pady=(6, 0))
        strength = tk.DoubleVar(value=80)
        ttk.Scale(side, from_=10, to=100, variable=strength, length=200).pack(anchor='w')
        swatch = tk.Label(side, text='   ', width=8, bg='#b48c78', relief='flat')
        swatch.pack(anchor='w', pady=(8, 0))
        count = ttk.Label(side, text=self.t('rt_none'))
        count.pack(anchor='w', pady=(8, 0))
        holder = {}

        def redraw(_=None):
            width, height = cv.winfo_width(), cv.winfo_height()
            scale = min(1.0, width / W, height / Hh)
            image_size = max(1, round(W * scale)), max(1, round(Hh * scale))
            x, y = (width - image_size[0]) // 2, (height - image_size[1]) // 2
            image = state['img'] if image_size == (W, Hh) else state['img'].resize(image_size, Image.Resampling.BILINEAR)
            holder.update(tk=ImageTk.PhotoImage(image), transform=(x, y, image_size[0] / W, image_size[1] / Hh))
            cv.delete('img')
            cv.create_image(x, y, image=holder['tk'], anchor='nw', tags='img')
            count.configure(text=self.t('rt_count', n=len(new)) if new else self.t('rt_none'))

        def image_point(event):
            x, y, sx, sy = holder['transform']
            return (event.x - x) / sx, (event.y - y) / sy

        cv.bind('<Configure>', redraw)
        redraw()

        def colour_at(x, y):
            x, y = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, Hh - 1))
            if np.isnan(uv[y, x, 0]):
                return None
            ys, xs = slice(max(0, y - 2), y + 3), slice(max(0, x - 2), x + 3)
            ok = ~np.isnan(uv[ys, xs, 0])
            return [int(c) for c in np.median(albedo[ys, xs][ok], 0)]

        def dab(x, y):
            if not (0 <= x < W and 0 <= y < Hh):
                return
            xi, yi = int(x), int(y)
            m = mode.get()
            is_hair = m in ('hair_erase', 'hair_repair')
            paint_uv = hair_uv if is_hair else uv
            if np.isnan(paint_uv[yi, xi, 0]):
                return
            rad = float(size.get()) / 2
            if m == 'pick':
                c = colour_at(x, y)
                if c:
                    state['colour'] = c
                    swatch.configure(bg='#%02x%02x%02x' % tuple(c))
                    mode.set('dab')
                return
            if m == 'hair' and state.get('hair_colour') is None:
                from tkinter import colorchooser
                picked = colorchooser.askcolor(parent=win, title=self.t('rt_hair_colour'))[0]
                if not picked: return
                state['hair_colour'] = [int(c) for c in picked]
                swatch.configure(bg='#%02x%02x%02x' % tuple(state['hair_colour']))
            if m == 'dab' and state['colour'] is None:
                c = colour_at(x, y)
                state['colour'] = c
                if c:
                    swatch.configure(bg='#%02x%02x%02x' % tuple(c))
            k = float(strength.get()) / 100
            if is_hair:
                tex_index = int(hair_id[yi, xi])
                if tex_index < 0 or tex_index >= len(hair_stems):
                    return
                stem = hair_stems[tex_index]
                scale = float(hair_tpp[tex_index])
            else:
                stem, scale = None, tpp
            st = {'mode': m, 'u': float(paint_uv[yi, xi, 0]), 'v': float(paint_uv[yi, xi, 1]), 'r': rad * scale,
                  'strength': round(k, 2)}
            if is_hair:
                st['texture'] = stem
            if m == 'dab':
                st['colour'] = state['colour']
            elif m == 'hair':
                st['colour'] = state['hair_colour']
            dab_data = (x, y, rad, st)
            new.append(dab_data)
            stamp(*dab_data)

        def stamp(x, y, rad, st):
            # Approximate the brush locally while drawing. Apply renders the texture.
            img = state['img']
            k = st['strength']
            box = (int(x - 2 * rad), int(y - 2 * rad), int(x + 2 * rad) + 1, int(y + 2 * rad) + 1)
            mask = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
            ImageDraw.Draw(mask).ellipse((rad, rad, 3 * rad, 3 * rad), fill=int(255 * k))
            mask = mask.filter(ImageFilter.GaussianBlur(max(1, rad / 2)))
            if st['mode'] in ('erase', 'hair_erase', 'hair_repair'):
                patch = img.crop(box).filter(ImageFilter.GaussianBlur(max(2, rad * 1.2)))
            else:
                lum = img.crop(box).convert('L')
                patch = Image.new('RGB', mask.size, tuple(st.get('colour') or (180, 140, 120)))
                patch = Image.blend(patch, Image.merge('RGB', [lum] * 3), 0.25)
            img.paste(patch, box[:2], mask)

        def press(e):
            point = image_point(e)
            state['last'] = point
            dab(*point)
            redraw()

        def drag(e):
            if mode.get() == 'pick':
                return
            x, y = image_point(e)
            lx, ly = state.get('last', (x, y))
            step = max(1.0, float(size.get()) / 4)
            n = int(max(abs(x - lx), abs(y - ly)) / step)
            for i in range(1, n + 1):
                dab(lx + (x - lx) * i / n, ly + (y - ly) * i / n)
            if n:
                state['last'] = (x, y)
                redraw()
        def update_history_buttons():
            undo_button.state(['!disabled' if history.past else 'disabled'])
            redo_button.state(['!disabled' if history.future else 'disabled'])

        def release(_):
            history.record((history.current[0], tuple(new)))
            update_history_buttons()

        cv.bind('<ButtonPress-1>', press)
        cv.bind('<B1-Motion>', drag)
        cv.bind('<ButtonRelease-1>', release)

        def restore(snapshot):
            cleared, dabs = snapshot
            state['img'] = (clear_img if cleared else base_img).copy()
            new[:] = dabs
            for dab_data in new:
                stamp(*dab_data)
            redraw()
            update_history_buttons()
            return 'break'

        def clear_all():
            history.record((True, ()))
            restore(history.current)

        def save():
            skin, hair = ((), ()) if history.current[0] else strokes
            skin = skin + tuple(st for _, _, _, st in new if not st['mode'].startswith('hair_'))
            hair = hair + tuple(st for _, _, _, st in new if st['mode'].startswith('hair_'))
            win.destroy()
            apply(retouch=(skin, hair))

        bb = ttk.Frame(side)
        bb.pack(anchor='w', pady=(12, 0))
        undo_button = ttk.Button(bb, text=self.t('rt_undo'), command=lambda: restore(history.undo()))
        undo_button.pack(side='left')
        redo_button = ttk.Button(bb, text=self.t('ed_redo'), command=lambda: restore(history.redo()))
        redo_button.pack(side='left', padx=4)
        update_history_buttons()
        ttk.Button(side, text=self.t('rt_clear'), command=clear_all).pack(anchor='w', pady=(4, 0))
        ttk.Button(side, text=self.t('rt_apply'), style='Accent.TButton', command=save).pack(anchor='w', pady=(10, 0))
        ttk.Label(side, text=self.t('rt_hint'), style='Hint.TLabel', wraplength=220,
                  justify='left').pack(anchor='w', pady=(10, 0))
        win.bind('<Control-z>', lambda _: restore(history.undo()))
        win.bind('<Control-y>', lambda _: restore(history.redo()))
        from faceforge.window_memory import remember
        remember(win, 'retouch', size=False)

    def toggle_pause(self):
        running = getattr(self, 'run_started', None) is not None
        if not running and not self.gate.paused.is_set():
            return
        self.pause_button.configure(text=self.t('pa_resume' if self.gate.toggle() else 'pa_pause'))
        if self.gate.paused.is_set():
            self.log(self.t('pa_soon'))

    def stop(self):
        self.stop_flag.set()
        with self.proc_lock:
            running = list(self.procs)
        for proc in running:
            if proc.poll() is None:
                proc.terminate()

    def run_jobs(self, jobs, cfg, done_cb=None):
        """Run the jobs; several faces at the same time when the computer has room for it."""
        from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
        from faceforge import parallel

        # Only the main thread owns displayed state. Queue order keeps completion
        # after all row updates, including subprocess startup and export failures.
        ok = bad = 0
        self.q.put(('job_started',))
        try:
            env = self.task_environment(cfg)
            number = parallel.faces([cmd for _, (cmd, _) in jobs], cfg.get('performance'))
            if any(self.rows.get(item, {}).get('project') for item, _ in jobs):
                number = 1
            lock, ready, shares, finished = threading.Lock(), threading.Event(), {}, []
            run = self.run_clock_for([cmd for _, (cmd, _) in jobs], number)
            self.q.put(('run_clock', run))

            def report(n, kind, a, b, label, cmd):
                if number == 1:
                    if kind == 'start':
                        self.q.put(('build_start', cmd))
                        self.q.put(('step', n, len(jobs), a, b, label))
                    elif kind == 'timed':
                        self.q.put(('build_timed',))
                    else:
                        self.q.put((kind, n, len(jobs), a, b, label))
                    return
                if kind == 'index':                  # only the first face, which runs alone, may have to build it
                    if run:
                        run.spoil(n)
                    if not ready.is_set():
                        self.q.put((kind, n, len(jobs), a, b, label))
                    return
                if kind == 'step' and a >= 3:        # the face folders have been looked through: start the others
                    ready.set()
                with lock:
                    shares[n] = 1 if kind == 'timed' else a / b
                    self.q.put(('step_all', len(finished) + sum(shares.values()), len(jobs),
                                min(shares), a, b, label if n == min(shares) else None))

            waiting = list(enumerate(jobs, 1))
            running = {}
            with ThreadPoolExecutor(max_workers=number) as pool:
                while waiting or running:
                    while waiting and len(running) < (number if ready.is_set() else 1):
                        if self.gate.paused.is_set() and running:
                            break                    # the faces being built are finished first
                        self.gate.wait(self.stop_flag, lambda: self.q.put(('log', self.t('pa_waiting'))))
                        if self.stop_flag.is_set():
                            break
                        n, (item, (cmd, title)) = waiting.pop(0)
                        if run:
                            run.start(n)
                        running[pool.submit(self.run_job, n, item, cmd, title, cfg, env,
                                            partial(report, n))] = n
                    if not running:
                        break
                    done, _ = wait(running, timeout=0.2, return_when=FIRST_COMPLETED)
                    for future in done:
                        n = running.pop(future)
                        result = future.result()
                        if run:
                            run.finish(n, result)
                        if result is None:
                            continue
                        ok, bad = ok + result, bad + (not result)
                        ready.set()
                        with lock:
                            shares.pop(n, None)
                            finished.append(n)
                        self.q.put(('build_progress', len(finished), len(jobs)))
        finally:
            self.q.put(('job_finished', jobs, ok, bad, self.stop_flag.is_set(), cfg, done_cb))

    def run_job(self, n, item, cmd, title, cfg, env, report):
        """Build one face: True = done, False = failed, None = stopped."""
        from pathlib import Path
        from faceforge.job_errors import describe_error
        import traceback
        import uuid

        job_cfg = dict(cfg, out=cmd[cmd.index('--out') + 1]) if '--out' in cmd else cfg
        label = self.rows.get(item, {}).get('name') or self.rows.get(item, {}).get('id', '')
        self.q.put(('job_row', item, 'running', job_cfg['out']))
        self.q.put(('log', title))
        report('start', 0, 8, label, cmd)
        details = []
        proc = None
        logfile = ''
        code = -1
        try:
            project_path = self.rows.get(item, {}).get('project')
            if project_path and any(str(arg).endswith(('photo2face.py', 'touchup.py')) for arg in cmd):
                project = self.projects.active
                if project and str(project.path) == project_path:
                    project.checkpoint('backup', 'before build' if any(
                        str(arg).endswith('photo2face.py') for arg in cmd) else 'before editing')
            folder = Path(job_cfg['out']) / 'logs'
            folder.mkdir(parents=True, exist_ok=True)
            logfile = str(folder / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8] + '.log'))
            with open(logfile, 'w', encoding='utf-8') as diagnostic:
                proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                    cwd=HERE, encoding='utf-8', errors='replace',
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                with self.proc_lock:
                    self.procs.add(proc)
                if self.stop_flag.is_set():
                    proc.terminate()
                for line in proc.stdout:
                    diagnostic.write(line)
                    details.append(line)
                    details = details[-30:]
                    if line.startswith(('@@STEP ', '@@INDEX ')):
                        try:
                            a, b = map(int, line.split()[1].split('/'))
                            if b > 0:
                                report('index' if line.startswith('@@INDEX ') else 'step', a, b, label, cmd)
                        except (ValueError, IndexError):
                            pass
                code = proc.wait()
            if self.stop_flag.is_set():
                self.q.put(('job_row', item, 'stopped', job_cfg['out']))
                return None
            if code != 0:
                raise RuntimeError('Worker exit code ' + str(code))
            report('timed', 8, 8, label, cmd)
            row = dict(self.rows.get(item, {}))
            if row and not any(str(arg).endswith('hair_gallery.py') for arg in cmd):
                with self.proc_lock:                 # one export at a time into the shared folder
                    dst = self.export_face(row, job_cfg)
                if dst:
                    self.q.put(('log', self.t('exported', p=dst)))
                    self.q.put(('project_export', row, dst))
            self.q.put(('job_row', item, 'done', job_cfg['out']))
            return True
        except Exception:
            if code == 0:
                code = 'EXPORT'
            details.append(traceback.format_exc())
            self.q.put(('job_error', item, describe_error(cfg.get('lang', 'en'), ''.join(details),
                                                          code, logfile or job_cfg['out'])))
            if logfile:
                try:
                    with open(logfile, 'a', encoding='utf-8') as diagnostic:
                        diagnostic.write(details[-1])
                except OSError:
                    pass
            self.q.put(('log', describe_error(cfg.get('lang', 'en'), ''.join(details),
                                              code, logfile or job_cfg['out'])))
            self.q.put(('job_row', item, 'failed', job_cfg['out']))
            return False
        finally:
            if proc is not None:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()
                if proc.stdout:
                    proc.stdout.close()
                with self.proc_lock:
                    self.procs.discard(proc)

    def finish_jobs(self, jobs, ok, bad, stopped, cfg, done_cb):
        from faceforge import shutdown_after
        from faceforge.job_errors import _MESSAGES
        self.run_started = None
        self.gate.open()
        self.pause_button.configure(text=self.t('pa_pause'))
        self.clear_eta()
        for item, _ in jobs:
            if item in self.rows and self.rows[item].get('status') in (self.t('waiting'), self.t('running')):
                self.set_row(item, status=self.t('stopped') if stopped else self.t('failed'))
        for bar in self.bars():
            bar.stop()
            bar.configure(mode='determinate', value=0 if stopped else 1000)
        self._progress_spinning = False
        self._refresh_activity_state()
        self.log(self.t('all_done', ok=ok, bad=bad, out=cfg['out']))
        if self.projects.active and any(item == self.projects.item for item, _ in jobs):
            self.projects.mark()
            self.projects.next_save = time.monotonic() + 1
        if done_cb:
            try:
                done_cb()
            except Exception as ex:
                self.log(str(ex))
        plan, self.batch_plan = getattr(self, 'batch_plan', None), None
        if not stopped and self.shutdown_var.get() and any(
                str(arg).endswith('photo2face.py') for _, (cmd, _) in jobs for arg in cmd):
            if plan:
                self.show_batch_report(plan, cfg)  # also saved in the output folder
                self.clean_team_folders(stopped, cfg)
            shutdown_after.Countdown(self)  # no 'finished' box: nobody may be there to close it
            return
        if plan:
            if ok and not stopped:
                self.play_jingle()
            self.show_batch_report(plan, cfg)
            self.clean_team_folders(stopped, cfg)
            return
        messages = _MESSAGES.get(self.cfg['lang'], _MESSAGES['en'])
        if done_cb and len(jobs) == 1 and not any(str(arg).endswith('photo2face.py') for arg in jobs[0][1][0]):
            return
        if ok and not stopped:
            self.play_jingle()
        single = (len(jobs) == 1 and ok == 1 and bad == 0 and not stopped
                  and any(str(arg).endswith('photo2face.py') for arg in jobs[0][1][0]))
        text = self.t('all_done', ok=ok, bad=bad, out=cfg['out'])
        if not stopped:
            text += self.hint_summary(jobs)
        if single and not done_cb:
            if messagebox.askyesno(messages['finished'], text + '\n\n' + messages['edit'], parent=self.root):
                item = jobs[0][0]
                if item in self.rows:
                    self.tree.selection_set(item)
                    self.touch_up()
        elif not (single and done_cb):
            messagebox.showinfo(messages['finished'], self.t('stopped_log') if stopped else text, parent=self.root)

    def clean_team_folders(self, stopped, cfg):
        """After a team run: remove what the user did not want to keep, team by team, only without failures."""
        from faceforge import team_keep
        teams, self.team_cleanup = getattr(self, 'team_cleanup', None), None
        remove = self.cfg.get('team_remove')
        if stopped or not remove or not teams:
            return
        removed = 0
        for folder, ids, items in teams:
            if any(self.rows.get(i, {}).get('status_key') == 'failed' for i in items):
                continue
            removed += team_keep.clean(folder, ids, remove, cfg['out'], screenshots=bool(cfg.get('render_result')))
        if removed:
            self.log(self.t('tk_done', n=removed))

    def show_batch_report(self, plan, cfg):
        from faceforge import batch_report
        found = batch_report.entries(plan, self.rows, self.t, self.cfg['lang'])
        batch_report.BatchReport(self, found, batch_report.save(cfg['out'], found), C_BG,
                                 retry=lambda items: self.retry_batch(plan, items))

    def retry_batch(self, plan, items):
        """Build the failed faces of a batch again; the built ones stay part of the team overviews."""
        from faceforge import team_batch
        again = []
        for item, row, state, build, folder in plan:
            if build and item not in items:
                state, build = team_batch.BUILT, False
            again.append((item, row, state, build, folder))
        self.start_team_batch(again)

    def hint_summary(self, jobs):
        """List of what does not match the photo yet, from the check of every face just built."""
        lines = []
        for item, _ in jobs:
            row = self.rows.get(item)
            if not row:
                continue
            try:
                with open(os.path.join(row.get('out', self.cfg['out']), f"{row['id']}_info.json"), encoding='utf-8') as stream:
                    codes = (json.load(stream).get('check') or {}).get('hints') or []
            except (OSError, ValueError):
                continue
            if codes:
                lines.append(f"• {row.get('name') or row['id']} ({row['id']}): "
                             + '; '.join(self.t('hint_' + code) for code in codes))
        if not lines:
            return ''
        more = len(lines) - 25
        return '\n\n' + self.t('hint_title') + ':\n' + '\n'.join(lines[:25]) + (f'\n… +{more}' if more > 0 else '')

    def track_eta(self, key, done, total):
        """Feed progress of one phase ('build', 'index', 'audit') to its estimate."""
        from faceforge.eta import Eta
        eta = self._etas.get(key)
        if eta is None:
            eta = self._etas[key] = Eta()
        eta.update(done, total)
        self._eta_key = key

    def build_times(self):
        if getattr(self, '_build_times', None) is None:
            from faceforge.build_clock import BuildClock
            self._build_times = BuildClock(os.path.join(HERE, 'Data', 'build_times.json'))
        return self._build_times

    def run_clock_for(self, commands, workers):
        """The estimate for a run of face builds; None for other jobs."""
        from faceforge.build_clock import RunClock, kind
        kinds = [kind(cmd) for cmd in commands]
        if not kinds or None in kinds:
            return None
        return RunClock(kinds[0], len(kinds), workers, self.build_times().face(kinds[0], workers))

    def build_progress(self, n, total, k, K):
        """The bar value (0..1000) at step k of face n; the remaining time comes from the learned step times."""
        known = self.build_times().step(k)
        if known is None:                        # another kind of job: count the steps
            self.track_eta('build', (n - 1) + k / K, total)
            return 1000 * ((n - 1) + k / K) / total
        from faceforge.eta import Eta
        share, left = known
        eta = self._etas.setdefault('build', Eta())
        eta.smoothed, eta.stamp = left + (total - n) * self.build_times().total(), eta.clock()
        self._eta_key = 'build'
        return 1000 * (n - 1 + share) / total

    def clear_eta(self, *keys):
        for key in keys or list(self._etas):
            self._etas.pop(key, None)
        if self._eta_key not in self._etas:
            self._eta_key = None

    def update_elapsed(self):
        self._elapsed_after = None
        if not hasattr(self, 'elapsed_lbl') or not self.elapsed_lbl.winfo_exists():
            return
        started = getattr(self, 'run_started', None)
        if started is None and self.timed_tasks:
            _, started = min(self.timed_tasks.values(), key=lambda x: x[1])
        dlg_eta = getattr(self, 'dlg_eta', None)         # touch-up window shows the remaining time too
        task_list.refresh(self)
        if started is None:
            self.clear_eta()
            self.elapsed_lbl.configure(text='')
            if dlg_eta is not None and dlg_eta.winfo_exists():
                dlg_eta.configure(text='')
            return
        seconds = int(time.monotonic() - started)
        hours, rem = divmod(seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        elapsed = f'{hours:02d}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:02d}:{seconds:02d}'
        text = self.t('elapsed', time=elapsed)
        eta = self._etas.get(self._eta_key)
        run = getattr(self, 'run_clock', None)
        if run is not None and self._eta_key != 'index':        # whole faces tell more than their steps
            from faceforge.eta import format_duration
            left = run.remaining()
            remaining = '' if left is None else self.t('remaining', time=format_duration(left))
        else:
            remaining = eta.text(self.t('remaining')) if eta else ''
        self.elapsed_lbl.configure(text=f'{text}   ·   {remaining}' if remaining else text)
        if dlg_eta is not None and dlg_eta.winfo_exists():
            dlg_eta.configure(text=f'{text}   ·   {remaining}' if remaining else text)
        self._elapsed_after = self.root.after(1000, self.update_elapsed)

    def bars(self):
        out = [self.progress]
        b = getattr(self, 'dlg_bar', None)
        if b is not None and b.winfo_exists():
            out.append(b)
        return out

    def poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == 'update_done':
                    self.finish_update_check(*m[1:])
                elif m[0] == 'job_started':
                    self.run_started = time.monotonic()
                    self.update_elapsed()
                    self.progress.configure(mode='indeterminate')
                    self.progress.start(12)
                    self._progress_spinning = True
                    self.status_lbl.configure(text=self.t('running'))
                elif m[0] == 'job_row':
                    if m[1] in self.rows:
                        self.rows[m[1]].update(out=m[3], status_key=m[2])
                        self.set_row(m[1], status=self.t(m[2]))
                        if m[2] == 'done' and m[1] in self.tree.selection():
                            self.show_preview()
                elif m[0] == 'job_error':
                    if m[1] in self.rows:
                        self.rows[m[1]]['error'] = m[2]
                elif m[0] == 'run_clock':
                    self.run_clock = m[1]
                elif m[0] == 'job_finished':
                    run, self.run_clock = getattr(self, 'run_clock', None), None
                    if run is not None and run.mean():
                        self.build_times().learn(run.name, run.workers, run.mean())
                    self.finish_jobs(*m[1:])
                elif m[0] == 'project_export':
                    self.projects.record_export(m[1], m[2], 'pes')
                elif m[0] == 'build_progress':
                    self.progress.configure(value=1000 * m[1] / max(1, m[2]))
                elif m[0] == 'log':
                    self.log(m[1])
                elif m[0] == 'row' and m[1] in self.rows:
                    self.set_row(m[1], status=m[2])
                    if m[2] == self.t('done') and m[1] in self.tree.selection():
                        self.show_preview()
                elif m[0] == 'call':
                    m[1]()
                elif m[0] == 'step':
                    _, n, total, k, K, name = m
                    self.clear_eta('index')            # the one-off index build is over
                    v = self.build_progress(n, total, k, K)
                    for bar in self.bars():
                        bar.configure(mode='determinate', value=v)
                    self.status_lbl.configure(text=self.t('prog', n=n, total=total, name=name, k=max(k, 1), K=K,
                                                          step=self.t('step%d' % min(8, max(k, 1)))))
                elif m[0] == 'step_all':             # several faces at the same time
                    _, done, total, n, k, K, name = m
                    self.clear_eta('index')
                    self.build_times().spoil()       # times of faces built side by side are not learned
                    self.track_eta('build', done, total)
                    for bar in self.bars():
                        bar.configure(mode='determinate', value=1000 * done / total)
                    if name is not None:
                        self.status_lbl.configure(text=self.t('prog', n=n, total=total, name=name, k=max(k, 1), K=K,
                                                              step=self.t('step%d' % min(8, max(k, 1)))))
                elif m[0] == 'build_start':
                    self.build_times().start(m[1])
                elif m[0] == 'build_timed':
                    self.build_times().finish()
                elif m[0] == 'index':
                    _, n, total, i, k, name = m
                    self.build_times().spoil()
                    self.clear_eta('build')            # build time restarts after the index
                    self.track_eta('index', i, k)
                    for bar in self.bars():
                        bar.configure(mode='determinate', value=1000 * i / max(k, 1))
                    self.status_lbl.configure(text=self.t('indexing', n=n, total=total, name=name,
                                                          i=f'{i:,}'.replace(',', '.'), k=f'{k:,}'.replace(',', '.')))
                elif m[0] == 'progress':
                    # A photo-check can finish while a face build is still
                    # running. Do not let its progress event reset the build
                    # bar or replace the active build status with “Ready”.
                    if getattr(self, 'run_started', None) is None and not self.timed_tasks:
                        for bar in self.bars():
                            bar.configure(value=1000 * m[1] / m[2])
                        if m[1] == m[2]:
                            self.status_lbl.configure(text=self.t('idle'))
                elif m[0] == 'enhanced_photo':
                    if m[1] in self.rows:
                        self.rows[m[1]]['photo'] = m[2]
                        if m[1] in self.tree.selection():
                            self.show_preview()
                elif m[0] == 'check':
                    self.end_activity('photo_check:' + m[1])
                    if m[1] in self.rows:
                        self.rows[m[1]]['check'] = m[2]
                        self.set_row(m[1])
                        if m[1] in self.tree.selection():
                            self.show_check(m[1])
                elif m[0] == 'audit_progress':
                    _, i, total = m
                    self.activity_progress('face_audit', i, total)
                    self.status_lbl.configure(text=self.t('audit_progress', i=i, total=total))
                elif m[0] == 'face_audit_done':
                    self.end_activity('face_audit')
                    self.show_face_audit(m[1])
                elif m[0] == 'face_audit_error':
                    self.end_activity('face_audit', False)
                    messagebox.showerror(APP_NAME, m[1], parent=self.root)
                elif m[0] == 'face_audit_moved':
                    _, moved, errors, backups = m
                    self.end_activity('face_audit_move')
                    backup_paths = ', '.join(backups) or self.t('help_close')
                    self.log(self.t('audit_done', n=len(moved), p=backup_paths))
                    for error in errors:
                        self.log(error)
                    messagebox.showinfo(APP_NAME, self.t('audit_done', n=len(moved), p=backup_paths),
                                        parent=self.root)
                elif m[0] == 'jingle':
                    self.play_jingle()
        except queue.Empty:
            pass
        except Exception as ex:
            # Keep draining future completion events even if a preview callback fails.
            self.log(str(ex))
        self._watch_page_size()
        self.root.after(150, self.poll)


def sharp_display(cfg):
    """Optional and off by default: tell Windows that the program scales itself, so text stays sharp at 125/150 %.
    It has to happen before the first window exists."""
    if cfg.get('sharp_display'):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:                  # noqa: BLE001 - older Windows: stays as before
            pass


def main():
    try:                                   # own taskbar entry with our icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Rappelz96.FaceandMoreCreationTool')
    except Exception:                      # noqa: BLE001
        pass
    sharp_display(load_settings())
    root = tk.Tk()
    ico = os.path.join(HERE, 'assets', 'icon.ico')
    if os.path.exists(ico):
        try:
            root.iconbitmap(default=ico)
        except tk.TclError:
            pass
    try:
        root.tk.call('tk', 'scaling', root.winfo_fpixels('1i') / 72.0)
    except tk.TclError:
        pass
    App(root)
    root.mainloop()


if __name__ == '__main__':
    pending_update = os.path.join(HERE, '.faceforge-update', 'pending.json')
    if os.path.isfile(pending_update):
        subprocess.Popen([sys.executable, '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'install_update.py'),
                          '--recover', '--gui', '--restart', '--wait-pid', str(os.getpid())], cwd=HERE,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    else:
        main()


