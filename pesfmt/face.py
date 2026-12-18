"""face.fpk as a whole: the package plus its models, decoded on demand."""
import re

from .fmdl import Fmdl
from .fpk import Fpk

TEXTURE_DIR = re.compile(r'/Assets/pes16/model/character/face/real/([^/]+)/sourceimages/')


class FaceFpk:
    def __init__(self, fpk):
        self.fpk = fpk
        self._models = {}

    @classmethod
    def read(cls, path):
        return cls(Fpk.read(path))

    @classmethod
    def from_bytes(cls, data):
        return cls(Fpk.from_bytes(data))

    def model_names(self):
        return [n for n in self.fpk.names() if n.endswith('.fmdl')]

    def model(self, name):
        """The decoded Fmdl (cached; changes are written back by to_bytes)."""
        if name not in self._models:
            self._models[name] = Fmdl.from_bytes(self.fpk.get(name))
        return self._models[name]

    def to_bytes(self):
        for name, m in self._models.items():
            self.fpk.set(name, m.to_bytes())
        return self.fpk.to_bytes()

    def write(self, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes())

    def texture_paths(self):
        """{model name: [texture path, ...]}"""
        return {n: self.model(n).texture_paths() for n in self.model_names()}

    def face_ids(self):
        """Player ids named in the texture folders of all models."""
        ids = set()
        for paths in self.texture_paths().values():
            for p in paths:
                m = TEXTURE_DIR.match(p)
                if m:
                    ids.add(m.group(1))
        return ids

    def set_face_id(self, new_id):
        """Point all face/real/<id>/ texture folders at another id."""
        for n in self.model_names():
            m = self.model(n)
            m.strings = [TEXTURE_DIR.sub('/Assets/pes16/model/character/face/real/%s/sourceimages/' % new_id, s)
                         for s in m.strings]
