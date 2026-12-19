"""pesfmt - read and write PES 2021 face files (FPK archives and FMDL models).

    from pesfmt import FaceFpk
    face = FaceFpk.read(r'...\\real\\142294\\#Win\\face.fpk')
    head = face.model('face_high.fmdl')
    pos = head.all_positions()            # numpy (n, 3)
    head.set_all_positions(pos * 1.01)    # bounding boxes follow
    face.write(r'...\\out\\face.fpk')
"""
from .fpk import Fpk, FpkFile, FpkError
from .fmdl import Fmdl, FmdlError, Mesh
from .obj import export_obj, read_obj, read_obj_positions
from .face import FaceFpk
from .face_diff import FaceDiff, FaceDiffError

__all__ = ['Fpk', 'FpkFile', 'FpkError', 'Fmdl', 'FmdlError', 'Mesh', 'FaceFpk',
           'export_obj', 'read_obj', 'read_obj_positions', 'FaceDiff', 'FaceDiffError']
__version__ = '0.1.0'
