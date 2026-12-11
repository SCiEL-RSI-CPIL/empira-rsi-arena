"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np


def crossings(points, edges):
    # Boolean matrix: do two edges have a common point other than a common endpoint?
    # Exact integer orientation tests; collinear overlaps of edges that share a vertex are included.
    p, q = points[edges[:, 0]], points[edges[:, 1]]
    m = len(edges)
    conflict = np.zeros((m, m), dtype=bool)

    def side(a, b, c):
        return np.sign((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0]))

    def inside(a, b, c):
        return ((np.minimum(a[..., 0], b[..., 0]) <= c[..., 0]) & (c[..., 0] <= np.maximum(a[..., 0], b[..., 0])) &
                (np.minimum(a[..., 1], b[..., 1]) <= c[..., 1]) & (c[..., 1] <= np.maximum(a[..., 1], b[..., 1])))

    for i in range(m):
        a, b = p[i], q[i]
        o1, o2 = side(a, b, p), side(a, b, q)
        o3, o4 = side(p, q, a), side(p, q, b)
        meet = ((o1 * o2 < 0) & (o3 * o4 < 0)) | ((o1 == 0) & inside(a, b, p)) | ((o2 == 0) & inside(a, b, q)) | \
               ((o3 == 0) & inside(p, q, a)) | ((o4 == 0) & inside(p, q, b))
        share_p = (edges[:, 0] == edges[i, 0]) | (edges[:, 0] == edges[i, 1])
        share_q = (edges[:, 1] == edges[i, 0]) | (edges[:, 1] == edges[i, 1])
        common = np.where(share_p[:, None], p, q)
        far_other = np.where(share_p[:, None], q, p)
        far_mine = np.where((common == a).all(axis=1)[:, None], b, a)
        overlap = (side(common, far_mine, far_other) == 0) & (((far_mine - common) * (far_other - common)).sum(axis=1) > 0)
        conflict[i] = np.where(share_p | share_q, overlap, meet)
        conflict[i, i] = False
    return conflict


def solve(points, edges):
    # Greedy colouring: edges with the most conflicts first, each gets the smallest colour
    # not used by an intersecting edge.
    points = np.asarray(points, dtype=np.int64)
    edges = np.asarray(edges, dtype=np.int64)
    conflict = crossings(points, edges)
    order = np.argsort(-conflict.sum(axis=1), kind="stable")
    colors = np.full(len(edges), -1, dtype=np.int64)
    for e in order:
        taken = set(colors[conflict[e]].tolist())
        c = 0
        while c in taken:
            c += 1
        colors[e] = c
    return colors.tolist()
# EVOLVE-BLOCK-END
