"""Side photos: skin the front photo does not show (cheeks towards the ear,
temples, the side of the jaw) taken from a photo with the head turned.

The front photo covers only about a fifth of the skin texture; the rest is
filled with its skin tone.  A three-quarter view (about 20 to 65 degrees)
shows one cheek up to the ear.  Its landmarks are fitted to the head's in 3D
(similarity transform, then a smooth residual warp), only with landmarks on
the side facing the camera, because MediaPipe guesses the hidden side.  Then
every texel of the skin is looked up in the photo where

* the surface faces the camera and is not hidden (depth buffer),
* the segmenter says face skin (no hair, ear, shirt or background),
* the front photo did not already put its own pixels.

The side photo is brought to the front photo's tone (gain per channel in
linear light over the part both show, else over the side's whole skin), and
its edges are blended softly.  The UV layout is mirror-symmetric (u -> 1-u),
so one side photo can also fill the other side, at somewhat lower weight.
"""
import numpy as np
from PIL import Image, ImageFilter

from .landmarks import detect_any, yaw_degrees, LEFT_EYE, RIGHT_EYE, LIPS_INNER, IRIS
from .phototex import (head_landmarks, face_parts, umeyama, rbf_fit, rbf_eval, smoothstep, polygon_mask,
                       PhotoTextureError, SKIN_TEXTURE, SKIN_MATERIALS)
from .raster import rasterize, interpolate, sample

YAW_MIN, YAW_MAX = 18.0, 68.0
LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]


class SidePhotoError(PhotoTextureError):
    pass


def _lin(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def _srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin > 0.0031308, 1.055 * lin ** (1 / 2.4) - 0.055, 12.92 * lin) * 255.0


def check(photo):
    """(landmarks, yaw) of a side photo, or raises SidePhotoError with a reason."""
    L = detect_any(photo)
    if L is None:
        raise SidePhotoError('kein Gesicht gefunden (ganz von der Seite? dann geht es noch nicht)')
    yaw = yaw_degrees(L)
    if abs(yaw) < YAW_MIN:
        raise SidePhotoError('Kopf nur %.0f° gedreht: das ist ein Frontfoto' % abs(yaw))
    if abs(yaw) > YAW_MAX:
        raise SidePhotoError('Kopf %.0f° gedreht: zu sehr von der Seite (bis %.0f° geht)' % (abs(yaw), YAW_MAX))
    return L, yaw


