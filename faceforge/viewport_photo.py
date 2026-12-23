"""The face's photo inside the 3D view: small in the corner, or laid half-transparent over the head (front view).

The overlay is aligned once per face and photo on the eyes and the chin; after that it follows zoom and shift
and stays put while the head is reshaped.  A side photo is aligned by hand (size, shift, tilt) for one view and
remembered next to the face (<id>_view.json).  Switched off (the default) nothing is loaded or computed."""
import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, ImageTk

from . import landmarks
from .photo_compare import load_photo, photo_of
from .photo_overlay import iris_centres

CHIN = 152


def cutout(path, size):
    """The transparency of a cut-out photo at `size`, or None for a solid picture."""
    with Image.open(path) as source:
        source = ImageOps.exif_transpose(source)
        if 'A' not in source.mode and 'transparency' not in source.info:
            return None
        return source.convert('RGBA').getchannel('A').resize(size, Image.Resampling.BILINEAR)


def anchors(rgb):
    """Both irises and the chin as complex x + iy, or None without a face."""
    L = landmarks.detect(rgb)
    eyes = None if L is None else iris_centres(L)
    if eyes is None:
        return None
    return np.array([complex(*eyes[0]), complex(*eyes[1]), complex(*L[CHIN, :2])])


def similarity(source, target):
    """(a, b) of target ~ a * source + b: scale, rotation and shift that fit best."""
    s, t = source - source.mean(), target - target.mean()
    a = np.vdot(s, t) / np.vdot(s, s)
    return a, target.mean() - a * source.mean()


def to_head(points, size, camera):
    """Screen points of a front view as positions on the head, independent of zoom and shift."""
    return (points / size - (0.5 + 0.5j)) / camera.zoom - complex(camera.pan_x, camera.pan_y)


def to_screen(head, size, camera):
    return ((head + complex(camera.pan_x, camera.pan_y)) * camera.zoom + (0.5 + 0.5j)) * size


def front(camera):
    return min(camera.yaw % 360, -camera.yaw % 360) < 0.5 and abs(camera.pitch) < 0.5


SIDE_LIMITS = dict(size=(20, 300), x=(-100, 100), y=(-100, 100), tilt=(-45, 45))


def side_file(folder):
    folder = Path(folder)
    return folder.parent / (folder.name + '_view.json')


