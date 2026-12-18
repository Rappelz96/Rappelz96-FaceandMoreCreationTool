"""FaceForge command-line packager and detached updater for the Windows desktop."""
import argparse
import ctypes
import os
from pathlib import Path
import queue
import re
import shutil
import tempfile
from types import SimpleNamespace
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from faceforge.update_installer import (InstallerError, STATE, SUPPORTED_FROM, app_version, apply, build_package,
                                        json_data, recover_interrupted, restore, safe_log, verify_application)
from faceforge.updates import update_text


def wait_for_parent(pid):
    if not pid:
        return
    if os.name == 'nt':
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x00100000, False, pid)
        if not handle:
            if ctypes.get_last_error() == 87:
                return
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if kernel.WaitForSingleObject(handle, 45000) != 0:
                raise InstallerError('pause')
        finally:
            kernel.CloseHandle(handle)
    else:
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(.15)
        raise InstallerError('pause')


def restart(root):
    launched = subprocess.Popen([sys.executable, '-I', '-X', 'utf8', str(root / 'FaceForge.pyw')], cwd=root,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return launched


def run_update(args, progress, cancelled):
    root = args.root
    wait_for_parent(args.wait_pid)
    if args.recover:
        progress('install')
        recover_interrupted(root)
        progress('verify')
        verify_application(root)
        progress('complete')
        return
    if args.restore:
        return restore(root, args.restore, progress, verify_runtime=verify_application)
    archive = args.archive
    if archive is None:
        candidates = sorted((root / 'Downloads').glob('*-Update.zip'))
        if len(candidates) != 1:
            raise InstallerError('invalid', 'Downloads')
        archive = candidates[0]
    return apply(root, archive, progress, args.expected, verify_application, cancelled)


def style_helper(root, theme):
    palette = {'original': ('#1e1e1e', '#f0f0f0', '#1683d8'),
               'dark': ('#101319', '#e9e9f2', '#7957d5'),
               'light': ('#edf1f7', '#1d2939', '#1769aa')}
    background, foreground, accent = palette.get(theme, palette['original'])
    root.configure(background=background)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', background=background, foreground=foreground)
    style.configure('Horizontal.TProgressbar', background=accent)


def dialog(args):
    def tr(key):
        return update_text(args.lang, key)

    root = tk.Tk()
    root.title(tr('updates'))
    root.resizable(False, False)
    style_helper(root, args.theme)
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)
    label = ttk.Label(frame, width=48)
    label.pack(fill='x', pady=(0, 7))
    bar = ttk.Progressbar(frame, maximum=7, length=340)
    bar.pack(fill='x')
    cancelled = threading.Event()
    updates = queue.Queue()
    button = ttk.Button(frame, text=tr('cancel'), command=cancelled.set)
    button.pack(anchor='e', pady=(8, 0))
    root.protocol('WM_DELETE_WINDOW', cancelled.set)
    keys = ('checking', 'prepare', 'backup', 'install', 'migrate', 'verify', 'complete')
    label.configure(text=tr('checking_zip'))

    def worker():
        try:
            run_update(args, lambda key: updates.put(('phase', key)), cancelled.is_set)
        except Exception as error:
            safe_log(args.root, 'helper_failed', error=str(error))
            updates.put(('done', error))
        else:
            updates.put(('done', None))

    def refresh():
        try:
            while True:
                event, value = updates.get_nowait()
                if event == 'phase':
                    label.configure(text=tr('checking_zip' if value == 'checking' else value))
                    bar.configure(value=keys.index(value) + 1)
                    if value == 'install':
                        button.state(['disabled'])
                else:
                    if value:
                        code = value.code if isinstance(value, InstallerError) else 'failed'
                        if code != 'cancelled':
                            messagebox.showerror(tr('updates'), tr(code) + '\n\n' + str(value), parent=root)
                    incomplete = (args.root / STATE / 'pending.json').exists()
                    if args.restart and not incomplete and not (value and args.recover) and not (
                            isinstance(value, InstallerError) and value.code == 'pause'):
                        try:
                            restart(args.root)
                        except OSError as error:
                            safe_log(args.root, 'restart_failed', error=str(error))
                            messagebox.showerror(tr('updates'), tr('failed') + '\n\n' + str(error), parent=root)
                    root.destroy()
                    return
        except queue.Empty:
            root.after(100, refresh)

    threading.Thread(target=worker, daemon=True).start()
    root.after(100, refresh)
    root.mainloop()


