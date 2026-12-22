"""UV map of a face texture: the triangles of every mesh that uses the texture, drawn as lines over it.

Read-only: it only reads the models' uv0 channel (the one the renderer samples) and never changes a file.
V is used as stored, exactly as head.Head.render samples it, so the map lines up with the 3D result."""
import numpy as np
from PIL import Image, ImageDraw

COLOURS = ((255, 90, 90), (90, 220, 120), (90, 160, 255), (255, 210, 60), (220, 110, 255), (90, 230, 230))


def parts_for(head, stem):
    return [p for p in head.parts if p.texture == stem]


def segments(part, size):
    """Unique triangle edges of a part in pixel coordinates: array (n, 2, 2)."""
    f = part.faces
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    uv = np.asarray(part.uv, np.float64) * np.array([size[0], size[1]])
    return uv[edges]


def overlay(head, stem, size, highlight=None):
    """Transparent RGBA picture of `size` with the UV edges; `highlight` (part name) is drawn thicker and brighter."""
    img = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for k, part in enumerate(parts_for(head, stem)):
        colour = COLOURS[k % len(COLOURS)]
        bright = highlight is None or highlight == part.name
        fill = colour + ((230 if highlight else 150) if bright else 40,)
        for a, b in segments(part, size):
            draw.line((a[0], a[1], b[0], b[1]), fill=fill, width=2 if highlight == part.name else 1)
    return img


def usage(head, stem):
    """[(part name, triangles, share of the 0..1 UV square covered, uv inside 0..1 in %)] per part using the texture."""
    out = []
    for part in parts_for(head, stem):
        uv = np.asarray(part.uv)
        t = uv[part.faces]
        area = 0.5 * np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) -
                            (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1]))
        inside = float(((uv >= 0) & (uv <= 1)).all(axis=1).mean() * 100)
        out.append((part.name, int(len(part.faces)), float(area.sum()), inside))
    return out


def texture_info(ftex):
    """'1024 x 1024, DXT5, 11 mips' style description of a Ftex."""
    name = {2: 'DXT1', 4: 'DXT5', 11: 'BC7'}.get(ftex.format, f'code {ftex.format}')
    return f'{ftex.width} x {ftex.height}, {name}, {ftex.mip_count} mips'
