"""How much room the program's cache folder takes, and removing the preview pictures (they are drawn again when needed).

Only pictures (*.png) and left-over temporary files in the preview folders are ever removed; the library index, the face
indexes and downloaded models stay."""
from pathlib import Path

CACHE = Path(__file__).resolve().parents[1] / 'cache'
PREVIEWS = ('asset-library', 'text_layers')


def _size(path):
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _previews(cache):
    for name in PREVIEWS:
        for pattern in ('*.png', '*.tmp'):
            yield from (p for p in (Path(cache) / name).rglob(pattern) if p.is_file())


def usage(cache=CACHE):
    """Bytes of {'previews', 'models', 'other'}."""
    cache = Path(cache)
    files = [p for p in cache.rglob('*') if p.is_file()]
    total = sum(map(_size, files))
    previews = sum(map(_size, _previews(cache)))
    models = sum(_size(p) for p in files if p.relative_to(cache).parts[0] == 'models')
    return dict(previews=previews, models=models, other=total - previews - models)


def clear_previews(cache=CACHE):
    """Remove the preview pictures; returns the bytes freed."""
    freed = 0
    for path in list(_previews(cache)):
        size = _size(path)
        try:
            path.unlink()
            freed += size
        except OSError:                              # in use: stays
            pass
    return freed
