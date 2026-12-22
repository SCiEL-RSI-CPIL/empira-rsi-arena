import numpy as np
def spherical_design() -> np.ndarray:
    g = (1 + 5 ** 0.5) / 2
    p = [(0, s1, s2 * g) for s1 in (-1, 1) for s2 in (-1, 1)]
    p = p + [(b, c, a) for a, b, c in p] + [(c, a, b) for a, b, c in p]
    p = np.array(p, float); return p / np.linalg.norm(p, axis=1, keepdims=True)
