import numpy as np
from scipy.optimize import linprog

def construct_auction(distribution_spec, support, constraints):
    values = np.asarray(support, float); probs = np.asarray(distribution_spec['probabilities'], float)
    n, d = values.shape; a, b = [], []
    for i in range(n):
        row = np.zeros(n * (d + 1)); row[i*d:(i+1)*d], row[n*d+i] = -values[i], 1; a.append(row); b.append(0)
        for j in range(n):
            if i == j: continue
            row = np.zeros(n * (d + 1)); row[j*d:(j+1)*d] += values[i]; row[i*d:(i+1)*d] -= values[i]; row[n*d+i], row[n*d+j] = 1, -1
            a.append(row); b.append(0)
    r = linprog(np.r_[np.zeros(n*d), -probs], A_ub=a, b_ub=b, bounds=[(0,1)]*(n*d)+[(0,None)]*n, method='highs')
    return {'allocations': np.clip(r.x[:n*d].reshape(n, d), 0, 1), 'payments': np.maximum(r.x[n*d:], 0)}
