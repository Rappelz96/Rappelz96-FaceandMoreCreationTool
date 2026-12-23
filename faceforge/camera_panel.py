"""Camera tab of the 3D workspace: sliders for the view, keyboard control and the list of keys and mouse actions.

KEYS is the only table of camera keys: the bindings and the list shown to the user both come from it.
The keys work only while the 3D picture has the keyboard focus, so typing in other fields is never affected."""
import math
import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, ttk

from .model_viewer import Camera
from .viewport_photo import SIDE_LIMITS, front

TURN, SHIFT, ZOOM = 5.0, 0.03, 1.15      # degrees, share of the picture, factor per key press
VIEW_NAMES = ('3d_front', '3d_back', '3d_left', '3d_right', '3d_top', '3d_bottom')      # keys 1-6; 7, 8 are ¾ views

# (label shown, text key of the meaning, Tk key symbols, action)
KEYS = (
    ('← →', 'cam_yaw', ('Left', 'Right'), ('yaw', -TURN, TURN)),
    ('↑ ↓', 'cam_pitch', ('Up', 'Down'), ('pitch', -TURN, TURN)),
    ('Shift + ← → ↑ ↓', 'cam_pan', ('Shift-Left', 'Shift-Right', 'Shift-Up', 'Shift-Down'), ('pan',)),
    ('+ −', 'cam_zoom', ('plus', 'minus', 'KP_Add', 'KP_Subtract'), ('zoom',)),
    ('1 – 8', 'cam_views', tuple(f'Key-{n}' for n in range(1, 9)), ('view',)),
    ('0', 'reset', ('Key-0',), ('reset',)),
    ('W', '3d_wireframe', ('w', 'W'), ('wire',)),
    ('T', '3d_turntable', ('t', 'T'), ('turntable',)),
)
FIXED = (('Ctrl + Z', 'sculpt_undo'), ('Ctrl + Y', 'sculpt_redo'), ('Esc', 'cam_esc'))     # bound by the workspace
MOUSE = (('cam_left', 'cam_rotate'), ('cam_right', 'cam_pan'), ('cam_middle', 'cam_rotate'), ('cam_wheel', 'cam_zoom'))

# (camera field, text key, lowest, highest, shown value per unit)
SLIDERS = (('yaw', 'cam_yaw', -180, 180, 1), ('pitch', 'cam_pitch', -90, 90, 1), ('zoom', 'cam_zoom', 20, 800, 100),
           ('pan_x', 'cam_pan_x', -100, 100, 100), ('pan_y', 'cam_pan_y', -100, 100, 100))


FRONT_LIGHT = (0.4, 0.6, 1)                     # what the material view uses when nothing is chosen
LIGHT = (('side', 'cam_light_side', -180, 180), ('height', 'cam_light_height', -90, 90))


def light_angles(direction):
    x, y, z = direction or FRONT_LIGHT
    return dict(side=round(math.degrees(math.atan2(x, z))), height=round(math.degrees(math.atan2(y, math.hypot(x, z)))))


def light_vector(side, height):
    a, e = math.radians(side), math.radians(height)
    return math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)


def shown(camera, field, factor):
    value = getattr(camera, field) * factor
    if field == 'yaw':
        value = (value + 180) % 360 - 180
    return round(value)


def moved(camera, field, value):
    """The camera with one shown value changed, inside the limits the mouse has too."""
    low, high, factor = next((s[2], s[3], s[4]) for s in SLIDERS if s[0] == field)
    value = max(low, min(high, float(value))) / factor
    return replace(camera, **{field: value % 360 if field == 'yaw' else value})


def pressed(camera, action, keysym, shift=False):
    """New camera for a key of the 'yaw', 'pitch', 'pan' or 'zoom' rows."""
    kind = action[0]
    if kind in ('yaw', 'pitch'):
        step = action[1] if keysym in ('Left', 'Up') else action[2]
        if kind == 'yaw':
            return replace(camera, yaw=(camera.yaw + step) % 360)
        return replace(camera, pitch=max(-90, min(90, camera.pitch + step)))
    if kind == 'pan':
        step = SHIFT / camera.zoom
        dx, dy = dict(Left=(-step, 0), Right=(step, 0), Up=(0, -step), Down=(0, step))[keysym]
        return replace(camera, pan_x=camera.pan_x + dx, pan_y=camera.pan_y + dy)
    factor = ZOOM if keysym in ('plus', 'KP_Add') else 1 / ZOOM
    return replace(camera, zoom=max(.2, min(8, camera.zoom * factor)))