def bootstrap(args):
    """Offer the same ZIP selection and confirmation when upgrading an older app."""
    from faceforge.update_ui import UpdateUI

    settings = args.root / 'settings.json'
    if settings.is_file():
        cfg = json_data(settings)
        args.lang = cfg.get('lang', args.lang)
        args.theme = cfg.get('theme', args.theme)
    root = tk.Tk()
    root.title(update_text(args.lang, 'updates'))
    style_helper(root, args.theme)
    events = queue.Queue()
    requested = []
    app = SimpleNamespace(root=root, cfg={}, worker=None, timed_tasks={}, q=events,
                          ut=lambda key, **values: update_text(args.lang, key).format(**values),
                          log=lambda text: safe_log(args.root, 'rejected', error=text))
    updater = UpdateUI(app, args.root, str(app_version(args.root / 'FaceForge.pyw')))
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)
    ttk.Button(frame, text=app.ut('install_zip'), command=updater.choose).pack(side='left', padx=4)
    ttk.Button(frame, text=app.ut('cancel'), command=root.destroy).pack(side='left', padx=4)

    def launch(options):
        requested.append(Path(options[0]))
        root.destroy()

    def poll():
        try:
            while True:
                events.get_nowait()[1]()
        except queue.Empty:
            if not requested:
                root.after(100, poll)

    updater.handoff = launch
    if args.archive:
        root.after(50, lambda: updater.validate(args.archive))
    else:
        root.after(50, updater.choose)
    root.after(100, poll)
    root.mainloop()
    if requested:
        args.archive = requested[0]
        dialog(args)


def cleanup_bootstrap():
    temp = Path(tempfile.gettempdir()).resolve()
    if ROOT.parent == temp and re.fullmatch(r'FaceForge-Update-[0-9a-f]{32}', ROOT.name):
        shutil.rmtree(ROOT, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', nargs='?', type=Path)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--bootstrap', action='store_true')
    parser.add_argument('--build', type=Path)
    parser.add_argument('--minimum', default=SUPPORTED_FROM)
    parser.add_argument('--notes', type=Path)
    parser.add_argument('--migrations', type=Path, help='JSON array of additional settings migrations')
    parser.add_argument('--restore')
    parser.add_argument('--recover', action='store_true')
    parser.add_argument('--wait-pid', type=int)
    parser.add_argument('--expected')
    parser.add_argument('--gui', action='store_true')
    parser.add_argument('--restart', action='store_true')
    parser.add_argument('--lang', default='en')
    parser.add_argument('--theme', default='original')
    args = parser.parse_args()
    args.root = args.root.resolve()
    if args.bootstrap:
        try:
            bootstrap(args)
        except Exception as error:
            safe_log(args.root, 'helper_failed', error=str(error))
            messagebox.showerror('FaceForge Update', str(error))
        finally:
            cleanup_bootstrap()
    elif args.build:
        notes = args.notes.read_text(encoding='utf-8-sig') if args.notes else ''
        extra = json_data(args.migrations) if args.migrations else []
        if not isinstance(extra, list):
            parser.error('--migrations must contain a JSON array')
        build_package(ROOT, args.build, args.minimum, notes, extra)
    elif args.gui:
        dialog(args)
    else:
        run_update(args, print, lambda: False)
        if args.restart:
            restart(args.root)


if __name__ == '__main__':
    main()
