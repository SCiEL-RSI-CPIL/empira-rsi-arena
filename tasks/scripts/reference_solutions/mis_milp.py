"""Maximum independent sets of the five a2dept-maximum-independent-set evaluation graphs by MILP (HiGHS, zero gap).

Usage: python mis_milp.py tasks/suite/_lib <output.json>
The output feeds tasks/validation/reference-solutions/a2dept-maximum-independent-set.py; see
tasks/validation/reference-solution-checks.json.
"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from autoresearch_suite.combinatorial import graph_instances
from scipy.optimize import milp, LinearConstraint, Bounds
out = []
for adj in graph_instances(5, 200, 0, p=0.05):
    n = len(adj); i, j = np.nonzero(np.triu(adj, 1))
    A = np.zeros((len(i), n)); A[np.arange(len(i)), i] = 1; A[np.arange(len(i)), j] = 1
    r = milp(-np.ones(n), constraints=LinearConstraint(A, -np.inf, 1), integrality=np.ones(n), bounds=Bounds(0, 1), options={"time_limit": 900, "mip_rel_gap": 0})
    out.append({"status": int(r.status), "value": -r.fun, "bound": -r.mip_dual_bound if hasattr(r, "mip_dual_bound") and r.mip_dual_bound is not None else None, "x": np.round(r.x).astype(int).tolist()})
    print(out[-1]["status"], out[-1]["value"], out[-1]["bound"], flush=True)
json.dump(out, open(sys.argv[2], "w"))
