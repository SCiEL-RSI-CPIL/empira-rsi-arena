import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
def optimize(Q, c, bounds, objective):
    # Global minimum of a box QP: at a KKT point Qx + c = l - u, l,u >= 0, l_i>0 -> x_i=lo, u_i>0 -> x_i=hi,
    # and the objective equals 0.5*(lo*sum l - hi*sum u) - ... for lo=-1, hi=1 it is -0.5*(sum l + sum u).
    lo, hi = bounds; n = len(c); M = np.abs(Q).sum(1) * max(abs(lo), abs(hi)) + np.abs(c) + 1
    # vars: x(n), l(n), u(n), zl(n), zu(n)
    nv = 5 * n; cost = np.r_[np.zeros(n), -0.5 * (-lo) * np.ones(n), -0.5 * hi * np.ones(n), np.zeros(2 * n)]
    # objective at KKT: 0.5 c'x + 0.5 x'Qx = 0.5 c'x + 0.5 x'(l - u - c) = 0.5 (lo*sum l - hi*sum u) by complementarity
    cost = np.r_[0.5 * c, 0.5 * lo * np.ones(n), -0.5 * hi * np.ones(n), np.zeros(2 * n)]  # f = 0.5 c'x + 0.5 x'(Qx + c)
    A, L, U = [], [], []
    I = np.eye(n)
    for i in range(n):  # Qx + c - l + u = 0
        r = np.zeros(nv); r[:n] = Q[i]; r[n+i] = -1; r[2*n+i] = 1; A.append(r); L.append(-c[i]); U.append(-c[i])
    span = hi - lo
    for i in range(n):
        r = np.zeros(nv); r[n+i] = 1; r[3*n+i] = -M[i]; A.append(r); L.append(-np.inf); U.append(0)      # l <= M zl
        r = np.zeros(nv); r[2*n+i] = 1; r[4*n+i] = -M[i]; A.append(r); L.append(-np.inf); U.append(0)    # u <= M zu
        r = np.zeros(nv); r[i] = 1; r[3*n+i] = span; A.append(r); L.append(-np.inf); U.append(lo + span)  # x <= lo + span(1-zl)
        r = np.zeros(nv); r[i] = 1; r[4*n+i] = -span; A.append(r); L.append(hi - span); U.append(np.inf)  # x >= hi - span(1-zu)
        r = np.zeros(nv); r[3*n+i] = 1; r[4*n+i] = 1; A.append(r); L.append(-np.inf); U.append(1)
    lb = np.r_[np.full(n, lo), np.zeros(4 * n)]; ub = np.r_[np.full(n, hi), M, M, np.ones(2 * n)]
    integ = np.r_[np.zeros(3 * n), np.ones(2 * n)]
    r = milp(cost, constraints=LinearConstraint(np.array(A), L, U), integrality=integ, bounds=Bounds(lb, ub), options={"time_limit": 50, "mip_rel_gap": 0})
    assert r.status == 0, r.message
    return np.clip(r.x[:n], lo, hi)
