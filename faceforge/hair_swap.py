"""Change only the hair of a finished face: the hair model of a donor face is fitted onto the face's own head.

This reuses the transplant of the photo pipeline (`hair.transplant_hair`, `hair.donor_skin_texture`, optional
recolouring from `hairmatch`); nothing about PES formats is new here.  The face itself (shape, skin texture outside
the scalp, eyes) stays; the result is written into a copy, the original and the donor are never changed."""
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from . import hair, hairmatch, skin_color
from .head import Head
from pesfmt.ftex import Ftex

SKIN_TEXTURE = 'face_bsm_alp'


class HairSwapError(RuntimeError):
    pass


def check_destination(face_dir, destination):
    """The copy must be a new or empty folder that is neither the face nor inside it."""
    face_dir, destination = Path(face_dir).resolve(), Path(destination).resolve()
    if destination == face_dir or face_dir in destination.parents:
        raise HairSwapError('destination is the face folder or inside it')
    if destination.exists() and any(destination.iterdir()):
        raise HairSwapError('destination is not empty')


def target_colour(colour):
    """Hair colour name from `hairmatch.HAIR_COLOURS` or an (r, g, b) tuple -> numpy RGB, None = keep donor colour."""
    if colour is None:
        return None
    return np.asarray(hairmatch.HAIR_COLOURS.get(colour, colour), np.float64)


KEEP_VARIATION = 0.6   # how much of the texture's own colour variation (strands, shading) around its median stays


def recolour_exact(tex, target, keep=KEEP_VARIATION, median=None):
    """Recolour a hair texture (float RGBA array) so that its typical colour (the median over the opaque pixels)
    becomes `target` (RGB 0..255).

    Unlike `hairmatch.recolour` this measures the typical colour in the texture itself (not an estimate from the
    render) and moves the chroma fully to the target's, so black does not keep the donor's brown cast and dark brown
    is not left lighter than asked.  Lightness follows a monotonic curve that keeps black and white;
    the colour variation around the median is kept by `keep`.  `median` overrides the measured typical colour.
    Alpha is copied as it is."""
    out = np.array(tex, np.float32, copy=True)
    pixels = out[..., :3]
    opaque = out[..., 3] > 128 if out.shape[-1] == 4 else np.ones(out.shape[:2], bool)
    if opaque.sum() < 64:
        opaque = np.ones(out.shape[:2], bool)
    if median is None:
        median = np.median(pixels[opaque], axis=0)
    lc, lt = hairmatch.lab(median), hairmatch.lab(np.asarray(target, np.float64))
    mid, goal = np.clip(lc[0] / 100, 0.01, 0.99), np.clip(lt[0] / 100, 0.01, 0.99)
    gamma = np.log(goal) / np.log(mid)
    for row in range(0, len(out), 128):
        part = pixels[row:row + 128]
        colour = hairmatch.lab(part)
        lightness = np.clip(colour[..., 0] / 100, 0, 1) ** gamma
        colour[..., 0] = 100 * lightness
        colour[..., 1] = lt[1] + (colour[..., 1] - lc[1]) * keep
        colour[..., 2] = lt[2] + (colour[..., 2] - lc[2]) * keep
        part[:] = hairmatch.lab_to_rgb(colour)
    return out


def recoloured_textures(donor_dir, features, target):
    """{stem: recoloured texture} for the donor's hair base textures."""
    out = {}
    for stem in (features or {}).get('hair_textures', []):
        path = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
        if os.path.exists(path):
            out[stem] = recolour_exact(np.asarray(Ftex.read(path).image(), np.float32), target)
    return out


def hair_median(donor_dir, features):
    """Typical colour (median RGB over the opaque pixels) of the donor's first hair base texture, or None."""
    for stem in (features or {}).get('hair_textures', []):
        path = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
        if os.path.exists(path):
            tex = np.asarray(Ftex.read(path).image(), np.float32)
            opaque = tex[..., 3] > 128
            return np.median(tex[..., :3][opaque if opaque.sum() >= 64 else slice(None)], axis=0)
    return None


def recolour_scalp_hair(skin, face_dir, donor_dir, ref_uv, median, target):
    """The donor's hair also sits on the scalp part of the skin texture (stubble, hairline).  Those pixels that
    came from the donor and are not skin-coloured get the same recolouring as the hair texture."""
    try:
        import cv2
        own, donor = _texture(face_dir), _texture(donor_dir)
        if donor.shape != own.shape:
            donor = cv2.resize(donor, (own.shape[1], own.shape[0]), interpolation=cv2.INTER_AREA)
        donor_median = skin_color.measure(donor, skin_color.seed_weights(skin_color.WORK, ref_uv))
        changed = np.clip(np.abs(skin[..., :3] - own[..., :3]).max(-1) / 20.0, 0.0, 1.0)
        changed = cv2.GaussianBlur(changed.astype(np.float32), (0, 0), 2.0)
        skin_like = np.clip(skin_color.skin_weights(skin, ref_uv, 0.0, donor_median) * 1.0, 0.0, 1.0)
        weight = (changed * (1.0 - skin_like))[..., None]
        moved = recolour_exact(skin, target, median=median)
        return skin * (1.0 - weight) + moved * weight
    except Exception:  # noqa: BLE001 (a failed recolour of the scalp must not fail the swap)
        return skin


