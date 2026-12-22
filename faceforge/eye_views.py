"""Read-only 3D views of the eye calibration on the existing CPU renderer.

Markers show the estimated eye centre (bone position plus offset, mapped with
geometry.eye_offset_to_world). They are drawn over the image, the views are
orthographic, and the axis mapping comes from one observed face (see geometry).
"""
import numpy as np
from PIL import ImageDraw

from . import geometry
from .model_viewer import Camera, Scene

ORIGINAL_COLOR = (150, 150, 150)
CURRENT_COLOR = (35, 136, 245)


def eye_bone_world(scene):
    """World centre of each eyeball bone; the measured standard position if the model's value is unusable."""
    out = dict(geometry.FALLBACK_EYE_WORLD)
    names = {'right': 'skf_eye_r', 'left': 'skf_eye_l'}
    for model_name in scene.head.face.model_names():
        model = scene.head.face.model(model_name)
        bone_names = model.bone_names()
        for side, name in names.items():
            if name in bone_names:
                w = model.bones[bone_names.index(name)].world_position[:3]
                if abs(w[0]) > 0.01 and w[1] > 1.3 and np.isfinite(w).all():
                    out[side] = tuple(float(v) for v in w)
    return out


def eye_points(scene, state):
    base = eye_bone_world(scene)
    pts = {}
    for side in ('right', 'left'):
        off = geometry.eye_offset_to_world(getattr(state, side + '_position'))
        pts[side] = np.asarray(base[side]) + off
    return pts


def _project(scene, camera, size, points):
    r = camera.rotation()
    center = (scene.center @ r.T)[:2] - np.array((camera.pan_x, -camera.pan_y)) * scene.span
    mpp = scene.span / (size * camera.zoom)
    p = np.asarray(points) @ r.T
    return (p[:, :2] - center) / mpp * [1, -1] + size / 2


def _focus(scene, camera, point):
    r = camera.rotation()
    c = (scene.center @ r.T)[:2]
    e = (np.asarray(point) @ r.T)[:2]
    return Camera(camera.yaw, camera.pitch, camera.zoom, (c[0] - e[0]) / scene.span, (e[1] - c[1]) / scene.span)


def _mark(image, scene, camera, original, current):
    size = image.size[0]
    draw = ImageDraw.Draw(image)
    radius = max(4, size // 45)
    for side in ('right', 'left'):
        a = _project(scene, camera, size, [original[side]])[0]
        b = _project(scene, camera, size, [current[side]])[0]
        for xy, color in ((a, ORIGINAL_COLOR), (b, CURRENT_COLOR)):
            draw.ellipse((xy[0] - radius, xy[1] - radius, xy[0] + radius, xy[1] + radius), outline=color, width=2)
            draw.line((xy[0] - radius, xy[1], xy[0] + radius, xy[1]), fill=color)
            draw.line((xy[0], xy[1] - radius, xy[0], xy[1] + radius), fill=color)
        if np.hypot(*(a - b)) > 1.5:
            draw.line((*a, *b), fill=(240, 240, 240), width=1)
    return image


VIEW_CAMERAS = {
    'front': Camera(0, 0, 1.0),
    'side': Camera(90, 0, 1.0),
    'angle': Camera(-35, 8, 1.0),
}


def render_views(scene, original_state, state, size=300, eye_zoom=7.0):
    """{'front','side','angle','right','left'} -> PIL images with before (grey) / now (blue) markers."""
    original, current = eye_points(scene, original_state), eye_points(scene, state)
    views = {}
    for key, camera in VIEW_CAMERAS.items():
        views[key] = _mark(scene.render(camera, size, 'textured'), scene, camera, original, current)
    for side in ('right', 'left'):
        cam = _focus(scene, Camera(0, 0, eye_zoom), current[side])
        views[side] = _mark(scene.render(cam, size, 'textured'), scene, cam, original, current)
    return views
