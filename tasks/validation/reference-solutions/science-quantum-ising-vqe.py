import numpy as np
from scipy.optimize import minimize

def _state(n, theta):
    s = np.zeros(1 << n); s[0] = 1.0; idx = np.arange(1 << n)
    for layer, row in enumerate(theta):
        for q, a in enumerate(row):
            z = idx[(idx & (1 << q)) == 0]; o = z | (1 << q)
            x, y = s[z].copy(), s[o].copy(); c, si = np.cos(a / 2), np.sin(a / 2)
            s[z], s[o] = c * x - si * y, si * x + c * y
        if layer < len(theta) - 1:
            for q in range(n - 1): s = s * (1 - 2 * (((idx >> q) & 1) & ((idx >> (q + 1)) & 1)))
    return s

def _H(n, J, h):
    idx = np.arange(1 << n); z = 1 - 2 * ((idx[:, None] >> np.arange(n)) & 1)
    H = np.diag(-J * np.sum(z[:, :-1] * z[:, 1:], axis=1).astype(float))
    for q in range(n): H[idx, idx ^ (1 << q)] -= h
    return H

def angles(n, coupling, field, layers):
    H = _H(n, coupling, field); rng = np.random.default_rng(0); best = None
    f = lambda x: (lambda s: s @ H @ s)(_state(n, x.reshape(layers, n)))
    for _ in range(80):
        r = minimize(f, rng.uniform(-np.pi, np.pi, layers * n), method="L-BFGS-B")
        if best is None or r.fun < best.fun: best = r
    return best.x.reshape(layers, n)
