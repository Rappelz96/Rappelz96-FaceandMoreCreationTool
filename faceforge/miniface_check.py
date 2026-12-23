"""Which built faces have no miniface, and which players got the very same picture.  No window code."""
import hashlib

from .miniface_studio import miniface_path


def check(faces):
    """faces: rows with 'id' and 'out' (the output folder of that face).  Returns (missing rows,
    groups of rows whose miniface files are identical)."""
    missing, same = [], {}
    for row in faces:
        try:
            data = miniface_path(row['out'], row['id']).read_bytes()
        except OSError:
            missing.append(row)
            continue
        same.setdefault(hashlib.sha256(data).hexdigest(), []).append(row)
    return missing, [group for group in same.values() if len(group) > 1]
