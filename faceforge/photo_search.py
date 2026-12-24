"""Finding photos of a player: open an image search in the browser, then take the chosen picture from the clipboard.

Nothing is fetched by the program itself. The head angle of a pasted picture decides whether it is a front or a side photo."""
import time
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

SIDE_FROM = 0.13          # the nose this far (share of the face width) off the middle: a side photo


def searches(name):
    """[(text key, url)] of the image searches."""
    return [(key, 'https://www.google.com/search?tbm=isch&q=' + quote_plus(f'{name} {words}'))
            for key, words in (('ps_front', 'footballer portrait'), ('ps_left', 'footballer left profile'),
                               ('ps_right', 'footballer right profile'))]


def tips(name):
    """[(label, url)] of places that often have player photos."""
    q = quote_plus(name)
    site = lambda domain: 'https://www.google.com/search?q=' + quote_plus(f'site:{domain} {name}')
    return [('Transfermarkt', f'https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche?query={q}'),
            ('SofaScore', f'https://www.sofascore.com/search?q={q}'),
            ('FotMob', f'https://www.fotmob.com/search?q={q}'),
            ('Sortitoutsi', site('sortitoutsi.net')),
            ('FootyRenders (cut-outs)', site('footyrenders.com')),
            ('Wikimedia Commons', f'https://commons.wikimedia.org/w/index.php?search={q}'),
            ('UEFA.com', site('uefa.com')),
            ('Soccerway', site('soccerway.com'))]


def head_angle(points):
    """'front', 'left' or 'right' (which side of the player one sees) from the 478 face landmarks."""
    nose, one, other = points[1][0], points[234][0], points[454][0]
    low, high = min(one, other), max(one, other)
    offset = (nose - low) / max(high - low, 1e-6) - 0.5
    if abs(offset) <= SIDE_FROM:
        return 'front'
    return 'left' if offset < 0 else 'right'


def clipboard_image():
    """The picture in the clipboard (PIL image), also when a picture file was copied; None when there is none."""
    from PIL import Image, ImageGrab
    try:
        content = ImageGrab.grabclipboard()
        if isinstance(content, list):
            content = Image.open(content[0]) if content else None
        return content.convert('RGB') if content is not None else None
    except (OSError, ValueError, NotImplementedError):
        return None


def save(image, folder, name):
    """Write the pasted picture as a new PNG below `folder`; never over an existing one."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = ''.join(c for c in name if c.isalnum() or c in ' -_').strip() or 'photo'
    stem += time.strftime('_%Y%m%d-%H%M%S')
    path, number = folder / f'{stem}.png', 2
    while path.exists():
        path, number = folder / f'{stem}_{number}.png', number + 1
    image.save(path, 'PNG')
    return str(path)


def open_dialog(parent, translate, name, paste, background):
    """The window with the searches, the paste button (also Ctrl+V) and the tips."""
    import tkinter as tk
    from tkinter import ttk
    dialog = tk.Toplevel(parent)
    dialog.title(translate('source_title', name=name))
    dialog.transient(parent)
    dialog.configure(bg=background)
    dialog.resizable(False, False)
    body = ttk.Frame(dialog, padding=12)
    body.pack(fill='both', expand=True)
    for key, url in searches(name):
        ttk.Button(body, text=translate(key), command=lambda u=url: webbrowser.open(u)).pack(fill='x', pady=2)
    ttk.Button(body, text=translate('ps_paste'), style='Accent.TButton', command=paste).pack(fill='x', pady=(10, 2))
    dialog.bind('<Control-v>', lambda _e: paste())
    ttk.Label(body, text=translate('ps_tips')).pack(anchor='w', pady=(12, 2))
    grid = ttk.Frame(body)
    grid.pack(fill='x')
    grid.columnconfigure((0, 1), weight=1)
    for i, (label, url) in enumerate(tips(name)):
        ttk.Button(grid, text=label, command=lambda u=url: webbrowser.open(u)).grid(row=i // 2, column=i % 2,
                                                                                    sticky='ew', padx=2, pady=2)
    ttk.Label(body, text=translate('source_note'), wraplength=430, justify='left').pack(anchor='w', pady=(10, 0))
    return dialog
