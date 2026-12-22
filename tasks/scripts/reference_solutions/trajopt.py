"""Open-loop trajectory optimisation (box-constrained L-BFGS-B) for the dga2d feedback-control tasks.

Usage: python trajopt.py tasks/suite/_lib <output.json>
The output feeds tasks/validation/reference-solutions/dga2d-feedback-control-double-integrator.py and dga2d-feedback-control-pendulum-swing-up.py; see
tasks/validation/reference-solution-checks.json.
"""
import sys, math, json, numpy as np
from scipy.optimize import minimize
sys.path.insert(0, sys.argv[1])
dt, H = 0.02, 500
def rk4(dyn, x, u):
    k1 = dyn(x, u); k2 = dyn(x + dt/2*k1, u); k3 = dyn(x + dt/2*k2, u); k4 = dyn(x + dt*k3, u)
    return x + dt/6*(k1 + 2*k2 + 2*k3 + k4)
def total(dyn, cf, x0, U):
    x = np.array(x0, float); c = 0.0
    for u in U:
        x = rk4(dyn, x, u); c += cf(x, u) * dt
        if not np.all(np.isfinite(x)): return 1e12
    return c
g, l, m, b = 9.81, 1.0, 1.0, 0.1
pend = (lambda x, u: np.array([x[1], (u - b*x[1] - m*g*l*math.sin(x[0]))/(m*l*l)]), lambda x, u: (1-math.cos(x[0])) + 0.1*x[1]**2 + 0.001*u**2, [math.pi, 0.0], 5.0)
mc, mp, L = 1.0, 0.1, 0.5
def cp(x, u):
    _, xd, th, thd = x; s, c = math.sin(th), math.cos(th); temp = (u + mp*L*thd**2*s)/(mc+mp)
    tha = (g*s - c*temp)/(L*(4/3 - mp*c*c/(mc+mp))); xa = temp - mp*L*tha*c/(mc+mp)
    return np.array([xd, xa, thd, tha])
cart = (cp, lambda x, u: x[2]**2 + 0.1*x[0]**2 + 0.01*x[3]**2 + 0.001*u**2, [0.0, 0.0, 0.2, 0.0], 10.0)
dint = (lambda x, u: np.array([x[1], u]), lambda x, u: x[0]**2 + 0.1*x[1]**2 + 0.01*u**2, [1.0, 0.0], 2.0)
out = {}
for name, (dyn, cf, x0, um) in {"double_integrator": dint, "pendulum_swing_up": pend, "cartpole": cart}.items():
    best = None
    inits = [np.zeros(H)] + ([um*np.sign(np.sin(np.linspace(0, k, H))) * 0.8 for k in (3, 6, 9)] if name == "pendulum_swing_up" else [])
    for U0 in inits:
        # numerical gradient via complex step is costly; use finite-difference-free approach: optimise blocks of 10 steps
        K = 50; f = lambda z: total(dyn, cf, x0, np.repeat(z, H//K))
        r = minimize(f, U0.reshape(K, -1).mean(1), bounds=[(-um, um)]*K, method="L-BFGS-B", options={"maxiter": 300})
        r2 = minimize(lambda U: total(dyn, cf, x0, U), np.repeat(r.x, H//K), bounds=[(-um, um)]*H, method="L-BFGS-B", options={"maxiter": 60, "maxfun": 60*502})
        if best is None or r2.fun < best[0]: best = (r2.fun, r2.x)
    out[name] = {"cost": best[0], "score": -math.log10(1 + best[0]), "U": best[1].tolist()}
    print(name, best[0], -math.log10(1 + best[0]), flush=True)
json.dump(out, open(sys.argv[2], "w"))
