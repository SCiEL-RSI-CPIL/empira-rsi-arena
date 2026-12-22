import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
def priority(instance):
    t = np.asarray(instance["times"]); P = instance["predecessors"]; cyc = instance["cycle_time"]; n = len(t); S = n
    nv = n * S + S; c = np.r_[np.zeros(n*S), np.arange(1, S+1) * 1.0]
    A = []; lo = []; hi = []
    for i in range(n):
        r = np.zeros(nv); r[i*S:(i+1)*S] = 1; A.append(r); lo.append(1); hi.append(1)
    for s in range(S):
        r = np.zeros(nv); r[[i*S+s for i in range(n)]] = t; r[n*S+s] = -cyc; A.append(r); lo.append(-np.inf); hi.append(0)
    for i in range(n):
        for p in P[i]:
            r = np.zeros(nv); r[p*S:(p+1)*S] = np.arange(S); r[i*S:(i+1)*S] -= np.arange(S); A.append(r); lo.append(-np.inf); hi.append(0)
    res = milp(c, constraints=LinearConstraint(np.array(A), lo, hi), integrality=np.ones(nv), bounds=Bounds(0, 1), options={"time_limit": 50})
    assert res.status == 0, res.message
    st = np.argmax(res.x[:n*S].reshape(n, S), axis=1)
    order = np.lexsort((np.arange(n), st))
    pr = np.empty(n); pr[order] = -np.arange(n)
    return pr
