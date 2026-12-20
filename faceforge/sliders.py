"""Local shape controls for FaceForge's touch-up window.

Each value is a smooth displacement around landmarks on the current PES head.
The common field moves skin, lids, hair, bones and normals together. All
distances are millimetres except head roundness, which is a percentage.
"""
import copy

import numpy as np

from .landmarks import LEFT_EYE, RIGHT_EYE
from .phototex import head_landmarks
from .reshape import apply_field

CHEEKS = (50, 280)
SIDES = (234, 454)
CHIN, NOSE, TOP = 152, 1, 10
BROWS = (105, 334)
NOSE_BRIDGE = (6, 197, 195, 5, 4, 1)
MOUTH_CORNERS = (61, 291)


def _smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _centre(points, ids):
    a = points[list(ids)]
    return np.nanmean(a, axis=0)


def slider_field(head, round_pct=0.0, cheeks_mm=0.0, chin_mm=0.0, nose_mm=0.0, ears_mm=0.0,
                 forehead_mm=0.0, jaw_mm=0.0, cheek_depth_mm=0.0, chin_width_mm=0.0,
                 chin_height_mm=0.0, nose_width_mm=0.0, nose_projection_mm=0.0,
                 nose_length_mm=0.0, eye_spacing_mm=0.0, eye_height_mm=0.0,
                 eye_tilt_mm=0.0, brow_height_mm=0.0, mouth_width_mm=0.0,
                 mouth_height_mm=0.0, lip_projection_mm=0.0):
    # Silhouette landmarks can land a few pixels outside the skin triangles.
    P3, _ = head_landmarks(head, skin_snap=18)
    if np.isnan(P3[[CHIN, NOSE, TOP, *SIDES, *BROWS, *CHEEKS], 0]).any():
        # a fringe hides the forehead: look again without the hair
        bare = copy.copy(head)
        bare.parts = [p for p in head.parts if 'hair' not in p.material.lower()]
        P3, _ = head_landmarks(bare, skin_snap=18)

    def pt(i):
        p = P3[i]
        if np.isnan(p[0]):
            raise ValueError('Gesichtspunkt %d nicht auf dem Kopf gefunden' % i)
        return p

    chin, nose, top = pt(CHIN), pt(NOSE), pt(TOP)
    face_h = float(top[1] - chin[1])
    mid_x = float((pt(SIDES[0])[0] + pt(SIDES[1])[0]) / 2)
    brow_y = float(max(pt(BROWS[0])[1], pt(BROWS[1])[1]))
    cheeks = [(pt(CHEEKS[k]) + pt(SIDES[k])) / 2 for k in (0, 1)]
    eyes = [_centre(P3, g) for g in (LEFT_EYE, RIGHT_EYE)]
    mouth = _centre(P3, (61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0,
                         37, 39, 40, 185))
    bridge = _centre(P3, NOSE_BRIDGE)
    skin = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
    skull = skin[skin[:, 1] > brow_y + 0.02]
    centre = np.array([mid_x, skull[:, 1].mean() - 0.02, skull[:, 2].mean()]) if len(skull) else None
    radius = float(np.linalg.norm(skull - centre, axis=1).mean()) if len(skull) else 0.0
    fade_top, fade_bottom = chin[1] - 0.025, chin[1] - 0.06
    ears = []
    for k in (0, 1):
        sp = pt(SIDES[k])
        side = np.sign(sp[0] - mid_x)
        cand = skin[(np.sign(skin[:, 0] - mid_x) == side) & (np.abs(skin[:, 1] - sp[1]) < 0.25 * face_h)
                    & (skin[:, 2] < sp[2] + 0.01)]
        if len(cand):
            far = cand[np.argsort(-np.abs(cand[:, 0] - mid_x))[:max(5, len(cand) // 50)]]
            ears.append((far.mean(0), side, float(np.abs(far[:, 0] - mid_x).mean())))

    def gauss(pts, c, sigma):
        return np.exp(-((pts - c) ** 2).sum(1) / (2 * sigma ** 2))

    def field(pts):
        pts = np.asarray(pts, np.float64)
        d = np.zeros_like(pts)
        if round_pct and centre is not None:
            v = pts - centre
            r = np.linalg.norm(v, axis=1, keepdims=True)
            w = _smooth((pts[:, 1] - brow_y) / 0.035)[:, None]
            d += (radius - r) * (round_pct / 100.0) * w * v / np.maximum(r, 1e-6)
        if cheeks_mm or cheek_depth_mm:
            for c in cheeks:
                g = gauss(pts, c, 0.22 * face_h)
                side = np.sign(c[0] - mid_x)
                same = _smooth((pts[:, 0] - mid_x) * side / (0.15 * face_h))
                d[:, 0] += side * cheeks_mm / 1000.0 * g * same
                d[:, 2] += cheek_depth_mm / 1000.0 * g
        if forehead_mm:
            band = _smooth((pts[:, 1] - brow_y) / (0.10 * face_h)) * (1 - _smooth((pts[:, 1] - top[1]) / 0.035))
            d[:, 0] += np.sign(pts[:, 0] - mid_x) * forehead_mm / 1000.0 * band
        if jaw_mm:
            lower = 1 - _smooth((pts[:, 1] - (chin[1] + 0.34 * face_h)) / (0.16 * face_h))
            side = np.sign(pts[:, 0] - mid_x)
            near = np.exp(-((np.abs(pts[:, 0] - mid_x) - 0.30 * face_h) / (0.14 * face_h)) ** 2)
            d[:, 0] += side * jaw_mm / 1000.0 * lower * near
        if chin_mm or chin_width_mm or chin_height_mm:
            c = chin + np.array([0, 0.06 * face_h, 0])
            g = gauss(pts, c, 0.16 * face_h)
            d[:, 2] += chin_mm / 1000.0 * g
            d[:, 1] += chin_height_mm / 1000.0 * g
            d[:, 0] += np.sign(pts[:, 0] - mid_x) * chin_width_mm / 1000.0 * g
        if nose_mm or nose_width_mm or nose_projection_mm or nose_length_mm:
            g = gauss(pts, bridge, 0.10 * face_h)
            d[:, 1] += nose_mm / 1000.0 * g
            d[:, 2] += nose_projection_mm / 1000.0 * g
            d[:, 0] += np.sign(pts[:, 0] - mid_x) * nose_width_mm / 1000.0 * g
            tip = gauss(pts, nose, 0.065 * face_h)
            d[:, 2] += nose_length_mm / 1000.0 * tip
        if eye_spacing_mm or eye_height_mm or eye_tilt_mm:
            for c in eyes:
                side = np.sign(c[0] - mid_x)
                g = gauss(pts, c, 0.11 * face_h)
                dx = pts[:, 0] - c[0]
                d[:, 0] += side * eye_spacing_mm / 1000.0 * g
                d[:, 1] += eye_height_mm / 1000.0 * g
                d[:, 1] += eye_tilt_mm / 1000.0 * np.clip(dx / (0.065 * face_h), -1, 1) * g
        if brow_height_mm:
            for i in BROWS:
                c = pt(i)
                d[:, 1] += brow_height_mm / 1000.0 * gauss(pts, c, 0.075 * face_h)
        if mouth_width_mm or mouth_height_mm or lip_projection_mm:
            g = gauss(pts, mouth, 0.10 * face_h)
            d[:, 1] += mouth_height_mm / 1000.0 * g
            d[:, 2] += lip_projection_mm / 1000.0 * g
            for i in MOUTH_CORNERS:
                c = pt(i)
                side = np.sign(c[0] - mid_x)
                d[:, 0] += side * mouth_width_mm / 1000.0 * gauss(pts, c, 0.07 * face_h)
        if ears_mm:
            sig = 0.14 * face_h
            for c, side, reach in ears:
                g = gauss(pts, c, sig)
                rim = _smooth((np.abs(pts[:, 0] - mid_x) - (reach - 0.022)) / 0.02)
                d[:, 0] += side * ears_mm / 1000.0 * g * rim
        t = _smooth((pts[:, 1] - fade_bottom) / (fade_top - fade_bottom))
        return d * t[:, None]
    return field


def apply_sliders(head, **values):
    """Change the head in place. Returns True if anything moved."""
    if not any(values.values()):
        return False
    apply_field(head, slider_field(head, **values))
    return True