def bind_keys(workspace):
    canvas = workspace.canvas

    def handle(event, action):
        if workspace.stroke_from is not None:          # not while a sculpt stroke is running
            return 'break'
        kind = action[0]
        if kind == 'view':
            index = int(event.keysym) - 1
            workspace.view(index)
        elif kind == 'reset':
            workspace.reset()
        elif kind == 'wire':
            workspace.toggle_wireframe()
        elif kind == 'turntable':
            workspace.turntable.set(not workspace.turntable.get())
            workspace.request()
        else:
            workspace.turntable.set(False)
            if kind in ('yaw', 'pitch'):
                workspace.overlay.set_active(None)
            workspace.camera = pressed(workspace.camera, action, event.keysym)
            workspace.request()
        return 'break'

    for _label, _text, symbols, action in KEYS:
        for symbol in symbols:
            canvas.bind(f'<{symbol}>', lambda event, run=action: handle(event, run))
    for button in (1, 2, 3):   # per button: a plain <ButtonPress> loses against the <ButtonPress-1> of the view
        canvas.bind(f'<ButtonPress-{button}>', lambda _: canvas.focus_set(), add='+')


class CameraPanel(ttk.Frame):
    def __init__(self, parent, workspace):
        super().__init__(parent)
        self.ws = workspace
        t = workspace.t
        page = self.scrolling_page()
        self.values = {}
        self.scales = {}
        grid = ttk.Frame(page)
        grid.pack(fill='x')
        grid.columnconfigure(1, weight=1)
        for field, key, low, high, _factor in SLIDERS:
            self.row(grid, field, t(key), low, high, lambda source, f=field: self.apply(f, source))
        for field, key, low, high in LIGHT:
            self.row(grid, field, t(key), low, high, lambda source, f=field: self.apply_light(f, source))
        ttk.Button(page, text=t('reset'), command=workspace.reset).pack(fill='x', pady=4)
        photo = ttk.Frame(page)
        photo.pack(fill='x')
        photo.columnconfigure(1, weight=1)
        self.corner = tk.BooleanVar(self, workspace.photo.corner)
        ttk.Checkbutton(photo, text=t('cam_photo'), variable=self.corner, command=self.apply_photo).grid(
            row=0, column=0, columnspan=2, sticky='w')
        ttk.Button(photo, text=t('cam_photo_pick'), command=self.pick_photo).grid(row=0, column=2, sticky='e')
        self.row(photo, 'opacity', t('cam_overlay'), 0, 90, self.apply_opacity, number=1)
        ttk.Button(photo, text=t('cam_side'), command=self.open_side).grid(row=2, column=0, columnspan=3, sticky='ew')
        self.side_window = None
        self.split = tk.BooleanVar(self, workspace.split)
        ttk.Checkbutton(photo, text=t('cam_split'), variable=self.split, command=self.apply_split).grid(
            row=3, column=0, columnspan=3, sticky='w')
        self.scales['opacity'].configure(value=workspace.photo.opacity)
        self.values['opacity'].set(workspace.photo.opacity)
        self.problem = ttk.Label(page, style='Hint.TLabel', justify='left', wraplength=300)
        self.problem.pack(anchor='w', pady=(0, 4))
        ttk.Label(page, text=t('cam_keys'), style='Panel.TLabel').pack(anchor='w')
        area = ttk.Frame(page)
        area.pack(fill='both', expand=True)
        text = self.keys_text = tk.Text(area, wrap='word', width=20, height=18, relief='flat', padx=6, pady=4,
                                        font='TkDefaultFont', tabs=(110,))
        bar = ttk.Scrollbar(area, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)
        lines = [(label, self.meaning(key)) for label, key, _s, _a in KEYS]
        lines += [(label, t(key)) for label, key in FIXED]
        lines += [(t(label), t(key)) for label, key in MOUSE]
        text.tag_configure('entry', lmargin2=110, spacing1=3)
        text.insert('end', t('cam_focus') + '\n')
        for keys, meaning in lines:
            # a long mouse action takes its own line, key names sit beside their meaning
            text.insert('end', f'{keys}{chr(10) if len(keys) > 16 else chr(9)}{meaning}\n', 'entry')
        style = ttk.Style(self)                      # the colours of the other lists, light or dark
        text.configure(state='disabled', highlightthickness=0,
                       background=style.lookup('TEntry', 'fieldbackground') or 'white',
                       foreground=style.lookup('TLabel', 'foreground') or 'black')
        self.scroll_with_wheel(page)
        self.sync()

    def scrolling_page(self):
        """The whole tab scrolls, so nothing is squeezed away in a low window."""
        view = self.view = tk.Canvas(self, width=1, height=1, highlightthickness=0, borderwidth=0,
                                     background=ttk.Style(self).lookup('TFrame', 'background') or 'white')
        bar = ttk.Scrollbar(self, orient='vertical', command=view.yview)
        view.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        view.pack(side='left', fill='both', expand=True)
        page = ttk.Frame(view, padding=8)
        window = view.create_window(0, 0, window=page, anchor='nw')
        page.bind('<Configure>', lambda event: view.configure(scrollregion=(0, 0, event.width, event.height)))
        view.bind('<Configure>', lambda event: view.itemconfigure(window, width=event.width))
        return page

    def scroll_with_wheel(self, widget):
        """The wheel moves the page; number fields, sliders and the key list keep their own wheel."""
        if widget.winfo_class() not in ('Text', 'TSpinbox', 'TScale', 'TScrollbar'):
            widget.bind('<MouseWheel>', lambda event: self.view.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
        for child in widget.winfo_children():
            self.scroll_with_wheel(child)

    def row(self, parent, field, text, low, high, changed, number=None):
        """Label, slider and number field in one line; `changed` gets the new value or the field's variable."""
        n = parent.grid_size()[1] if number is None else number
        ttk.Label(parent, text=text, wraplength=120).grid(row=n, column=0, sticky='w', padx=(0, 6))
        value = self.values[field] = tk.IntVar(self, 0)
        box = ttk.Spinbox(parent, from_=low, to=high, width=4, textvariable=value, command=lambda: changed(value))
        box.grid(row=n, column=2, sticky='e', pady=1)
        for name in ('<Return>', '<FocusOut>'):
            box.bind(name, lambda _e: changed(value))
        scale = self.scales[field] = ttk.Scale(parent, from_=low, to=high, command=changed)
        scale.grid(row=n, column=1, sticky='ew', padx=(0, 6))

    def number(self, source):
        """The number of a slider position or number field; None for a half-typed entry."""
        try:
            return float(source.get() if isinstance(source, tk.Variable) else source)
        except (ValueError, tk.TclError):
            return None

    def apply_light(self, field, source):
        value = self.number(source)
        angles = light_angles(self.ws.light_dir)
        if value is None:
            return self.sync()
        if round(value) != angles[field]:
            angles[field] = max(-180, min(180, round(value)))
            self.ws.set_light(light_vector(**angles))

    def apply_opacity(self, source):
        value = self.number(source)
        if value is None:
            value = self.ws.photo.opacity
        value = max(0, min(90, round(value)))
        self.values['opacity'].set(value)
        self.scales['opacity'].configure(value=value)
        if value != self.ws.photo.opacity:
            self.ws.photo.opacity = value
            if value and not front(self.ws.camera) and not self.ws.photo.side_matches(self.ws.folder, self.ws.camera):
                self.ws.view(0)
            self.ws.present()

    def apply_photo(self):
        self.ws.photo.corner = self.corner.get()
        self.ws.present()

    def pick_photo(self):
        path = filedialog.askopenfilename(parent=self.ws.win, filetypes=[
            ('Fotos / photos', '*.jpg *.jpeg *.png *.webp *.bmp'), ('*', '*')])
        if path:
            self.ws.photo.set_photo(self.ws.folder, path)
            if not self.ws.photo.active:
                self.corner.set(True)
                self.ws.photo.corner = True
            self.ws.present()

    def apply_split(self):
        self.ws.split = self.split.get()
        self.ws.request()

    def open_side(self):
        """Choose a side photo for the present view and align it with four sliders."""
        ws = self.ws
        if front(ws.camera):
            return self.photo_problem('cam_side_hint')
        folder, camera = ws.folder, ws.camera
        entry = ws.photo.side(folder)
        if not entry or not (abs(entry['yaw'] - camera.yaw) < 0.5 and abs(entry['pitch'] - camera.pitch) < 0.5):
            path = filedialog.askopenfilename(parent=ws.win, filetypes=[
                ('Fotos / photos', '*.jpg *.jpeg *.png *.webp *.bmp'), ('*', '*')])
            if not path:
                return
            start = entry or dict(size=100, x=0, y=0, tilt=0)
            entry = {**start, 'path': path, 'yaw': camera.yaw, 'pitch': camera.pitch}
            ws.photo.set_side(folder, entry)
        if not ws.photo.opacity:
            self.apply_opacity(50)
        ws.present()
        self.side_dialog(folder, entry)

    def side_dialog(self, folder, entry):
        if self.side_window is not None and self.side_window.winfo_exists():
            self.side_window.destroy()
        t = self.ws.t
        win = self.side_window = tk.Toplevel(self)
        win.title(t('cam_side').rstrip(' .…'))
        win.transient(self.winfo_toplevel())
        win.resizable(False, False)
        body = ttk.Frame(win, padding=10)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1, minsize=260)
        entry = dict(entry)

        def changed(field, source):
            value = self.number(source)
            if value is None or self.ws.folder != folder:
                return
            low, high = SIDE_LIMITS[field]
            value = max(low, min(high, round(value)))
            if value == round(entry[field]):
                return
            self.values['side_' + field].set(value)
            self.scales['side_' + field].configure(value=value)
            entry[field] = value
            self.ws.photo.sides[str(folder)] = dict(entry)
            self.ws.present()

        def drag(dx, dy):
            for field, step in (('x', dx), ('y', dy)):
                low, high = SIDE_LIMITS[field]
                entry[field] = max(low, min(high, entry[field] + step))
                self.values['side_' + field].set(round(entry[field]))
                self.scales['side_' + field].configure(value=entry[field])
            self.ws.photo.sides[str(folder)] = dict(entry)
            self.ws.present()

        self.ws.side_drag = drag

        def close(remove=False):
            self.ws.side_drag = None
            self.ws.photo.set_side(folder, None if remove else dict(entry))
            win.destroy()
            if self.ws.folder == folder:
                self.ws.present()

        for field, key in (('size', 'cam_zoom'), ('x', 'cam_pan_x'), ('y', 'cam_pan_y'), ('tilt', 'cam_pitch')):
            start = entry[field]
            self.row(body, 'side_' + field, t(key), *SIDE_LIMITS[field], lambda source, f=field: changed(f, source))
            self.values['side_' + field].set(round(start))
            self.scales['side_' + field].configure(value=start)
        ttk.Label(body, text=t('cam_side_drag'), style='Hint.TLabel').grid(row=4, column=0, columnspan=3, sticky='w', pady=(4, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=5, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        ttk.Button(buttons, text=t('cam_side_remove'), command=lambda: close(True)).pack(side='left')
        ttk.Button(buttons, text=t('help_close'), command=close).pack(side='right')
        win.protocol('WM_DELETE_WINDOW', close)

    def photo_problem(self, key):
        self.problem.configure(text=self.ws.t(key) if key else '')

    def meaning(self, key):
        if key == 'cam_views':
            return ', '.join([self.ws.t(name) for name in VIEW_NAMES] + ['¾ ←', '¾ →'])
        return self.ws.t(key).split(' (')[0]          # "Rotation (°)" without the unit

    def apply(self, field, source):
        value = self.number(source)
        if value is None:                                 # half-typed number: show the real one again
            return self.sync()
        if round(value) == shown(self.ws.camera, field, dict((s[0], s[4]) for s in SLIDERS)[field]):
            return
        self.ws.turntable.set(False)
        if field in ('yaw', 'pitch'):
            self.ws.overlay.set_active(None)
        self.ws.camera = moved(self.ws.camera, field, value)
        self.ws.request()

    def sync(self):
        """Show the camera as it is now (called whenever the view is asked to redraw)."""
        camera = getattr(self.ws, 'camera', None) or Camera()
        for field, _key, _low, _high, factor in SLIDERS:
            value = shown(camera, field, factor)
            try:
                if self.values[field].get() != value:
                    self.values[field].set(value)
            except tk.TclError:
                self.values[field].set(value)
            if round(float(self.scales[field].cget('value'))) != value:
                self.scales[field].configure(value=value)
        for field, value in light_angles(getattr(self.ws, 'light_dir', None)).items():
            self.values[field].set(value)
            self.scales[field].configure(value=value)
