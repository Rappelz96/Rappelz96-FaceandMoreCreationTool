"""Own head-shape model (PCA) built locally from the face meshes in the user's own face libraries.

Nothing here is downloaded or shipped: `build()` reads the skin mesh of many installed faces (read-only),
brings their vertices into one order through the shared UV layout and keeps the mean shape plus the
main directions in which real heads differ.  `fit()` then asks for the head that best meets a set of
target points while staying inside what real heads do (ridge on the coefficients)."""
import os

import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'shape_model.npz')
FACE_PART = 'MESH_face_high_2'


def uv_key(uv):
    return np.round(np.asarray(uv, np.float64) * 1e5).astype(np.int64)


def face_part(head):
    """The main skin part (largest 'fox_skin_mat' part, normally MESH_face_high_2), or None."""
    parts = [p for p in head.parts if p.material == 'fox_skin_mat']
    best = max(parts, key=lambda p: len(p.pos), default=None)
    return best if best is not None and len(best.pos) > 1500 else None


def reorder(part, ref_uv, tolerance=2e-4, minimum=0.995):
    """Index array: reference vertex i -> vertex of `part` with the same UV (seam splits differ a little between
    faces, so the nearest UV is taken); None when the layouts do not belong together."""
    uv, ref = np.asarray(part.uv, np.float64), np.asarray(ref_uv, np.float64)
    idx = np.empty(len(ref), np.int64)
    dist = np.empty(len(ref))
    for s in range(0, len(ref), 512):
        d = np.linalg.norm(ref[s:s + 512, None, :] - uv[None, :, :], axis=2)
        idx[s:s + 512], dist[s:s + 512] = d.argmin(1), d.min(1)
    return idx if (dist < tolerance).mean() >= minimum else None


def build(vertices, ref_uv, components=40, path=MODEL_PATH):
    """vertices (n_heads, n_vertices, 3) in reference order -> saved model."""
    X = np.asarray(vertices, np.float64).reshape(len(vertices), -1)
    mean = X.mean(0)
    u, s, vt = np.linalg.svd(X - mean, full_matrices=False)
    k = min(components, len(s))
    sigma = s[:k] / np.sqrt(max(len(X) - 1, 1))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, mean=mean.astype(np.float32), basis=vt[:k].astype(np.float32),
                        sigma=sigma.astype(np.float32), uv=np.asarray(ref_uv, np.float32), count=len(X))
    return load(path)


class ShapeModel:
    def __init__(self, mean, basis, sigma, uv, count):
        self.mean, self.basis, self.sigma, self.uv, self.count = mean, basis, sigma, uv, count
        self.n = len(mean) // 3

    def shape(self, c):
        return (self.mean + c @ self.basis).reshape(self.n, 3)

    def project(self, vertices):
        """Coefficients of the best fit of `vertices` (n, 3, in reference order)."""
        return self.basis @ (np.asarray(vertices, np.float64).reshape(-1) - self.mean)

    def fit_delta(self, base, ids, targets, prior=0.2):
        """Coefficient change dc so that base + (basis dc) at vertices `ids` meets `targets`.
        prior: ridge strength; 0 = plain least squares, directions in which real heads differ little
        (small sigma) are held back more than the common ones."""
        k = len(self.sigma)
        B = self.basis.reshape(k, self.n, 3)[:, ids, :]
        A = B.transpose(1, 2, 0).reshape(-1, k)
        y = (np.asarray(targets, np.float64) - np.asarray(base, np.float64)[ids]).reshape(-1)
        ref = float(self.sigma[min(10, k - 1)])
        reg = prior * (len(ids) / self.n) * np.diag((ref / np.maximum(self.sigma, 1e-9)) ** 2)
        return np.linalg.solve(A.T @ A + reg + 1e-12 * np.eye(k), A.T @ y)

    def delta(self, dc):
        return (dc @ self.basis).reshape(self.n, 3)


def load(path=MODEL_PATH):
    if not os.path.isfile(path):
        return None
    z = np.load(path)
    return ShapeModel(z['mean'].astype(np.float64), z['basis'].astype(np.float64), z['sigma'].astype(np.float64),
                      z['uv'], int(z['count']))
