"""Dialogs and tool windows come back where, and as large as, the user left them.

The place is kept in the cache folder (safe to delete). A stored place never hides anything: a window is at least as
large as its content needs, at most as large as the screen, and always inside the desktop."""
import os
import re

from . import local_cache

GEOMETRY = re.compile(r'(\d+)x(\d+)\+(-?\d+)\+(-?\d+)')


def desktop(window):
    """Left, top, width and height of all monitors together."""
    if os.name == 'nt':
        import ctypes
        metric = ctypes.windll.user32.GetSystemMetrics
        width, height = metric(78), metric(79)
        if width and height:
            return metric(76), metric(77), width, height
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight()


def restored(saved, needed, screen, box, size=True):
    """The geometry string for a stored one, or None when it cannot be used.
    needed: size the content asks for; screen: size of the main screen; box: see desktop()."""
    match = GEOMETRY.fullmatch(str(saved or ''))
    if not match:
        return None
    width, height, x, y = map(int, match.groups())
    width = min(max(width, needed[0]), screen[0] - 40) if size else needed[0]
    height = min(max(height, needed[1]), screen[1] - 90) if size else needed[1]
    left, top, total_width, total_height = box
    x = max(left, min(x, left + total_width - width))
    y = max(top, min(y, top + total_height - height - 40))
    return f'{width}x{height}+{x}+{y}' if size else f'+{x}+{y}'


def remember(window, key, size=True):
    """Call once the window is built. size=False keeps only the position (windows that size themselves)."""
    state = {'place': None, 'ready': False}

    def restore():
        if not window.winfo_exists():
            return
        window.update_idletasks()
        geometry = restored(local_cache.load('windows').get(key),
                            (window.winfo_reqwidth(), window.winfo_reqheight()),
                            (window.winfo_screenwidth(), window.winfo_screenheight()), desktop(window), size)
        if geometry:
            window.geometry(geometry)
        state['ready'] = True

    def note(event):
        if state['ready'] and str(event.widget) == str(window) and window.state() == 'normal':
            state['place'] = window.geometry()

    def keep(event):
        if str(event.widget) == str(window) and state['place'] and not getattr(window, 'keep_memory', False):
            local_cache.store('windows', key, state['place'])

    window.bind('<Configure>', note, add='+')
    window.bind('<Destroy>', keep, add='+')
    window.after(1, restore)
