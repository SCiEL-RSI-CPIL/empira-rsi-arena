"""Time-indexed MILP schedules (HiGHS, 240 s per instance) for dga2d-resource-constrained-project-scheduling, turned into priority orders.

Usage: python rcpsp_milp.py tasks/suite/_lib <output.json>
The output feeds tasks/validation/reference-solutions/dga2d-resource-constrained-project-scheduling.py; see
tasks/validation/reference-solution-checks.json.
"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from autoresearch_suite.combinatorial import rcpsp_instances
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
def sgs(inst, order):
    d, q, cap, P = inst["durations"], inst["demands"], inst["capacities"], inst["predecessors"]; n = len(d)
    use = np.zeros((int(d.sum()) + 2, len(cap))); st = [None] * n; done = set()
    while len(done) < n:
        i = next(k for k in order if k not in done and all(p in done for p in P[k]))
        t = max([st[p] + d[p] for p in P[i]] + [0])
        while not np.all(use[t:t + d[i]] + q[i] <= cap): t += 1
        use[t:t + d[i]] += q[i]; st[i] = t; done.add(i)
    return st, max(st[i] + d[i] for i in range(n))
out = []
for inst in rcpsp_instances(5, 30, 4, 0):
    d, q, cap, P = inst["durations"], inst["demands"], inst["capacities"], inst["predecessors"]; n = len(d)
    _, ub = sgs(inst, list(range(n))); T = ub  # horizon
    nv = n * T + 1; idx = lambda i, t: i * T + t
    c = np.zeros(nv); c[-1] = 1
    rows = []; lo = []; hi = []
    A = lil_matrix((n + n + sum(len(p) for p in P) + T * len(cap), nv)); r = 0
    for i in range(n):  # one start, finishing within horizon
        for t in range(T - d[i] + 1): A[r, idx(i, t)] = 1
        lo.append(1); hi.append(1); r += 1
    for i in range(n):  # makespan >= finish
        for t in range(T - d[i] + 1): A[r, idx(i, t)] = t + d[i]
        A[r, nv - 1] = -1; lo.append(-np.inf); hi.append(0); r += 1
    for i in range(n):
        for p in P[i]:
            for t in range(T): A[r, idx(i, t)] = -t
            for t in range(T): A[r, idx(p, t)] += t
            lo.append(-np.inf); hi.append(-d[p]); r += 1
    for k in range(len(cap)):
        for t in range(T):
            for i in range(n):
                if q[i, k]:
                    for s in range(max(0, t - d[i] + 1), t + 1): A[r, idx(i, s)] = q[i, k]
            lo.append(-np.inf); hi.append(cap[k]); r += 1
    ub_var = np.ones(nv); ub_var[-1] = T
    for i in range(n):
        for t in range(T - d[i] + 1, T): ub_var[idx(i, t)] = 0
    res = milp(c, constraints=LinearConstraint(A[:r].tocsr(), lo, hi), integrality=np.r_[np.ones(nv - 1), 0], bounds=Bounds(0, ub_var), options={"time_limit": 240, "mip_rel_gap": 0})
    st = [int(np.argmax(res.x[i * T:(i + 1) * T])) for i in range(n)]
    order = sorted(range(n), key=lambda i: (st[i], i)); _, ms = sgs(inst, order)
    out.append({"status": int(res.status), "milp": float(res.fun), "bound": getattr(res, "mip_dual_bound", None), "sgs_makespan": int(ms), "ub": int(ub), "order": order})
    print(res.status, res.fun, getattr(res, "mip_dual_bound", None), ms, ub, flush=True)
json.dump(out, open(sys.argv[2], "w"))
