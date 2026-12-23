"""Small additions to the camera tab and the photo in the 3D view (0.87.1).

They live here and not in camera_panel.py / viewport_photo.py on purpose: the updater of a freshly installed
0.87.0 does not know those two files and refuses a package that changes them.  Keep both as released."""
import os
from tkinter import filedialog

from . import camera_panel, viewport_photo

# the two arrow rows of the key list say what they turn
camera_panel.KEYS = tuple((label, {'← →': 'cam_yaw', '↑ ↓': 'cam_pitch'}.get(label, key), symbols, action)
                          for label, key, symbols, action in camera_panel.KEYS)


class Photo(viewport_photo.ViewportPhoto):
    """Also remembers the photo picked with "Other photo" next to the face (<id>_view.json)."""

    def chosen_photo(self, folder):
        key = str(folder)
        if key not in self.chosen:
            self.chosen[key] = str(read_view(folder).get('photo') or '')
        path = self.chosen[key]
        if path and not os.path.isfile(path):
            self.chosen[key] = path = ''          # moved or deleted: back to the photo of the build
        return path or None

    def load(self, folder):
        self.chosen_photo(folder)
        return super().load(folder)

    def set_photo(self, folder, path):
        self.chosen[str(folder)] = str(path)
        return write_view(folder, {**read_view(folder), 'photo': str(path)})

    def set_side(self, folder, entry):
        self.sides[str(folder)] = entry
        kept = {key: value for key, value in read_view(folder).items() if key == 'photo'}
        return write_view(folder, {**kept, **(entry or {})})


def read_view(folder):
    import json
    try:
        data = json.loads(viewport_photo.side_file(folder).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_view(folder, data):
    """False when it could not be written; an empty record removes the file."""
    import json
    path = viewport_photo.side_file(folder)
    try:
        if data:
            path.write_text(json.dumps(data), encoding='utf-8')
        elif path.exists():
            path.unlink()
    except OSError:
        return False
    return True


class Panel(camera_panel.CameraPanel):
    def meaning(self, key):
        return super().meaning(key).split(' (')[0]          # "Rotation (°)" without the unit

    def pick_photo(self):
        path = filedialog.askopenfilename(parent=self.ws.win, filetypes=[
            ('Fotos / photos', '*.jpg *.jpeg *.png *.webp *.bmp'), ('*', '*')])
        if path:
            self.ws.photo.set_photo(self.ws.folder, path)
            if not self.ws.photo.active:
                self.corner.set(True)
                self.ws.photo.corner = True
            self.ws.present()
