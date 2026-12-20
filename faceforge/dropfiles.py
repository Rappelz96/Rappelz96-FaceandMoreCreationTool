"""Accept files dragged from Windows Explorer onto a Tk window (no extra package needed)."""
import ctypes
import os
import sys
from ctypes import wintypes

WM_DROPFILES = 0x0233
GWLP_WNDPROC = -4
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


def paths_from_drop(handle):
    """File and folder paths inside an HDROP handle."""
    shell = ctypes.windll.shell32
    shell.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
    shell.DragQueryFileW.restype = wintypes.UINT
    count = shell.DragQueryFileW(handle, 0xFFFFFFFF, None, 0)
    found = []
    for index in range(count):
        size = shell.DragQueryFileW(handle, index, None, 0) + 1
        buffer = ctypes.create_unicode_buffer(size)
        shell.DragQueryFileW(handle, index, buffer, size)
        found.append(os.path.normpath(buffer.value))
    return found


def enable(window, callback):
    """Call callback(list of paths) when files are dropped on the toplevel window. Returns True if active."""
    if sys.platform != 'win32':
        return False
    try:
        user32, shell = ctypes.windll.user32, ctypes.windll.shell32
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.CallWindowProcW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        user32.SetWindowLongPtrW.restype = ctypes.c_void_p
        shell.DragFinish.argtypes = [wintypes.HANDLE]
        window.update_idletasks()
        hwnd = user32.GetParent(window.winfo_id()) or window.winfo_id()
        previous = None

        def procedure(handle, message, wparam, lparam):
            if message == WM_DROPFILES:
                try:
                    paths = paths_from_drop(wparam)
                finally:
                    shell.DragFinish(wparam)
                window.after(0, lambda: callback(paths))
                return 0
            return user32.CallWindowProcW(previous, handle, message, wparam, lparam)

        window._drop_procedure = WNDPROC(procedure)      # must stay referenced
        previous = user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, ctypes.cast(window._drop_procedure, ctypes.c_void_p))
        shell.DragAcceptFiles(hwnd, True)
        window._drop_hwnd = hwnd
        return bool(previous)
    except (OSError, AttributeError):
        return False
