"""Eyes and mouth corrected by hand: saved next to the edited photo, applied when its face points are read.

The file <photo>.points.json holds the picture size, the four points as they were detected there and how far
each was moved (all as shares of width and height).  A detection is only changed when it belongs to that
picture: same size and the detected points where they were before.  Renders of a head are left alone."""
import json
import os

import numpy as np

# the two eyes (outline and iris ring are moved as one) and the two mouth corners, MediaPipe numbering
EYE_A = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
EYE_B = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
IRIS_A, IRIS_B = list(range(473, 478)), list(range(468, 473))
MOUTH_A, MOUTH_B = 61, 291
REACH = 0.09        # how far around a moved point the neighbours follow, as a share of the face width
SAME = 0.04         # how close a detection must be to the stored one, as a share of the face width

_active = None


def sidecar(photo):
    return str(photo) + '.points.json'


def anchors(points):
    """(4, 2) array: middle of eye A, middle of eye B, the two mouth corners."""
    return np.array([points[EYE_A, :2].mean(axis=0), points[EYE_B, :2].mean(axis=0),
                     points[MOUTH_A, :2], points[MOUTH_B, :2]])


def move(points, moves):
    """The face points with the four anchors moved by `moves` (pixels); neighbours follow softly."""
    points = np.array(points, np.float64)
    moves = np.asarray(moves, np.float64)
    width = max(float(np.ptp(points[:, 0])), 1.0)
    weights = np.zeros((len(points), 4))
    for index, (centre, own) in enumerate(zip(anchors(points), (EYE_A + IRIS_A, EYE_B + IRIS_B,
                                                               [MOUTH_A], [MOUTH_B]))):
        distance = np.linalg.norm(points[:, :2] - centre, axis=1)
        weights[:, index] = np.exp(-(distance / (REACH * width)) ** 2)
        own = [i for i in own if i < len(points)]
        weights[own] = 0.0
        weights[own, index] = 1.0
    weights /= np.maximum(weights.sum(axis=1, keepdims=True), 1.0)
    points[:, :2] += weights @ moves
    return points


def save(photo, size, detected, moves):
    """size (w, h); detected and moves as (4, 2) pixel arrays of the saved picture."""
    share = np.array(size, np.float64)
    data = {'size': [int(size[0]), int(size[1])], 'anchors': (np.asarray(detected) / share).tolist(),
            'moves': (np.asarray(moves) / share).tolist()}
    with open(sidecar(photo), 'w', encoding='utf-8') as handle:
        json.dump(data, handle)


def use(photo):
    """Apply the corrections stored for this photo from now on (none stored: nothing is applied)."""
    global _active
    _active = None
    try:
        with open(sidecar(photo), encoding='utf-8') as handle:
            data = json.load(handle)
        size = tuple(int(v) for v in data['size'])
        found, moves = (np.array(data[key], np.float64) for key in ('anchors', 'moves'))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if found.shape != (4, 2) or moves.shape != (4, 2):
        return False
    _active = (size, found, moves)
    return True


def apply(points, width, height):
    """Called by the detector: the corrected points if they belong to the registered photo."""
    if _active is None or _active[0] != (width, height):
        return points
    _size, found, moves = _active
    share = np.array((width, height), np.float64)
    near = SAME * max(float(np.ptp(points[:, 0])), 1.0)
    if np.linalg.norm(anchors(points) - found * share, axis=1).max() > near:
        return points
    return move(points, moves * share)
