"""Read-only native face workspace, using the existing CPU mesh rasterizer."""
from dataclasses import dataclass
from copy import copy
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageDraw
from pesfmt import FaceFpk, Fmdl
from pesfmt.ftex import Ftex
from . import gpu_view
from .head import Head
from .raster import rasterize_view, interpolate


VIEWS = ((0, 0), (180, 0), (-90, 0), (90, 0), (0, 90), (0, -90), (-45, 0), (45, 0))


@dataclass(frozen=True)
class Camera:
    yaw: float = 0
    pitch: float = 0
    zoom: float = 1
    pan_x: float = 0
    pan_y: float = 0

    def rotation(self):
        y, p = map(math.radians, (self.yaw, self.pitch))
        ry = np.array(((math.cos(y), 0, math.sin(y)), (0, 1, 0), (-math.sin(y), 0, math.cos(y))))
        rx = np.array(((1, 0, 0), (0, math.cos(p), -math.sin(p)), (0, math.sin(p), math.cos(p))))
        return rx @ ry


class SingleModel:
    def __init__(self, path):
        self.name = path.name
        self.mesh = Fmdl.read(path)

    def model_names(self):
        return [self.name]

    def model(self, name):
        return self.mesh


class Scene:
    def __init__(self, folder, head=None, texture_overrides=None):
        self.folder = Path(folder)
        if self.folder.is_dir():
            self.file = self.folder / '#Win/face.fpk'
            texture_folder = self.folder
            face = None
        else:
            self.file = self.folder
            texture_folder = next((p.parent for p in self.file.parents if p.name.casefold() == '#win'), self.file.parent)
            suffix = self.file.suffix.casefold()
            if suffix == '.fmdl':
                face = SingleModel(self.file)
            elif suffix == '.fpk':
                face = FaceFpk.read(self.file)
            else:
                raise ValueError(f'FPK / FMDL: {self.file.suffix}')
        self.head = head if head is not None else Head(str(texture_folder), face=face)
        self.head._tex.update(texture_overrides or {})
        if not self.head.parts:
            raise ValueError('FMDL: no renderable meshes')
        self.pos, self.nrm, self.uv, self.faces, self.owner = self.head.stacked()
        self.groups = []                 # hair model split into scalp / hair / beard, see load_groups()
        if not len(self.faces) or not all(np.isfinite(a).all() for a in (self.pos, self.nrm, self.uv)) or self.faces.min() < 0 or self.faces.max() >= len(self.pos):
            raise ValueError('FMDL: invalid or empty geometry')
        self.low, self.high = self.pos.min(0), self.pos.max(0)
        self.center = (self.low + self.high) / 2
        self.span = max(float(np.linalg.norm(self.high - self.low)), 1e-5)
        self.realistic_eyes = True        # preview-only eyeballs (faceforge.eyeballs); the face files never get them
        self.iris = (112, 78, 48)
        self.hide_hair = False            # preview only: leave the see-through hair and beard meshes out
        self.textures = {}
        self.errors = {}
        for part in self.head.parts:
            stem = part.texture
            if stem in self.textures or stem in self.errors or not stem:
                continue
            try:
                texture = self.head.texture(stem)
                if texture is None:
                    nearby = self.file.parent / (stem + '.ftex')
                    if not nearby.is_file():
                        raise FileNotFoundError(self.head.texture_path(stem))
                    texture = np.asarray(Ftex.read(nearby).image(), np.float32)
                    self.head._tex[stem] = texture
                self.textures[stem] = texture
            except Exception as error:
                self.errors[stem] = str(error)
        # Prevent repeated failed reads by the renderer.
        for stem in self.errors:
            self.head._tex[stem] = None

    def load_groups(self):
        """Split the hair model into scalp, hair and beard parts (read-only, takes about a second)."""
        from . import hair_parts
        self.groups = hair_parts.split(self.head, hair_parts.reference_uv(self.head))
        return self.groups

    def refresh_groups(self):
        """Point the hair groups at the arrays of their meshes after the meshes were changed."""
        by_mesh = {(p.model, p.mesh): p for p in self.head.parts}
        for group in getattr(self, 'groups', ()):
            base = by_mesh.get((group.model, getattr(group, 'source', -1)))
            if base is not None:
                group.pos, group.nrm = base.pos, base.nrm

    def eyeballs(self):
        """The preview eyeballs (built once, they follow the eye bones of the loaded model)."""
        if getattr(self, '_eyeballs', None) is None:
            from . import eyeballs
            self._eyeballs = eyeballs.parts(self)
        return self._eyeballs

    def part(self, index):
        """A mesh part, or - after the meshes - one of the hair groups."""
        parts = self.head.parts
        return parts[index] if index < len(parts) else getattr(self, 'groups', [])[index - len(parts)]

    def render(self, camera, size, mode, part_index=None, light_dir=None, draft=False):
        """draft: a quick picture while the view moves (without a graphics card: one hair layer)."""
        rotation = camera.rotation()
        center = (self.center @ rotation.T)[:2]
        mpp = self.span / (size * camera.zoom)
        center = center - np.array((camera.pan_x, -camera.pan_y)) * self.span
        if part_index is not None:
            part = self.part(part_index)
            pos, nrm, faces = part.pos, part.nrm, part.faces
        else:
            pos, nrm, faces = self.pos, self.nrm, self.faces
        if getattr(self, 'hide_hair', False) and part_index is None:
            keep = [p for p in self.head.parts if not p.alpha_test]
        else:
            keep = None
        if mode in ('textured', 'material'):
            light = (light_dir or (0.4, 0.6, 1)) if mode == 'material' else None
            head = self.head
            textures = None
            if part_index is not None:
                # The shallow working view shares immutable geometry and cached textures.
                head = copy(head)
                head.parts = [part]
            elif keep:
                head = copy(head)
                head.parts = keep
            if part_index is None and getattr(self, "realistic_eyes", False):
                from . import eyeballs
                balls = self.eyeballs()
                if balls:
                    head = copy(head)
                    head.parts = list(head.parts) + balls
                    textures = {eyeballs.STEM: eyeballs.texture(getattr(self, "iris", eyeballs.IRIS))}
            layers = 2 if any(not p.alpha_test for p in head.parts) else 0
            images = [(textures or {}).get(p.texture) for p in head.parts]
            images = [head.texture(p.texture) if image is None else image for p, image in zip(head.parts, images)]
            drawn = gpu_view.draw_view(head.parts, images, size, rotation, center, mpp, (38, 42, 48), light, layers)
            if drawn is not None:
                return Image.fromarray(drawn)
            if draft:
                layers = min(layers, 1)
            return Image.fromarray(head.render(size, rotation=rotation, frame=(center, mpp), textures=textures,
                                                    background=(38, 42, 48), light_dir=light, hair_layers=layers, rasterizer=rasterize_view)['image'])
        points = pos @ rotation.T
        xy = (points[:, :2] - center) / mpp * [1, -1] + size / 2
        ids, bary, _ = rasterize_view(xy[faces], size, size, depth=-points[faces, 2])
        normals = interpolate(nrm @ rotation.T, faces, ids, bary)
        shade = np.clip(0.35 + 0.65 * abs(normals[..., 2]), 0, 1)
        image = np.full((size, size, 3), (38, 42, 48), dtype=np.uint8)
        mask = ids >= 0
        if mode == 'wireframe':
            mask &= bary.min(axis=2) < 0.075
        image[mask] = (shade[mask, None] * np.array([185, 204, 220])).astype(np.uint8)
        return Image.fromarray(image)

    def uv_preview(self, part_index, size=240):
        """Draw UV0 edges in the native texture's [0, 1] coordinate tile."""
        part = self.part(part_index)
        texture = self.textures.get(part.texture)
        if texture is None:
            image = Image.new('RGB', (size, size), (38, 42, 48))
        else:
            image = Image.fromarray(texture.astype('uint8'), 'RGBA').convert('RGB')
            image.thumbnail((size, size), Image.Resampling.BILINEAR)
        width, height = image.size
        draw = ImageDraw.Draw(image)
        xy = part.uv * [width - 1, height - 1]
        for triangle in xy[part.faces]:
            # Bound malformed or extreme out-of-tile UVs before handing them to Pillow.
            if np.abs(triangle).max() > 1e6:
                continue
            vertices = [tuple(vertex) for vertex in triangle]
            draw.line(vertices + vertices[:1], fill=(71, 240, 218), width=1)
        return image

    def report(self):
        lines = [f'{self.file.suffix.upper()[1:]} • {self.file.stat().st_size:,} B',
                 f'V: {len(self.pos):,}   △: {len(self.faces):,}',
                 'XYZ: ' + ' × '.join(f'{v:.4f}' for v in self.high - self.low), '']
        for model_name in self.head.face.model_names():
            model = self.head.face.model(model_name)
            lines.append(f'{model_name} · V: {sum(m.vertex_count for m in model.meshes):,} · △: {sum(len(m.triangles) for m in model.meshes):,}')
            for i, mesh in enumerate(model.meshes):
                material = model.material_of(i)
                lines.append(material['name'])
                for slot, path in material['textures'].items():
                    lines.append(f'  {slot}: {path}')
        for part in self.head.parts:
            lines.append(f'{part.model} / {part.name}\n{part.material}\nV: {len(part.pos):,}  △: {len(part.faces):,}')
        for stem, texture in self.textures.items():
            lines.append(f'{stem}.ftex  {texture.shape[1]} × {texture.shape[0]}')
        for stem, error in self.errors.items():
            lines.append(f'⚠ {stem}: {error}')
        return '\n'.join(lines)
