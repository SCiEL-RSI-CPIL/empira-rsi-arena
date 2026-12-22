import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
def assign(demands, capacities, open_cost, assign_cost):
    C, F = assign_cost.shape; nv = C * F + F
    c = np.r_[assign_cost.ravel(), open_cost]
    rows = C + F + C * F; A = lil_matrix((rows, nv)); lo = np.zeros(rows); hi = np.zeros(rows)
    for k in range(C): A[k, k*F:(k+1)*F] = 1; lo[k] = hi[k] = 1
    for f in range(F):
        for k in range(C): A[C+f, k*F+f] = demands[k]
        A[C+f, C*F+f] = -capacities[f]; lo[C+f] = -np.inf
    r0 = C + F
    for k in range(C):
        for f in range(F): A[r0+k*F+f, k*F+f] = 1; A[r0+k*F+f, C*F+f] = -1; lo[r0+k*F+f] = -np.inf
    res = milp(c, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=np.ones(nv), bounds=Bounds(0, 1), options={"time_limit": 55})
    assert res.status == 0, res.message
    return np.argmax(res.x[:C*F].reshape(C, F), axis=1).astype(np.int64)
