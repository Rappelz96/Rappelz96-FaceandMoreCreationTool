"""Shared Tk design tokens and native window chrome."""
import os
import re
import tkinter as tk
from tkinter import ttk

PALETTES = {
    # anthracite, flat, one calm blue (0.88): background, panel, field, accent, glow, text, dim, line
    'graphite': ('#16171a', '#1f2126', '#2a2d33', '#3d7eff', '#8fb4ff', '#eceef2', '#9aa0aa', '#34383f'),
    'cyber': ('#101a2b', '#1b2b42', '#253650', '#2388f5', '#55aaff', '#edf4ff', '#9db4d4', '#2f4461'),   # Cyber Blue
    'original': ('#151c25', '#202c39', '#29394a', '#147bc9', '#8cd2ff', '#f1f5f9', '#b4c5d5', '#3b5267'),
    'dark': ('#10131c', '#191f2c', '#252e40', '#7957d5', '#d2c3ff', '#f2f4f8', '#bcc6d8', '#404d64'),
    'studio': ('#f5f5f7', '#ffffff', '#ececf0', '#007aff', '#0066d6', '#1d1d1f', '#6e6e73', '#d2d2d7'),
    'studiodark': ('#1c1c1e', '#2c2c2e', '#3a3a3c', '#0a84ff', '#6cb0ff', '#f5f5f7', '#a1a1a6', '#48484a'),
    'light': ('#eaf0f6', '#ffffff', '#f7faff', '#155fa0', '#0b528d', '#15243a', '#526173', '#c4d3e2'),
}


LIGHT_THEMES = ('light', 'studio')
STUDIO_THEMES = ('studio', 'studiodark', 'graphite')


