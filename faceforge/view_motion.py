"""Camera moves of the 3D workspace: smooth flights between views and "zoom to face".  No window code."""
from dataclasses import replace

import numpy as np

from . import camera_panel

GLIDE_SECONDS = 0.22

# listed with the other keys on the camera tab (these two are bound by the workspace itself)
camera_panel.FIXED = (('F', 'view_large'), ('G', 'view_face'), *camera_panel.FIXED)


def between(start, end, share):
    """The camera `share` (0..1) of the way: eased, turning the short way round."""
    s = min(1.0, max(0.0, share))
    s = s * s * (3 - 2 * s)
    if s >= 1.0:
        return end
    turn = (end.yaw - start.yaw + 180) % 360 - 180

    def mix(a, b):
        return a + (b - a) * s
    return replace(end, yaw=(start.yaw + turn * s) % 360, pitch=mix(start.pitch, end.pitch),
                   zoom=mix(start.zoom, end.zoom), pan_x=mix(start.pan_x, end.pan_x), pan_y=mix(start.pan_y, end.pan_y))


def face_camera(scene, camera):
    """The same viewing direction, framed on the face (the upper part of the face model); None without one."""
    parts = [p.pos for p in scene.head.parts if str(p.model).lower().startswith('face') and len(p.pos)]
    if not parts:
        return None
    points = np.concatenate(parts)
    low, high = points[:, 1].min(), points[:, 1].max()
    points = points[points[:, 1] >= low + 0.45 * (high - low)]      # leave out neck and chest
    rotation = camera.rotation()
    turned = points @ rotation.T
    middle = (turned.min(axis=0) + turned.max(axis=0)) / 2
    size = max(float(np.ptp(turned[:, 0])), float(np.ptp(turned[:, 1])), 1e-6)
    centre = scene.center @ rotation.T
    zoom = max(.2, min(8.0, 0.66 * scene.span / size))
    return replace(camera, zoom=zoom, pan_x=float((centre[0] - middle[0]) / scene.span),
                   pan_y=float((middle[1] - centre[1]) / scene.span))