def read_view(folder):
    """What is remembered about the 3D view of a face (side photo, chosen photo)."""
    try:
        data = json.loads(side_file(folder).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_view(folder, data):
    """False when it could not be written; an empty record removes the file."""
    try:
        if data:
            side_file(folder).write_text(json.dumps(data), encoding='utf-8')
        elif side_file(folder).exists():
            side_file(folder).unlink()
    except OSError:
        return False
    return True


def read_side(folder):
    """The stored side photo of a face: path, yaw, pitch, size, x, y, tilt; None without one."""
    data = read_view(folder)
    try:
        entry = {key: float(data[key]) for key in ('yaw', 'pitch', *SIDE_LIMITS)}
        entry['path'] = str(data['path'])
    except (ValueError, KeyError, TypeError):
        return None
    return entry


def same_view(entry, camera):
    return (abs((camera.yaw - entry['yaw'] + 180) % 360 - 180) < 0.5 and abs(camera.pitch - entry['pitch']) < 0.5)


def side_transform(entry, photo_size, size, camera):
    """(a, b) of screen ~ a * photo pixel + b; position and size are stored relative to the head."""
    a = entry['size'] / 100 * size * camera.zoom / max(photo_size) * np.exp(1j * math.radians(entry['tilt']))
    centre = to_screen(complex(entry['x'], entry['y']) / 100, size, camera)
    return a, centre - a * complex(*photo_size) / 2


def overlay(image, photo, photo_points, head_points, camera, opacity, alpha=None):
    """The picture with the front photo blended over it; `opacity` 0..1."""
    a, b = similarity(photo_points, to_screen(head_points, image.size[0], camera))
    return place(image, photo, a, b, opacity, alpha)


def place(image, photo, a, b, opacity, alpha=None):
    c, d = 1 / a, -b / a                          # PIL wants the way from the picture back to the photo
    data = (c.real, -c.imag, d.real, c.imag, c.real, d.imag)
    moved = photo.transform(image.size, Image.Transform.AFFINE, data, Image.Resampling.BILINEAR)
    mask = Image.new('L', photo.size, 255) if alpha is None else alpha
    mask = mask.point(lambda v: int(v * opacity)).transform(image.size, Image.Transform.AFFINE, data)
    return Image.composite(moved, image.convert('RGB'), mask)


class ViewportPhoto:
    def __init__(self):
        self.corner = False
        self.opacity = 0                          # per cent
        self.chosen = {}                          # face folder -> photo picked by the user
        self.sides = {}                           # face folder -> side photo entry or None
        self.side_key = self.side_image = self.side_alpha = None
        self.key = None                           # (folder, photo path) of the cache below
        self.image = self.alpha = self.points = self.head = None
        self.thumbnail = None
        self.problem = ''                         # text key of why nothing is shown

    @property
    def active(self):
        return self.corner or self.opacity > 0

    def side(self, folder):
        key = str(folder)
        if key not in self.sides:
            self.sides[key] = read_side(folder)
        return self.sides[key]

    def set_side(self, folder, entry):
        """Store (or with None remove) the side photo of a face; False when it could not be written."""
        self.sides[str(folder)] = entry
        data = {k: v for k, v in read_view(folder).items() if k == 'photo'}
        return write_view(folder, {**data, **(entry or {})})

    def set_photo(self, folder, path):
        """Remember the photo picked for this face."""
        self.chosen[str(folder)] = str(path)
        return write_view(folder, {**read_view(folder), 'photo': str(path)})

    def chosen_photo(self, folder):
        key = str(folder)
        if key not in self.chosen:
            self.chosen[key] = str(read_view(folder).get('photo') or '')
        path = self.chosen[key]
        return path if path and os.path.isfile(path) else None

    def side_matches(self, folder, camera):
        entry = self.side(folder) if folder else None
        return bool(entry) and same_view(entry, camera)

    def load_side(self, path):
        if path != self.side_key:
            self.side_key, self.side_image, self.side_alpha = path, None, None
            try:
                self.side_image = load_photo(path)
                self.side_alpha = cutout(path, self.side_image.size)
            except (OSError, ValueError, RuntimeError):
                pass
        return self.side_image

    def load(self, folder):
        """The photo of the face in `folder`, or None."""
        path = self.chosen_photo(folder) or photo_of(folder)
        key = (str(folder), str(path))
        if key != self.key:
            self.key, self.image, self.points, self.head, self.thumbnail = key, None, None, None, None
            self.alpha = None
            if path:
                try:
                    self.image = load_photo(path)
                    self.alpha = cutout(path, self.image.size)
                except (OSError, ValueError, RuntimeError):
                    pass
        return self.image

    def compose(self, image, folder, camera, settled=True):
        """`image` (the finished square picture) with the overlay, when it is wanted and possible."""
        self.problem = ''
        if not self.active:
            return image
        if self.opacity > 0 and self.side_matches(folder, camera):
            entry = self.side(folder)
            side = self.load_side(entry['path'])
            if side is None:
                self.problem = 'cam_nophoto'
                return image
            a, b = side_transform(entry, side.size, image.size[0], camera)
            return place(image, side, a, b, self.opacity / 100, self.side_alpha)
        photo = self.load(folder)
        if photo is None:
            self.problem = 'cam_nophoto'
            return image
        if self.opacity <= 0:
            return image
        if not front(camera):
            self.problem = 'cam_photo_hint'
            return image
        try:
            if self.points is None:
                self.points = anchors(np.asarray(photo))
                if self.points is None:
                    self.points = False
            if self.head is None and self.points is not False and settled and image.size[0] >= 256:
                found = anchors(np.asarray(image.convert('RGB')))
                if found is not None:
                    self.head = to_head(found, image.size[0], camera)
        except (OSError, RuntimeError, ImportError):          # no landmark model
            self.points = False
        if self.points is False:
            self.problem = 'cam_nophoto'
            return image
        if self.head is None:
            return image
        return overlay(image, photo, self.points, self.head, camera, self.opacity / 100, self.alpha)

    def draw_corner(self, canvas, folder, display):
        photo = self.load(folder) if self.corner else None
        if photo is None:
            return
        width, height = canvas.winfo_width(), canvas.winfo_height()
        room = (max(120, (width - int(display * 0.45)) // 2 - 12), max(120, int(height * 0.45)))
        small = photo.copy()
        if self.alpha is not None:
            small.putalpha(self.alpha)
        small.thumbnail(room)
        self.thumbnail = ImageTk.PhotoImage(small, master=canvas)
        canvas.create_image(8, 8, image=self.thumbnail, anchor='nw')