def apply(root, theme):
    background, panel, field, accent, glow, text, dim, line = PALETTES.get(theme, PALETTES['cyber'])
    light = theme in LIGHT_THEMES
    head = '#195b8a' if light else panel
    cyber = theme == 'cyber'
    hover = '#e0edfa' if light else '#2a3f5e' if cyber else '#354456'
    on_accent = '#0b1620' if cyber else 'white'
    nav = '#d9e6f2' if light else '#17243a' if cyber else panel
    style = ttk.Style(root)
    style.theme_use('clam')
    root.configure(background=background)
    font = ('Segoe UI', 10)
    for key, value in (('background', panel), ('foreground', text), ('selectBackground', accent)):
        root.option_add('*TCombobox*Listbox.' + key, value)
    style.configure('.', background=background, foreground=text, fieldbackground=field, bordercolor=line,
                    lightcolor=panel, darkcolor=background, troughcolor=field, focuscolor=accent,
                    selectbackground=accent, selectforeground=on_accent, font=font)
    style.configure('TFrame', background=background)
    for name in ('Panel', 'Card', 'Toolbar', 'Overlay'):
        style.configure(name + '.TFrame', background=panel, borderwidth=0)
        style.configure(name + '.TLabel', background=panel, foreground=text)
    style.configure('Card.TFrame', background=panel, borderwidth=1, relief='solid', bordercolor=line)
    style.configure('Badge.TLabel', background=accent, foreground=on_accent, font=('Segoe UI Semibold', 10), padding=(10, 4))
    style.configure('Metric.TLabel', background=panel, foreground=glow, font=('Segoe UI Semibold', 13))
    style.configure('Head.TFrame', background=head)
    style.configure('Head.TLabel', background=head, foreground='white', font=('Segoe UI Semibold', 21))
    style.configure('HeadSub.TLabel', background=head, foreground='#d2edff' if light else glow, font=font)
    style.configure('HeadVer.TLabel', background=head, foreground='#e2f2ff' if light else dim, font=('Segoe UI', 9))
    style.configure('TLabel', foreground=text, background=background)
    style.configure('Hint.TLabel', foreground=dim)
    style.configure('Section.TLabel', font=('Segoe UI Semibold', 13), foreground=glow)
    grade = dict(zip(('good', 'ok', 'bad'), ('#166534', '#774600', '#a52727') if light else
                     ('#32c995', '#f5a623', '#ef5265') if cyber else ('#77e4a0', '#ffd17a', '#ff8585')))
    style.configure('Note.TLabel', foreground=grade['ok'])
    style.configure('Status.TLabel', foreground=glow, font=('Segoe UI Semibold', 10))
    style.configure('TLabelframe', background=background, bordercolor=line, relief='solid', borderwidth=1)
    style.configure('TLabelframe.Label', background=background, foreground=glow, font=('Segoe UI Semibold', 10))
    style.configure('TNotebook', background=background, bordercolor=line, tabmargins=(6, 6, 6, 0), borderwidth=1)
    style.configure('TNotebook.Tab', background=panel, foreground=dim, padding=(18, 9), bordercolor=line,
                    font=('Segoe UI Semibold', 10))
    style.map('TNotebook.Tab', background=[('selected', accent), ('active', hover)], foreground=[('selected', on_accent)])
    style.configure('TButton', background=panel, foreground=text, bordercolor=line, padding=(11, 6), focusthickness=1)
    style.map('TButton', background=[('pressed', field), ('active', hover)], bordercolor=[('focus', glow)])
    style.configure('Accent.TButton', background=accent, foreground=on_accent, padding=(15, 7), font=('Segoe UI Semibold', 10))
    style.map('Accent.TButton', foreground=[('disabled', dim)], background=[('disabled', field), ('pressed', accent), ('active', glow if cyber else '#2999e4' if theme != 'dark' else '#9576e8')])
    style.configure('Tile.TButton', background=panel, foreground=text, padding=4, bordercolor=line, focusthickness=1)
    style.map('Tile.TButton', background=[('active', hover)], bordercolor=[('active', glow), ('focus', glow)])
    style.configure('TileSelected.TButton', background=accent, foreground=on_accent, padding=4, bordercolor=glow)
    style.map('TileSelected.TButton', background=[('active', accent)], foreground=[('active', on_accent)])
    style.configure('Danger.TButton', background=panel, foreground=grade['bad'], padding=(11, 6), bordercolor=line)
    style.map('Danger.TButton', background=[('active', hover)])
    style.configure('Donate.TButton', background='#ffc439', foreground='#0a1530', font=('Segoe UI Semibold', 10), padding=(12, 4), bordercolor='#ffc439')
    style.map('Donate.TButton', background=[('pressed', '#e0a800'), ('active', '#ffd466')])
    style.configure('TCheckbutton', indicatorbackground=field, indicatorforeground=glow, padding=(2, 4))
    style.map('TCheckbutton', indicatorbackground=[('selected', accent)], background=[('active', background)])
    style.configure('TRadiobutton', indicatorbackground=field, indicatorforeground=glow, padding=(2, 4))
    style.configure('TEntry', fieldbackground=field, foreground=text, insertcolor=text, padding=4)
    style.configure('TCombobox', fieldbackground=field, foreground=text, background=panel, arrowcolor=text, padding=4)
    style.map('TCombobox', fieldbackground=[('readonly', field)], foreground=[('readonly', text)])
    style.configure('Treeview', background=field, fieldbackground=field, foreground=text, rowheight=32, bordercolor=line)
    style.configure('Treeview.Heading', background=panel, foreground=glow, font=('Segoe UI Semibold', 10), relief='flat', padding=(10, 7))
    style.map('Treeview.Heading', background=[('active', hover)])
    style.map('Treeview', background=[('selected', accent)], foreground=[('selected', on_accent)])
    for name in ('Horizontal.TProgressbar', 'Glow.Horizontal.TProgressbar'):
        style.configure(name, troughcolor=field, background=accent, bordercolor=line, lightcolor=glow, darkcolor=accent, thickness=10)
    style.configure('TScale', background=background, troughcolor=field)
    style.configure('TScrollbar', background=panel, troughcolor=background, arrowcolor=text, bordercolor=line)
    style.configure('TPanedwindow', background=background)
    # Modern UI shell: hidden notebook tabs, sidebar and cards.
    style.layout('Shell.TNotebook.Tab', [])
    style.configure('Shell.TNotebook', background=background, borderwidth=0, tabmargins=0, padding=0)
    style.configure('Nav.TFrame', background=nav)
    style.configure('NavBrand.TLabel', background=nav, foreground=glow, font=('Segoe UI Semibold', 17))
    style.configure('NavFoot.TLabel', background=nav, foreground=dim, font=('Segoe UI', 9))
    style.configure('Nav.TButton', background=nav, foreground=text, anchor='w', padding=(14, 10),
                    borderwidth=0, relief='flat', font=('Segoe UI', 11))
    style.map('Nav.TButton', background=[('active', hover if not cyber else '#2d4468')])
    style.configure('NavActive.TButton', background=accent, foreground=on_accent, anchor='w', padding=(14, 10),
                    borderwidth=0, relief='flat', font=('Segoe UI Semibold', 11))
    style.map('NavActive.TButton', background=[('active', glow if cyber else accent)])
    style.configure('CardTitle.TLabel', background=panel, foreground=glow, font=('Segoe UI Semibold', 12))
    style.configure('CardHint.TLabel', background=panel, foreground=dim)
    style.configure('Stat.TLabel', background=panel, foreground=text, font=('Segoe UI Semibold', 22))
    style.configure('Chip.TButton', background=panel, foreground=dim, padding=(10, 3), borderwidth=0, font=('Segoe UI', 9))
    style.map('Chip.TButton', background=[('active', hover)], foreground=[('active', text)])
    style.configure('ChipActive.TButton', background=accent, foreground=on_accent, padding=(10, 3), borderwidth=0,
                    font=('Segoe UI Semibold', 9))
    style.map('ChipActive.TButton', background=[('active', accent)])
    style.configure('Icon.TButton', background=panel, foreground=text, padding=(4, 3), borderwidth=0,
                    font=('Segoe UI Symbol', 12))
    style.map('Icon.TButton', background=[('active', hover)], foreground=[('active', glow)])
    style.configure('Tooltip.TLabel', background=field, foreground=text, padding=(8, 4), borderwidth=1,
                    relief='solid')
    if theme in STUDIO_THEMES:
        studio(style, theme, (background, panel, field, accent, glow, text, dim, line), grade)
    if not getattr(root, '_faceforge_chrome', False):
        root.bind_all('<Map>', native_chrome, add='+')
        root._faceforge_chrome = True
    return grade


