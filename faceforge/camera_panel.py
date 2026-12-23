"""Camera tab of the 3D workspace: sliders for the view, keyboard control and the list of keys and mouse actions.

KEYS is the only table of camera keys: the bindings and the list shown to the user both come from it.
The keys work only while the 3D picture has the keyboard focus, so typing in other fields is never affected."""
import tkinter as tk
from dataclasses import replace
from tkinter import ttk

from .model_viewer import Camera

TURN, SHIFT, ZOOM = 5.0, 0.03, 1.15      # degrees, share of the picture, factor per key press
VIEW_NAMES = ('3d_front', '3d_back', '3d_left', '3d_right', '3d_top', '3d_bottom')      # keys 1-6; 7, 8 are ¾ views

# (label shown, text key of the meaning, Tk key symbols, action)
KEYS = (
    ('← →', 'cam_rotate', ('Left', 'Right'), ('yaw', -TURN, TURN)),
    ('↑ ↓', 'cam_rotate', ('Up', 'Down'), ('pitch', -TURN, TURN)),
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
    canvas.bind('<ButtonPress>', lambda _: canvas.focus_set(), add='+')


class CameraPanel(ttk.Frame):
    def __init__(self, parent, workspace):
        super().__init__(parent, padding=8)
        self.ws = workspace
        t = workspace.t
        self.values = {}
        self.scales = {}
        for field, key, low, high, _factor in SLIDERS:
            ttk.Label(self, text=t(key)).pack(anchor='w')
            row = ttk.Frame(self)
            row.pack(fill='x', pady=(0, 2))
            value = self.values[field] = tk.IntVar(self, 0)
            box = ttk.Spinbox(row, from_=low, to=high, width=5, textvariable=value,
                              command=lambda f=field: self.apply(f, self.values[f]))
            box.pack(side='right')
            for name in ('<Return>', '<FocusOut>'):
                box.bind(name, lambda _e, f=field: self.apply(f, self.values[f]))
            scale = self.scales[field] = ttk.Scale(row, from_=low, to=high,
                                                   command=lambda v, f=field: self.apply(f, v))
            scale.pack(side='left', fill='x', expand=True, padx=(0, 6))
        ttk.Button(self, text=t('reset'), command=workspace.reset).pack(fill='x', pady=(4, 8))
        ttk.Label(self, text=t('cam_keys'), style='Panel.TLabel').pack(anchor='w')
        area = ttk.Frame(self)                      # takes the height that is left and scrolls
        area.pack(fill='both', expand=True)
        text = self.keys_text = tk.Text(area, wrap='word', width=20, height=4, relief='flat', padx=6, pady=4,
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
        self.sync()

    def meaning(self, key):
        if key == 'cam_views':
            return ', '.join([self.ws.t(name) for name in VIEW_NAMES] + ['¾ ←', '¾ →'])
        return self.ws.t(key)

    def apply(self, field, source):
        try:
            value = float(source.get() if isinstance(source, tk.Variable) else source)
        except (ValueError, tk.TclError):                 # half-typed number: show the real one again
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
