"""Find and start Blender (for the PES Face/Hair Modifier workflow).

Only starts the program the user chose or that sits in a standard install folder; it never installs anything,
never passes a script, and never touches a face."""
import glob
import os
import subprocess

STANDARD = (
    os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'Blender Foundation', 'Blender *', 'blender.exe'),
    os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'Blender Foundation', 'Blender *', 'blender.exe'),
    os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'Blender Foundation', 'Blender', 'blender.exe'),
    os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'Steam', 'steamapps', 'common', 'Blender',
                 'blender.exe'),
)


def _version_key(path):
    folder = os.path.basename(os.path.dirname(path))
    digits = ''.join(c if c.isdigit() or c == '.' else ' ' for c in folder).split()
    try:
        return tuple(int(x) for x in (digits[0].split('.') if digits else ()))
    except ValueError:
        return ()


def find_blender(saved='', patterns=STANDARD):
    """The saved path if it still exists, else the newest standard install; '' when none is found."""
    if saved and os.path.isfile(saved):
        return saved
    found = [p for pattern in patterns for p in glob.glob(pattern) if os.path.isfile(p)]
    return max(found, key=_version_key) if found else ''


def launch(exe, popen=subprocess.Popen):
    """Start Blender detached; returns the process.  Raises FileNotFoundError when exe is missing."""
    if not exe or not os.path.isfile(exe):
        raise FileNotFoundError(exe)
    return popen([exe], cwd=os.path.dirname(exe), close_fds=True)
