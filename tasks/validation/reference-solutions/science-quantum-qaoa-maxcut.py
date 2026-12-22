import numpy as np
from scipy.optimize import minimize

def _exp(n, edges, x):
    states = np.arange(1 << n); cost = np.zeros(1 << n)
    for u, v in edges: cost += ((states >> int(u)) ^ (states >> int(v))) & 1
    s = np.ones(1 << n, complex) / np.sqrt(1 << n)
    for g, b in x.reshape(-1, 2):
        s = s * np.exp(-1j * g * cost)
        for q in range(n): s = np.cos(b) * s - 1j * np.sin(b) * s[states ^ (1 << q)]
    return float(np.dot(np.abs(s) ** 2, cost))

def angles(n, edges, p):
    rng = np.random.default_rng(0); best = None
    for _ in range(60):
        x0 = rng.uniform([0, 0] * p, [np.pi, np.pi / 2] * p)
        r = minimize(lambda x: -_exp(n, edges, x), x0, method="L-BFGS-B")
        if best is None or r.fun < best.fun: best = r
    return best.x.reshape(p, 2)