def studio(style, theme, palette, grade):
    """Calm, Apple-inspired look: flat surfaces, no frames, one blue accent, soft grey controls."""
    background, panel, field, accent, glow, text, dim, line = palette
    side, soft, softer = {'studiodark': ('#2c2c2e', '#3a3a3c', '#48484a'),
                          'graphite': ('#101114', '#2a2d33', '#383c44')}.get(theme, ('#e8e8ed', '#e3e3e8', '#d8d8de'))
    title = ('Segoe UI Semibold', 11)
    style.configure('.', bordercolor=background, lightcolor=background, darkcolor=background, focuscolor=accent)
    style.configure('Card.TFrame', background=panel, borderwidth=0)
    style.configure('Head.TFrame', background=background)
    style.configure('Head.TLabel', background=background, foreground=text, font=('Segoe UI Semibold', 20))
    style.configure('HeadSub.TLabel', background=background, foreground=dim)
    style.configure('HeadVer.TLabel', background=background, foreground=dim)
    style.configure('Badge.TLabel', background=soft, foreground=text)
    style.configure('Section.TLabel', foreground=text, font=('Segoe UI Semibold', 13))
    style.configure('TLabelframe', background=background, borderwidth=0)
    style.configure('TLabelframe.Label', background=background, foreground=dim, font=('Segoe UI Semibold', 10))
    style.configure('CardTitle.TLabel', foreground=text, font=('Segoe UI Semibold', 13))
    style.configure('Status.TLabel', foreground=dim, font=('Segoe UI', 10))
    style.configure('Metric.TLabel', foreground=text)
    style.configure('TButton', background=soft, foreground=text, bordercolor=soft, lightcolor=soft, darkcolor=soft,
                    padding=(11, 6), borderwidth=0, relief='flat')
    style.map('TButton', background=[('pressed', softer), ('active', softer)], bordercolor=[('focus', accent)],
              lightcolor=[('active', softer)], darkcolor=[('active', softer)])
    style.configure('Accent.TButton', background=accent, foreground='white', bordercolor=accent, lightcolor=accent,
                    darkcolor=accent, padding=(15, 7), font=('Segoe UI Semibold', 10))
    style.map('Accent.TButton', background=[('disabled', soft), ('pressed', glow), ('active', glow)],
              foreground=[('disabled', dim)], lightcolor=[('active', glow)], darkcolor=[('active', glow)])
    style.configure('Danger.TButton', background=soft, foreground=grade['bad'], bordercolor=soft)
    style.configure('Tile.TButton', background=panel, bordercolor=panel, lightcolor=panel, darkcolor=panel)
    style.map('Tile.TButton', background=[('active', soft)], bordercolor=[('focus', accent)])
    style.configure('TileSelected.TButton', background=accent, foreground='white', bordercolor=accent)
    style.configure('Nav.TFrame', background=side)
    style.configure('NavBrand.TLabel', background=side, foreground=text, font=('Segoe UI Semibold', 16))
    style.configure('NavFoot.TLabel', background=side, foreground=dim)
    style.configure('Nav.TButton', background=side, foreground=text, bordercolor=side, lightcolor=side, darkcolor=side,
                    padding=(14, 9), borderwidth=0)
    style.map('Nav.TButton', background=[('active', softer)], lightcolor=[('active', softer)], darkcolor=[('active', softer)])
    style.configure('NavActive.TButton', background=accent, foreground='white', bordercolor=accent, lightcolor=accent,
                    darkcolor=accent, padding=(14, 9))
    style.map('NavActive.TButton', background=[('active', accent)])
    style.configure('TNotebook.Tab', background=background, foreground=dim, padding=(16, 8), bordercolor=background,
                    font=title)
    style.map('TNotebook.Tab', background=[('selected', soft), ('active', soft)], foreground=[('selected', text)])
    style.configure('TNotebook', borderwidth=0)
    style.configure('TEntry', fieldbackground=field, bordercolor=field, lightcolor=field, darkcolor=field, padding=6)
    style.map('TEntry', bordercolor=[('focus', accent)], lightcolor=[('focus', accent)], darkcolor=[('focus', accent)])
    style.configure('TCombobox', fieldbackground=field, background=soft, bordercolor=field, lightcolor=field,
                    darkcolor=field, arrowcolor=text, padding=6)
    style.map('TCombobox', bordercolor=[('focus', accent)], fieldbackground=[('readonly', field)])
    style.configure('Treeview', background=panel, fieldbackground=panel, bordercolor=panel, rowheight=34)
    style.configure('Treeview.Heading', background=background, foreground=dim, font=('Segoe UI Semibold', 10),
                    padding=(10, 8))
    style.map('Treeview.Heading', background=[('active', soft)])
    style.map('Treeview', background=[('selected', accent)], foreground=[('selected', 'white')])
    style.configure('TScrollbar', background=soft, troughcolor=background, bordercolor=background, arrowcolor=dim,
                    relief='flat')
    for name in ('Horizontal.TProgressbar', 'Glow.Horizontal.TProgressbar'):
        style.configure(name, troughcolor=soft, background=accent, bordercolor=soft, lightcolor=accent,
                        darkcolor=accent, thickness=8)
    style.configure('TCheckbutton', indicatorbackground=field, indicatorforeground='white', background=background)
    style.map('TCheckbutton', indicatorbackground=[('selected', accent)])
    style.configure('TRadiobutton', indicatorbackground=field, indicatorforeground='white')
    style.map('TRadiobutton', indicatorbackground=[('selected', accent)])
    style.map('TScrollbar', background=[('disabled', background), ('active', softer), ('!active', soft)],
              troughcolor=[('!disabled', background)])
    style.configure('TScale', background=dim, troughcolor=softer, bordercolor=softer, lightcolor=dim, darkcolor=dim)
    style.map('TScale', background=[('active', text)])
    style.configure('Tooltip.TLabel', background=soft, borderwidth=0)


