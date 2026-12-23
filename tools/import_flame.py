"""Import the official FLAME 2023 Open pickle or download ZIP for FaceForge."""
import argparse
import io
import pickle
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from faceforge.flame_prior import MODEL  # noqa: E402


class _UnusedSparseMatrix:
    """Receive the unused joint regressor state without installing SciPy."""


class _FlamePickle(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('numpy', 'dtype'):
            return np.dtype
        if name == '_frombuffer' and module in ('numpy.core.numeric', 'numpy._core.numeric'):
            return np._core.numeric._frombuffer
        if name == 'csc_matrix' and module in ('scipy.sparse._csc', 'scipy.sparse.csc'):
            return _UnusedSparseMatrix
        raise pickle.UnpicklingError(f'Unsupported entry in FLAME model: {module}.{name}')


def _read_model(path):
    name = 'flame2023_open.pkl'
    if path.suffix.casefold() == '.zip':
        with zipfile.ZipFile(path) as archive:
            members = [member for member in archive.infolist()
                       if PurePosixPath(member.filename).name.casefold() == name
                       and not member.filename.startswith('__MACOSX/')]
            if len(members) != 1 or members[0].file_size > 64 * 1024**2:
                raise ValueError(f'The ZIP must contain one official {name} file.')
            return archive.read(members[0])
    if path.name.casefold() != name or path.stat().st_size > 64 * 1024**2:
        raise ValueError(f'Expected the official {name} file.')
    return path.read_bytes()


def import_model(source, destination=MODEL):
    data = _FlamePickle(io.BytesIO(_read_model(source)), encoding='latin1').load()
    vertices = np.asarray(data['v_template'])
    faces = np.asarray(data['f'])
    shape = np.asarray(data['shapedirs'])
    if vertices.shape != (5023, 3) or shape.shape != (5023, 3, 400):
        raise ValueError('Unexpected FLAME 2023 Open vertex or shape layout.')
    if (faces.ndim != 2 or faces.shape[1] != 3 or not len(faces) or faces.dtype.kind not in 'iu'
            or faces.min() < 0 or faces.max() >= len(vertices)):
        raise ValueError('Invalid FLAME triangles.')
    modes = shape[..., :40]
    expression = shape[..., 300:350]                  # used to take a smile or open mouth out of a photo
    if (vertices.dtype.kind != 'f' or modes.dtype.kind != 'f'
            or not np.isfinite(vertices).all() or not np.isfinite(modes).all()
            or not np.isfinite(expression).all()):
        raise ValueError('Invalid FLAME vertex or shape values.')
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.tmp', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with temporary.open('wb') as stream:
            np.savez_compressed(stream, vertices=vertices.astype('f4'), faces=faces.astype('i4'),
                                shape=modes.astype('f4'), expression=expression.astype('f4'))
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Official flame2023_Open.pkl or download ZIP')
    args = parser.parse_args()
    try:
        print(import_model(args.source))
    except (OSError, ValueError, KeyError, TypeError, pickle.UnpicklingError, EOFError, zipfile.BadZipFile) as ex:
        parser.exit(1, f'FLAME import: {ex}\n')


if __name__ == '__main__':
    main()