def side_texture(head, photo, tex, front_weight, mirror=True, lam=0.05, debug=None, ref_uv=None):
    """tex: PIL RGBA (the texture after the front photo).  front_weight: PIL L
    or float array, where the front photo's own pixels are.  Returns the new
    texture (PIL RGBA)."""
    from .hairmatch import _segment, FACE_CLASS
    photo = np.asarray(photo.convert('RGB') if isinstance(photo, Image.Image) else photo, np.uint8)[..., :3]
    ph, pw = photo.shape[:2]
    L, yaw = check(photo)
    base = np.asarray(tex, np.float32)
    th, tw = base.shape[:2]
    fw = np.asarray(front_weight, np.float32)
    fw = fw / 255.0 if fw.max() > 1.5 else fw
    if fw.shape != (th, tw):
        fw = np.asarray(Image.fromarray((fw * 255).astype(np.uint8)).resize((tw, th), Image.BILINEAR),
                        np.float32) / 255.0

    P3, _ = head_landmarks(head)
    use = ~np.isnan(P3[:, 0])
    use[IRIS] = False
    use[LIPS_INNER] = False
    Q = np.stack([L[:, 0], -L[:, 1], -L[:, 2]], 1)
    s, R, t = umeyama(P3[use], Q[use])
    # only landmarks on the side that faces the camera: MediaPipe guesses the
    # hidden side, which would pull the fit
    pos, nrm, uv, faces, owner = head.stacked([p for p in head.parts
                                               if p.texture == SKIN_TEXTURE and p.material in SKIN_MATERIALS])
    for _ in range(2):
        idx = np.nonzero(use)[0]
        near = np.argmin(((pos[None, :, :] - P3[idx][:, None, :]) ** 2).sum(-1), 1)
        facing_lm = (nrm[near] @ R.T)[:, 2]
        sel = np.zeros(len(L), bool)
        sel[idx[facing_lm > 0.15]] = True
        if sel.sum() < 60:
            raise SidePhotoError('zu wenige sichtbare Gesichtspunkte (%d)' % sel.sum())
        s, R, t = umeyama(P3[sel], Q[sel])

    def rigid(v):
        w = s * v @ R.T + t
        return np.stack([w[:, 0], -w[:, 1]], 1), w[:, 2]
    proj, _ = rigid(P3[sel])
    resid = L[sel, :2] - proj
    warp = rbf_fit(P3[sel], resid, lam)
    err_rigid = float(np.linalg.norm(resid, axis=1).mean())

    vxy, vdepth = rigid(pos)
    vxy = vxy + rbf_eval(warp, pos)
    facing = (nrm @ R.T)[:, 2]
    apos, _, _, afaces, _ = head.stacked([head.parts[k] for k in face_parts(head)])
    axy, adepth = rigid(apos)
    _, _, zbuf = rasterize(axy[afaces], pw, ph, depth=-adepth[afaces])

    tri_id, bary, _ = rasterize(np.stack([uv[:, 0] * tw, uv[:, 1] * th], 1)[faces], tw, th)
    covered = tri_id >= 0
    t_xy = interpolate(vxy, faces, tri_id, bary)
    t_rxy = interpolate(rigid(pos)[0], faces, tri_id, bary)
    t_depth = interpolate(vdepth[:, None], faces, tri_id, bary)[..., 0]
    t_face = interpolate(facing[:, None], faces, tri_id, bary)[..., 0]
    zb = sample(np.where(np.isfinite(zbuf), -zbuf, -1e9)[..., None], t_rxy)[..., 0]
    vis = smoothstep(-0.006 * s, -0.002 * s, t_depth - zb)
    w_face = smoothstep(0.25, 0.6, t_face)

    seg = _segment(photo)
    skin = (seg == FACE_CLASS).astype(np.float32)
    skin = np.asarray(Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))
                      .filter(ImageFilter.GaussianBlur(max(1.0, pw / 400))), np.float32) / 255.0
    # eyes and mouth come from the front photo
    keep = np.zeros((ph, pw), np.float32)
    for grp, g in ((LEFT_EYE, 0.9), (RIGHT_EYE, 0.9), (LIPS_OUTER, 0.35)):
        keep = np.maximum(keep, polygon_mask((ph, pw), L[grp, :2], grow=g, blur=0.01 * pw))
    w_photo = sample((skin * (1 - keep))[..., None], t_xy)[..., 0]
    inside = (t_xy[..., 0] > 0) & (t_xy[..., 0] < pw) & (t_xy[..., 1] > 0) & (t_xy[..., 1] < ph)
    w = np.where(covered & inside, vis * w_face * w_photo, 0).astype(np.float32)
    # only cheek, temple and the side of the jaw: not the ears (often lit
    # differently, and the head's ear shape differs) and not the neck
    if ref_uv is not None:
        uu = (np.arange(tw)[None, :] + 0.5) / tw
        vv = (np.arange(th)[:, None] + 0.5) / th
        ur, ul = ref_uv['right'][0], ref_uv['left'][0]
        lateral = np.minimum(smoothstep(ur - 0.05, ur + 0.01, uu), smoothstep(ul + 0.05, ul - 0.01, uu))
        above_neck = smoothstep(ref_uv['chin'][1] + 0.01, ref_uv['chin'][1] - 0.09, vv)
        w = w * lateral * above_neck
    w = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(2, tw // 256))),
                   np.float32) / 255
    col = sample(photo.astype(np.float32), t_xy)

    # tone: as the front photo where both show the skin, else as the texture there
    both = (w > 0.6) & (fw > 0.6)
    ref = both if both.sum() > 300 else (w > 0.6)
    if ref.sum() < 300:
        raise SidePhotoError('das Seitenfoto zeigt zu wenig Haut')
    gain = np.clip(_lin(base[..., :3][ref]).mean(0) / np.maximum(_lin(col[ref]).mean(0), 1e-4), 0.4, 2.5)
    col = _srgb(_lin(col) * gain)
    # broad light: side photos are often lit from another direction; bring the
    # low frequencies to the texture's, keep the photo's detail
    def low(a, r):
        return np.stack([np.asarray(Image.fromarray(np.clip(a[..., c], 0, 255).astype(np.uint8))
                                    .filter(ImageFilter.GaussianBlur(r)), np.float32) for c in range(3)], -1)
    r = max(6, tw // 32)
    wm = (w > 0.3).astype(np.float32)
    lw = np.maximum(low(np.dstack([wm] * 3) * 255, r)[..., :1] / 255, 1e-3)
    shade = np.clip((low(base[..., :3] * wm[..., None], r) / lw + 4) / (low(col * wm[..., None], r) / lw + 4), 0.6, 1.6)
    col = np.clip(col * shade, 0, 255)

    # where the front photo has its own pixels it stays
    w_new = 0.9 * w * (1 - smoothstep(0.2, 0.7, fw))
    if mirror:
        wm_ = w_new[:, ::-1] * 0.85
        cm = col[:, ::-1]
        both_side = w_new + wm_ * (1 - w_new)
        mix = np.where(both_side[..., None] > 1e-4,
                       (col * w_new[..., None] + cm * (wm_ * (1 - w_new))[..., None]) / np.maximum(both_side, 1e-4)[..., None],
                       col)
        w_tot = np.minimum(both_side, 1) * (1 - smoothstep(0.2, 0.7, fw))
        col, w_new = mix, w_tot * covered
    out = base.copy()
    out[..., :3] = base[..., :3] * (1 - w_new[..., None]) + col * w_new[..., None]
    if debug is not None:
        debug.update(yaw=yaw, side_error_px=err_rigid, side_landmarks=int(sel.sum()),
                     side_coverage=float((w_new > 0.5).sum() / max(1, covered.sum())),
                     side_weight=Image.fromarray((np.clip(w_new, 0, 1) * 255).astype(np.uint8)))
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), 'RGBA')
