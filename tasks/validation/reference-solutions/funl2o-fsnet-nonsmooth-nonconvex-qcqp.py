import math, numpy as np
import cvxpy as cp
from scipy.optimize import minimize
from autoresearch_suite import l2o

def _convex(problem):
    n = problem["n"]
    if problem["form"] in ("lp", "milp"):
        x = cp.Variable(n, integer=problem["form"] == "milp")
        cons = [x >= problem["lb"], x <= problem["ub"]]
        if len(problem["b_ub"]): cons.append(problem["A_ub"] @ x <= problem["b_ub"])
        if len(problem["b_eq"]): cons.append(problem["A_eq"] @ x == problem["b_eq"])
        cp.Problem(cp.Minimize(problem["c"] @ x), cons).solve(solver=cp.HIGHS)
        return x.value
    x = cp.Variable(n)
    obj = 0.5 * cp.quad_form(x, cp.psd_wrap(problem["Q"])) + problem["p"] @ x
    cons = [x >= problem["lb"], x <= problem["ub"]]
    if len(problem["b"]): cons.append(problem["A"] @ x == problem["b"])
    if len(problem["h"]): cons.append(problem["G"] @ x <= problem["h"])
    if problem["form"] == "qcqp":
        for H, g, r in zip(problem["H"], problem["g"], problem["r"]): cons.append(0.5 * cp.quad_form(x, cp.psd_wrap(H)) + g @ x <= r)
    if problem["form"] == "socp":
        for A, b, c, d in problem["cones"]: cons.append(cp.SOC(c @ x + d, A @ x + b))
    cp.Problem(cp.Minimize(obj), cons).solve(solver=cp.CLARABEL)
    return x.value

def _nonconvex(problem, starts=8):
    cons, bounds = l2o.scipy_constraints(problem); rng = np.random.default_rng(7); best = (math.inf, None)
    for k in range(starts):
        x0 = np.zeros(problem["n"]) if k == 0 else rng.uniform(-1, 1, problem["n"])
        r = minimize(lambda z: l2o.objective(problem, z), x0, method="SLSQP", constraints=cons, bounds=bounds, options={"maxiter": 500, "ftol": 1e-10})
        if l2o.violation(problem, r.x) <= l2o.FEAS_TOL and r.fun < best[0]: best = (r.fun, r.x)
    return best[1]

def solve(problem, time_limit):
    x = _nonconvex(problem) if (problem.get("nonconvex") or problem.get("nonsmooth")) else _convex(problem)
    return np.asarray(x, float)