def native_chrome(event):
    window = event.widget
    if not isinstance(window, (tk.Toplevel, tk.Tk)):
        return
    style = ttk.Style(window)
    window.configure(background=style.lookup('TFrame', 'background'))
    if os.name == 'nt':
        try:
            import ctypes as c
            from ctypes import wintypes
            get_parent = c.windll.user32.GetParent
            get_parent.argtypes = [wintypes.HWND]
            get_parent.restype = wintypes.HWND
            hwnd = get_parent(window.winfo_id())
            value = c.c_int(2)  # DWM_WINDOW_CORNER_PREFERENCE: round on Windows 11
            c.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, c.byref(value), c.sizeof(value))
        except (OSError, AttributeError, tk.TclError):
            pass


# Below this height of the page area (a maximised window on a 1080p screen has more) the window is laid out tighter.
COMPACT_BELOW = 930


def side_titles(cards, compact):
    """Card headings beside their content instead of above it (saves one line per card)."""
    width = max((len(card.heading.cget('text')) for card in cards), default=0)
    for card in cards:
        card.heading.configure(width=width if compact else 0)
        card.heading.pack_configure(side='left' if compact else 'top', anchor='nw' if compact else 'w')
        card.body.pack_configure(side='left' if compact else 'top')


def shown(widget, visible, **where):
    """Pack or unpack a widget, keeping how it was packed."""
    if not visible and widget.winfo_manager():
        widget.packing = {key: value for key, value in widget.pack_info().items() if key != 'in'}
        widget.pack_forget()
    elif visible and not widget.winfo_manager() and hasattr(widget, 'packing'):
        widget.pack(**widget.packing, **where)


