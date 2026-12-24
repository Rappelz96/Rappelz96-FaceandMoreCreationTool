"""Why a face of the library is not offered as a hairstyle.  Read-only."""
from pathlib import Path

from pesfmt import FaceFpk

from .hair import HAIR_MODEL, SKIN
from .hair_studio import usable
from .hairmatch import hair_part_material


def reason(record):
    """(text key, values) for a face that cannot give its hair to another one; None when it can."""
    if usable(record):
        return None
    try:
        face = FaceFpk.read(str(Path(record['path']) / '#Win' / 'face.fpk'))
        if HAIR_MODEL not in face.model_names():
            return 'hair_why_nohair', {}
        model = face.model(HAIR_MODEL)
        names = [model.material_of(i)['name'] for i in range(len(model.meshes))]
    except Exception:                                    # noqa: BLE001 (that is the reason then)
        return 'hair_why_unreadable', {}
    if SKIN not in names:
        return 'hair_why_noscalp', {}
    other = sorted({name for name in names if not hair_part_material(name)})
    if other:
        return 'hair_why_foreign', {'parts': ', '.join(other)}
    return 'hair_why_other', {}