def _texture(folder):
    return np.asarray(Ftex.read(os.path.join(folder, 'sourceimages', '#windx11', SKIN_TEXTURE + '.ftex')).image(), np.float32)


def match_scalp_tone(skin, face_dir, donor_dir, ref_uv):
    """The donor's scalp skin is blended into the face's texture; when the donor's skin is paler or darker than ours
    that shows as a patch.  Shift the skin-coloured pixels that came from the donor by the difference of the two
    typical skin tones (hair-coloured stubble keeps its colour).  Returns the texture unchanged if anything fails."""
    try:
        import cv2
        own, donor = _texture(face_dir), _texture(donor_dir)
        if donor.shape != own.shape:
            donor = cv2.resize(donor, (own.shape[1], own.shape[0]), interpolation=cv2.INTER_AREA)
        seed = skin_color.seed_weights(skin_color.WORK, ref_uv)
        delta = skin_color.measure(own, seed) - skin_color.measure(donor, seed)
        changed = np.clip(np.abs(skin[..., :3] - own[..., :3]).max(-1) / 20.0, 0.0, 1.0)
        changed = cv2.GaussianBlur(changed.astype(np.float32), (0, 0), 2.0)
        donor_median = skin_color.measure(donor, seed)
        weights = skin_color.skin_weights(skin, ref_uv, 0.3, donor_median) * changed
        return skin_color.retone(np.clip(skin + 0.5, 0, 255).astype(np.uint8), weights, delta).astype(np.float32)
    except Exception:  # noqa: BLE001 (a failed tone match must not fail the swap)
        return skin


def swap_hair(face_dir, donor_dir, destination, colour=None, keep_beard=False, ref_uv=None):
    """Write a copy of `face_dir` at `destination` whose hair comes from `donor_dir`.

    colour: None keeps the donor's hair colour, otherwise a name of HAIR_COLOURS or (r, g, b).
    keep_beard: also take the donor's beard (default: the donor's beard is left out).
    Returns the destination path.  Raises HairSwapError (or hair.HairError for an unusable donor)."""
    face_dir, donor_dir, destination = str(face_dir), str(donor_dir), Path(destination)
    check_destination(face_dir, destination)
    for folder in (face_dir, donor_dir):
        if not os.path.isfile(os.path.join(folder, '#Win', 'face.fpk')):
            raise HairSwapError(f'no face.fpk in {folder}')
    pid = os.path.basename(os.path.normpath(face_dir))
    head = Head(face_dir)
    ref_uv = ref_uv or hairmatch.reference_uvs(face_dir)
    hair.transplant_hair(head, donor_dir, ref_uv=ref_uv, no_beard=not keep_beard)
    # skin: the face's own texture with the donor's scalp colours and hairline alpha
    skin = hair.donor_skin_texture(donor_dir, face_dir, head.face.model(hair.HAIR_MODEL), ref_uv)
    skin = match_scalp_tone(skin, face_dir, donor_dir, ref_uv)
    hair_tex = {}
    target = target_colour(colour)
    if target is not None:
        features = hairmatch.donor_features(donor_dir, ref_uv)
        if features:
            hair_tex = recoloured_textures(donor_dir, features, target)
            median = hair_median(donor_dir, features)
            if median is not None:
                skin = recolour_scalp_hair(skin, face_dir, donor_dir, ref_uv, median, target)
    face = head.face
    face.set_face_id(pid)
    work = destination.parent / (destination.name + '.partial')
    shutil.rmtree(work, ignore_errors=True)
    try:
        (work / '#Win').mkdir(parents=True)
        tdir = work / 'sourceimages' / '#windx11'
        tdir.mkdir(parents=True)
        face.write(str(work / '#Win' / 'face.fpk'))
        fpkd = Path(face_dir) / '#Win' / 'face.fpkd'
        if fpkd.is_file():
            shutil.copy2(fpkd, work / '#Win' / 'face.fpkd')
        needed = sorted({os.path.splitext(os.path.basename(p))[0] for paths in face.texture_paths().values()
                         for p in paths if '/face/real/%s/' % pid in p} | {'eye_occlusion_alp'})
        for stem in needed:
            source = head.texture_path(stem)
            if not os.path.exists(source):
                continue
            target_file = tdir / (stem + '.ftex')
            if stem == SKIN_TEXTURE:
                Ftex.read(source).write_with(Image.fromarray(np.clip(skin + 0.5, 0, 255).astype(np.uint8), 'RGBA'),
                                             str(target_file))
            elif stem in hair_tex:
                Ftex.read(source).write_with(Image.fromarray(np.clip(hair_tex[stem] + 0.5, 0, 255).astype(np.uint8), 'RGBA'),
                                             str(target_file))
            else:
                shutil.copy2(source, target_file)
        # the result must read back before it replaces anything
        from pesfmt import FaceFpk
        FaceFpk.read(str(work / '#Win' / 'face.fpk'))
        if destination.exists():
            destination.rmdir()
        work.rename(destination)
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return destination