def fit_texts(widget):
    """Widen comboboxes and table columns so that translated texts are not cut off."""
    from tkinter import font as tkfont
    try:
        kind = widget.winfo_class()
        if kind == 'TCombobox':
            font = tkfont.nametofont(str(widget.cget('font') or 'TkTextFont'), root=widget)
            style_font = ttk.Style(widget).lookup('TCombobox', 'font') or ttk.Style(widget).lookup('.', 'font')
            if style_font:
                font = tkfont.Font(root=widget, font=style_font)
            values = [str(value) for value in (*widget.tk.splitlist(widget.cget('values')), widget.get())]
            longest = max(map(font.measure, values), default=0)
            needed = longest // max(1, tkfont.nametofont('TkTextFont', root=widget).measure('0')) + 2
            if needed > int(widget.cget('width')):
                widget.configure(width=needed)
        elif kind == 'TButton' and int(widget.cget('width') or 0):
            needed = len(str(widget.cget('text'))) + 3
            if needed > int(widget.cget('width')):
                widget.configure(width=needed)
        elif kind == 'Treeview' and 'headings' in str(widget.cget('show')):
            font = tkfont.Font(root=widget, font=('Segoe UI Semibold', 10))
            for column in widget.cget('columns'):
                needed = font.measure(widget.heading(column, 'text')) + 24
                if needed > widget.column(column, 'width'):
                    widget.column(column, width=needed, minwidth=needed)
        for child in widget.winfo_children():
            fit_texts(child)
    except tk.TclError:
        pass


def column_width(widget, width):
    """A table column's starting width: narrower on small screens so that pages need no sideways scrolling."""
    factor = max(.62, min(1.0, (widget.winfo_screenwidth() - 40) / 1880))
    return int(width * factor)


def wrapping(label, start=600):
    """Let a long text break with the space it gets instead of forcing the window wide."""
    label.configure(wraplength=start, justify='left')
    label.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))


def wrap_tail(row, tail):
    """Keep the right-hand buttons of a toolbar visible: they move to a second line when the row is too narrow.
    tail: a frame with the same master as row, holding those buttons."""
    below = ttk.Frame(row.master)            # packed only while it is used, so it costs no height otherwise
    where = []

    def place(_event=None):
        need = sum(child.winfo_reqwidth() + 8 for child in row.pack_slaves() if child is not tail) + tail.winfo_reqwidth() + 16
        inside = need <= row.winfo_width()
        if where != [inside]:
            where[:] = [inside]
            tail.pack_forget()
            if inside:
                below.pack_forget()
            else:
                below.pack(after=row, fill='x')
            tail.pack(in_=row if inside else below, side='right', padx=0 if inside else 6)
            tail.lift()
    row.bind('<Configure>', place, add='+')
    place()


