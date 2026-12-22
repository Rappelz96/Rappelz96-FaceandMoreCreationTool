"""A face folder (<id>\\#Win\\face.fpk + sourceimages\\#windx11\\*.ftex) as
renderable geometry: positions, normals, UVs, triangles and textures."""
import os

import numpy as np

from pesfmt import FaceFpk
from pesfmt.ftex import Ftex

from . import gpu_raster
from .raster import rasterize, interpolate, sample

SKIP_MATERIALS = ('eyelash', 'occlusion', 'head_shell', 'collar_ao')   # collar_ao: shadow on the shirt


class Part:
    def __init__(self, model, mesh, name, material, texture, pos, nrm, uv, faces, alpha_test):
        self.model, self.mesh, self.name, self.material = model, mesh, name, material
        self.texture = texture            # base texture file stem, e.g. 'face_bsm_alp'
        self.pos, self.nrm, self.uv, self.faces = pos, nrm, uv, faces
        self.alpha_test = alpha_test


class Head:
    def __init__(self, face_dir, face=None):
        self.dir = face_dir
        self.face = face if face is not None else FaceFpk.read(os.path.join(face_dir, '#Win', 'face.fpk'))
        self._tex = {}
        self.texture_dirs = {}      # stem -> other face folder holding that texture (hair donor)
        self.refresh()

    def refresh(self):
        """Rebuild the render parts from the models (after changing vertices)."""
        self.parts = []
        for mname in self.face.model_names():
            m = self.face.model(mname)
            names = m.mesh_names()
            for i, mesh in enumerate(m.meshes):
                mat = m.material_of(i)
                if any(s in mat['name'].lower() for s in SKIP_MATERIALS) or 'uv0' not in mesh.vertices:
                    continue
                base = next((t for k, t in mat['textures'].items() if k.startswith('Base_Tex')), '')
                stem = os.path.splitext(os.path.basename(base))[0]
                n = mesh.normals().astype(np.float64)
                n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
                self.parts.append(Part(mname, i, names[i], mat['name'], stem,
                                       mesh.positions().astype(np.float64), n,
                                       mesh.uvs(0).astype(np.float64),
                                       mesh.triangles.astype(np.int64),
                                       'hair' in mat['name'].lower()))

    # ---------------------------------------------------------------- textures
    def texture_path(self, stem):
        return os.path.join(self.texture_dirs.get(stem, self.dir), 'sourceimages', '#windx11', stem + '.ftex')

    def texture(self, stem):
        """float32 (H, W, 4) in 0..255, or None when the file is not in the folder."""
        if stem not in self._tex:
            p = self.texture_path(stem)
            self._tex[stem] = np.asarray(Ftex.read(p).image(), np.float32) if os.path.exists(p) else None
        return self._tex[stem]

    def skin_parts(self, stem='face_bsm_alp'):
        return [p for p in self.parts if p.texture == stem]

    # ---------------------------------------------------------------- stacking
    def stacked(self, parts=None):
        """All parts in one mesh: pos, nrm, uv, faces, part index per triangle."""
        parts = self.parts if parts is None else parts
        pos, nrm, uv, faces, owner = [], [], [], [], []
        off = 0
        for k, p in enumerate(parts):
            pos.append(p.pos); nrm.append(p.nrm); uv.append(p.uv)
            faces.append(p.faces + off); owner.append(np.full(len(p.faces), k))
            off += len(p.pos)
        return (np.concatenate(pos), np.concatenate(nrm), np.concatenate(uv),
                np.concatenate(faces), np.concatenate(owner))

    # ---------------------------------------------------------------- rendering
    def render(self, size=768, rotation=None, frame=None, background=(128, 128, 128), textures=None,
               hair_layers=0, light_dir=None, rasterizer=rasterize):
        """Orthographic textured view looking along -Z (front), Y up.
        frame: (centre xy, metres per pixel) or None to fit the skin parts.
        textures: {stem: float (H,W,4) array} used instead of the files.
        hair_layers: >0 blends that many hair layers with their alpha (for looking at;
        tri_id etc. still describe the nearest surface).
        Returns dict(image uint8 (H,W,3), tri_id, bary, pos, faces, owner, frame, rotation)."""
        R = np.eye(3) if rotation is None else np.asarray(rotation)
        pos, nrm, uv, faces, owner = self.stacked()
        P = pos @ R.T
        if frame is None:
            sk = np.concatenate([p.pos for p in self.skin_parts()]) @ R.T
            # Keep face scale based on skin, but include hair geometry in the
            # framing so tall styles are not clipped in previews or suggestions.
            lo, hi = sk.min(0), sk.max(0)
            all_lo, all_hi = P.min(0), P.max(0)
            chin = lo[1]
            top = max(hi[1], all_hi[1])
            span_y = max(top - chin, 1e-4)
            span_x = max(hi[0] - lo[0], all_hi[0] - all_lo[0])
            scale_span = max(span_y, span_x * size / size)
            centre = np.array([(lo[0] + hi[0]) / 2, (top + chin) / 2])
            mpp = scale_span * 1.12 / size
            frame = (centre, mpp)
        centre, mpp = frame
        xy = np.stack([(P[:, 0] - centre[0]) / mpp + size / 2,
                       size / 2 - (P[:, 1] - centre[1]) / mpp], 1)
        tri_id, bary, _ = rasterizer(xy[faces], size, size, depth=-P[faces][:, :, 2])
        img = np.empty((size, size, 3), np.float32)
        img[:] = background
        pix_uv = interpolate(uv, faces, tri_id, bary)
        towner = np.where(tri_id >= 0, owner[np.maximum(tri_id, 0)], -1)
        for k, p in enumerate(self.parts):
            sel = towner == k
            if not sel.any():
                continue
            tex = (textures or {}).get(p.texture)
            if tex is None:
                tex = self.texture(p.texture)
            if tex is None:
                img[sel] = (170, 150, 140)
                continue
            th, tw = tex.shape[:2]
            whole = gpu_raster.texture_lookup(tex, pix_uv)             # the graphics card colours every pixel at once
            if whole is not None:
                c = whole[sel]
            else:
                c = sample(tex, np.stack([pix_uv[sel][:, 0] * tw, pix_uv[sel][:, 1] * th], -1))
            if p.alpha_test:
                keep = c[:, 3] > 127
                idx = np.argwhere(sel)[keep]
                img[idx[:, 0], idx[:, 1]] = c[keep, :3]
            else:
                img[sel] = c[:, :3]
        # simple light so the shape reads
        pix_n = interpolate(nrm @ R.T, faces, tri_id, bary)
        light = self._light(pix_n, light_dir)
        img = np.clip(np.where(tri_id[..., None] >= 0, img * light[..., None], img), 0, 255)
        if hair_layers:
            img = self._blend_hair(img, R, frame, size, textures, hair_layers, light_dir, rasterizer)
        return dict(image=np.clip(img, 0, 255).astype(np.uint8), tri_id=tri_id, bary=bary,
                    pos=pos, faces=faces, owner=owner, frame=frame, rotation=R)

    def front_hair_mask(self, size, frame):
        """Visible front hair coverage without rendering colours or lighting."""
        opaque = [p for p in self.parts if not p.alpha_test]
        hair = [p for p in self.parts if p.alpha_test]
        transmit = np.ones((size, size), np.float32)
        if not opaque or not hair:
            return 1 - transmit
        centre, mpp = frame

        def project(parts):
            pos, _, uv, faces, owner = self.stacked(parts)
            xy = (pos[:, :2] - centre) / mpp * [1, -1] + size / 2
            return xy[faces], -pos[faces, 2], uv, faces, owner

        skin_xy, skin_z, _, _, _ = project(opaque)
        _, _, skin_depth = rasterize(skin_xy, size, size, depth=skin_z)
        xy, depths, uv, faces, owner = project(hair)
        previous = None
        for _ in range(2):
            ids, bary, depth = rasterize(xy, size, size, depth=depths, min_depth=previous)
            hit = (ids >= 0) & (depth < skin_depth)
            if not hit.any():
                break
            pixels = interpolate(uv, faces, ids, bary)
            groups = owner[np.maximum(ids, 0)]
            for index, part in enumerate(hair):
                selected = hit & (groups == index)
                if not selected.any():
                    continue
                tex = self.texture(part.texture)
                if tex is not None:
                    h, w = tex.shape[:2]
                    alpha = sample(tex[..., 3:4], pixels[selected] * [w, h])[:, 0]
                    transmit[selected] *= 1 - np.clip(alpha / 255, 0, 1)
            previous = np.where(hit, depth, np.inf)
        return 1 - transmit

    @staticmethod
    def _light(n, light_dir, two_sided=False):
        """Shading factor for normals n (..., 3): the default soft front light, or
        one floodlight from light_dir plus stadium ambient."""
        if light_dir is None:
            return np.clip(0.55 + 0.45 * (np.abs(n[..., 2]) if two_sided else n[..., 2]), 0, 1)
        ld = np.asarray(light_dir, np.float32)
        ld = ld / np.linalg.norm(ld)
        d = n @ ld
        return np.clip(0.42 + 0.7 * (np.abs(d) if two_sided else np.maximum(d, 0)), 0, 1.1)

    def _blend_hair(self, img, R, frame, size, textures, layers, light_dir=None, rasterizer=rasterize):
        """Look-only: draw the opaque parts, then the hair cards layer by layer
        (depth peeling) with their alpha, front to back."""
        opaque = [k for k, p in enumerate(self.parts) if not p.alpha_test]
        hair = [k for k, p in enumerate(self.parts) if p.alpha_test]
        if not hair:
            return img
        centre, mpp = frame

        def project(ks):
            pos, nrm, uv, faces, owner = self.stacked([self.parts[k] for k in ks])
            P = pos @ R.T
            xy = np.stack([(P[:, 0] - centre[0]) / mpp + size / 2, size / 2 - (P[:, 1] - centre[1]) / mpp], 1)
            return P, nrm @ R.T, uv, faces, owner, xy

        # opaque surface: image and depth
        P, N, uv, faces, owner, xy = project(opaque)
        tid, bary, zo = rasterizer(xy[faces], size, size, depth=-P[faces][:, :, 2])
        base = img.copy()                          # background where nothing opaque is
        if (tid >= 0).any():
            puv = interpolate(uv, faces, tid, bary)
            tow = np.where(tid >= 0, owner[np.maximum(tid, 0)], -1)
            light = self._light(interpolate(N, faces, tid, bary), light_dir)
            for j, k in enumerate(opaque):
                sel = tow == j
                p = self.parts[k]
                tex = (textures or {}).get(p.texture)
                tex = self.texture(p.texture) if tex is None else tex
                if not sel.any():
                    continue
                if tex is None:
                    base[sel] = np.array((170, 150, 140)) * light[sel][:, None]
                    continue
                th, tw = tex.shape[:2]
                c = sample(tex, np.stack([puv[sel][:, 0] * tw, puv[sel][:, 1] * th], -1))
                base[sel] = c[:, :3] * light[sel][:, None]
        # hair layers, front to back
        P, N, uv, faces, owner, xy = project(hair)
        acc = np.zeros_like(img)
        T = np.ones(img.shape[:2], np.float32)
        prev = np.full(img.shape[:2], -np.inf)
        for _ in range(layers):
            tid, bary, z = rasterizer(xy[faces], size, size, depth=-P[faces][:, :, 2], min_depth=prev)
            hit = (tid >= 0) & (z < zo)
            if not hit.any():
                break
            puv = interpolate(uv, faces, tid, bary)
            tow = np.where(hit, owner[np.maximum(tid, 0)], -1)
            light = self._light(interpolate(N, faces, tid, bary), light_dir, two_sided=True)
            for j, k in enumerate(hair):
                sel = tow == j
                if not sel.any():
                    continue
                p = self.parts[k]
                tex = (textures or {}).get(p.texture)
                tex = self.texture(p.texture) if tex is None else tex
                if tex is None:
                    continue
                th, tw = tex.shape[:2]
                c = sample(tex, np.stack([puv[sel][:, 0] * tw, puv[sel][:, 1] * th], -1))
                a = np.clip(c[:, 3] / 255.0, 0, 1)
                acc[sel] += (T[sel] * a)[:, None] * c[:, :3] * light[sel][:, None]
                T[sel] *= 1 - a
            prev = np.where(hit, z, np.inf)        # pixels with no more hair stop peeling
        return acc + T[..., None] * base

