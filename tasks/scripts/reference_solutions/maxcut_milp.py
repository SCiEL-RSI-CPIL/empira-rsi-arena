"""Maximum cuts of the five dga2d-maximum-cut evaluation graphs by MILP (HiGHS, zero gap).

Usage: python maxcut_milp.py tasks/suite/_lib <output.json>
The output feeds tasks/validation/reference-solutions/dga2d-maximum-cut.py; see
tasks/validation/reference-solution-checks.json.
"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from autoresearch_suite.combinatorial import graph_instances
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
out = []
for adj in graph_instances(5, 100, 0, p=0.1):
    n = len(adj); E = list(zip(*np.nonzero(np.triu(adj, 1)))); m = len(E)
    nv = n + m; c = np.r_[np.zeros(n), -np.ones(m)]
    A = lil_matrix((2 * m + 1, nv)); lo = np.full(2 * m + 1, -np.inf); hi = np.zeros(2 * m + 1)
    for k, (i, j) in enumerate(E):   # y <= x_i + x_j, y <= 2 - x_i - x_j
        A[2*k, n+k] = 1; A[2*k, i] = -1; A[2*k, j] = -1
        A[2*k+1, n+k] = 1; A[2*k+1, i] = 1; A[2*k+1, j] = 1; hi[2*k+1] = 2
    A[2*m, 0] = 1; hi[2*m] = 0  # symmetry: vertex 0 on side 0
    r = milp(c, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=np.r_[np.ones(n), np.zeros(m)], bounds=Bounds(0, 1), options={"time_limit": 1200, "mip_rel_gap": 0})
    out.append({"status": int(r.status), "value": -r.fun if r.fun is not None else None, "bound": getattr(r, "mip_dual_bound", None), "x": np.round(r.x[:n]).astype(int).tolist() if r.x is not None else None})
    print(out[-1]["status"], out[-1]["value"], out[-1]["bound"], m, flush=True)
json.dump(out, open(sys.argv[2], "w"))