def scroll_column(parent, **pack):
    """A column that scrolls only when the screen is too low for it; returns the frame to fill."""
    outer = ttk.Frame(parent)
    outer.pack(**pack)
    canvas = tk.Canvas(outer, highlightthickness=0, width=1, height=1, yscrollincrement=24,
                       background=ttk.Style(parent).lookup('TFrame', 'background') or None)
    bar = ttk.Scrollbar(outer, orient='vertical', command=canvas.yview)
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side='left', fill='both', expand=True)
    inner = ttk.Frame(canvas)
    item = canvas.create_window(0, 0, window=inner, anchor='nw')
    limit = parent.winfo_screenheight() - 140

    def fit(_event=None):
        canvas.configure(width=inner.winfo_reqwidth(), height=min(inner.winfo_reqheight(), limit))
        canvas.itemconfigure(item, width=max(canvas.winfo_width(), inner.winfo_reqwidth()),
                             height=max(canvas.winfo_height(), inner.winfo_reqheight()))
        canvas.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
        needed = 1 < canvas.winfo_height() < inner.winfo_reqheight() - 2
        if needed and not bar.winfo_manager():
            bar.pack(side='right', fill='y')
        elif not needed and bar.winfo_manager():
            bar.pack_forget()

    def wheel(event):
        if bar.winfo_manager() and str(event.widget).startswith(str(outer)):
            canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
    inner.bind('<Configure>', fit)
    canvas.bind('<Configure>', fit)
    parent.winfo_toplevel().bind('<MouseWheel>', wheel, add='+')
    return inner


def keep_on_screen(window):
    """Make a window as large as its content asks for, but never larger than the screen or outside it."""
    window.update()                          # twice: scroll columns take their size from the first pass
    window.update()
    sw, sh = window.winfo_screenwidth(), window.winfo_screenheight()
    fixed = re.match(r'(\d+)x(\d+)', window.geometry())
    width = max(window.winfo_reqwidth(), int(fixed[1]) if fixed and window.winfo_ismapped() else 0)
    height = max(window.winfo_reqheight(), int(fixed[2]) if fixed and window.winfo_ismapped() else 0)
    width, height = min(width, sw - 40), min(height, sh - 90)
    window.minsize(min(width, window.minsize()[0] or width), min(height, window.minsize()[1] or height))
    window.geometry(f'{width}x{height}+{max(0, (sw - width) // 2)}+{max(0, (sh - height) // 2 - 20)}')


def fit_geometry(window, width, height):
    """window.geometry(width x height), shrunk to what the screen offers."""
    width = min(width, window.winfo_screenwidth() - 40)
    height = min(height, window.winfo_screenheight() - 90)
    window.geometry(f'{width}x{height}')


def configure_row_stripes(tree):
    style = ttk.Style(tree)
    tree.tag_configure('row_even', background=style.lookup('Treeview', 'fieldbackground'))
    tree.tag_configure('row_odd', background=style.lookup('Panel.TFrame', 'background'))


def configure_status_tags(tree):
    style = ttk.Style(tree)
    light = style.lookup('TFrame', 'background') in {PALETTES[key][0] for key in LIGHT_THEMES}
    ok, warning, error = ('#166534', '#774600', '#a52727') if light else ('#32c995', '#f5a623', '#ef5265')
    configure_row_stripes(tree)
    for name, colour in (('OK', ok), ('WARNING', warning), ('ERROR', error), ('new', warning),
                         ('updated', warning), ('imported', ok), ('error', error), ('duplicate', warning)):
        tree.tag_configure(name, foreground=colour)


WINDOW_SIZES = ('auto', '1100x720', '1280x800', '1440x900', '1600x900', '1920x1080', '2560x1440')


def normalize_window_size(value):
    """Keep a portable resolution preference, including custom dimensions."""
    import re
    value = str(value).strip().lower().replace('×', 'x').replace(' ', '')
    if value == 'auto':
        return value
    match = re.fullmatch(r'([0-9]{3,4})x([0-9]{3,4})', value)
    if match:
        width, height = (int(number) for number in match.groups())
        if 760 <= width <= 7680 and 480 <= height <= 4320:
            return f'{width}x{height}'
    return 'auto'


def fit_window_size(value, screen_width, screen_height):
    """Fit the requested client area inside the current Tk screen."""
    maximum = max(1, screen_width - 40), max(1, screen_height - 90)
    value = normalize_window_size(value)
    if value == 'auto':
        return maximum
    width, height = map(int, value.split('x'))
    return min(width, maximum[0]), min(height, maximum[1])


def apply_window_size(window, preference, center=False):
    sw, sh = window.winfo_screenwidth(), window.winfo_screenheight()
    width, height = fit_window_size(preference, sw, sh)
    if window.state() == 'zoomed':
        window.state('normal')
    window.minsize(min(760, width), min(480, height))
    geometry = f'{width}x{height}'
    if center:
        geometry += f'+{max(0, (sw-width)//2)}+{max(0, (sh-height)//2-20)}'
    window.geometry(geometry)
    return width, height
