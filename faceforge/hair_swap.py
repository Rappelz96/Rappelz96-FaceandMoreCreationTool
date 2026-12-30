"""Change only the hair of a finished face: the hair model of a donor face is fitted onto the face's own head.

This reuses the transplant of the photo pipeline (`hair.transplant_hair`, `hair.donor_skin_texture`, optional
recolouring from `hairmatch`); nothing about PES formats is new here.  The face itself (shape, skin texture outside
the scalp, eyes) stays; the result is written into a copy, the original and the donor are never changed."""
import os
import shutil
import tempfile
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


KEEP_VARIATION = hairmatch.KEEP_VARIATION
recolour_exact = hairmatch.recolour_exact       # kept here for the callers and tests of the hair swap


def recoloured_textures(donor_dir, features, target):
    """{stem: recoloured texture} for the donor's hair base textures."""
    out = {}
    for stem in (features or {}).get('hair_textures', []):
        path = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
        if os.path.exists(path):
            out[stem] = hairmatch.recolour_exact(np.asarray(Ftex.read(path).image(), np.float32), target)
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
        moved = hairmatch.recolour_exact(skin, target, median=median)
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


def swap_hair(face_dir, donor_dir, destination, colour=None, keep_beard=False, ref_uv=None, adjust=None,
              beard_colour=None, notes=None, mirror=False, no_band=False,
              beard_part=None):
    """Write a copy of `face_dir` at `destination` whose hair comes from `donor_dir`.

    colour: None keeps the donor's hair colour, otherwise a name of HAIR_COLOURS or (r, g, b).
    keep_beard: also take the donor's beard (default: the donor's beard is left out).
    adjust: brightness / saturation / hue / contrast for the hair textures (hair_studio.tune).
    beard_colour: colour for a kept beard that has textures of its own; otherwise 'beard_colour' goes into notes.
    mirror: take the donor's hair left-right mirrored (hair_mirror).
    no_band: leave the donor's headband out (hair_band).
    beard_part: with keep_beard, take only the 'moustache' or only the 'chin' beard.
    Returns the destination path.  Raises HairSwapError (or hair.HairError for an unusable donor)."""
    face_dir, donor_dir, destination = str(face_dir), str(donor_dir), Path(destination)
    if no_band:
        from .hair_band import without_band
        with tempfile.TemporaryDirectory(prefix='faceforge-band-') as scratch:
            return swap_hair(face_dir, without_band(donor_dir, scratch), destination, colour, keep_beard, ref_uv,
                             adjust, beard_colour, notes, mirror, beard_part=beard_part)
    if mirror:
        from .hair_mirror import mirrored_donor
        with tempfile.TemporaryDirectory(prefix='faceforge-mirror-') as scratch:
            return swap_hair(face_dir, mirrored_donor(donor_dir, scratch), destination, colour, keep_beard, ref_uv,
                             adjust, beard_colour, notes, beard_part=beard_part)
    check_destination(face_dir, destination)
    for folder in (face_dir, donor_dir):
        if not os.path.isfile(os.path.join(folder, '#Win', 'face.fpk')):
            raise HairSwapError(f'no face.fpk in {folder}')
    pid = os.path.basename(os.path.normpath(face_dir))
    head = Head(face_dir)
    ref_uv = ref_uv or hairmatch.reference_uvs(face_dir)
    info = {}
    hair.transplant_hair(head, donor_dir, debug=info, ref_uv=ref_uv, no_beard=not keep_beard, connected_beard=True,
                         beard_part=beard_part)
    # skin: the face's own texture with the donor's scalp colours and hairline alpha
    skin = hair.donor_skin_texture(donor_dir, face_dir, head.face.model(hair.HAIR_MODEL), ref_uv,
                                   behind=head.face.model(hair.FACE_MODEL) if info.get('shaped_scalp') else None)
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
    if adjust:
        from .hair_studio import tune
        features = hairmatch.donor_features(donor_dir, ref_uv) or {}
        for stem in features.get('hair_textures', []):
            path = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
            if stem in hair_tex or os.path.exists(path):
                current = hair_tex[stem] if stem in hair_tex else np.asarray(Ftex.read(path).image(), np.float32)
                hair_tex[stem] = tune(current, adjust)
    if keep_beard and target_colour(beard_colour) is not None:
        features = hairmatch.donor_features(donor_dir, ref_uv)
        try:
            hair_tex.update(hairmatch.recoloured_beard_textures(donor_dir, features, target_colour(beard_colour)))
        except hairmatch.HairMatchError:
            if notes is not None:
                notes.append('beard_colour')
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
