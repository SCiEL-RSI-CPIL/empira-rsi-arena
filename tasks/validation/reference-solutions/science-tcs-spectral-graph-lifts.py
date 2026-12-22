import itertools, numpy as np
def _ok(n, edges, s):
    adj = [set() for _ in range(2 * n)]
    for (u, v), g in zip(edges, s):
        sw = int(g == -1)
        for side in (0, 1):
            x, y = 2 * u + side, 2 * v + (side ^ sw); adj[x].add(y); adj[y].add(x)
    if any(len(r) != 3 for r in adj): return False
    seen, todo = {0}, [0]
    while todo:
        f = adj[todo.pop()] - seen; seen |= f; todo.extend(f)
    return len(seen) == 2 * n
def sign_edges(graph, budget):
    n, edges = graph["n"], graph["edges"]
    parent = list(range(n)); tree = []
    def find(a):
        while parent[a] != a: a = parent[a]
        return a
    for k, (u, v) in enumerate(edges):
        if find(u) != find(v): parent[find(u)] = find(v); tree.append(k)
    cot = [k for k in range(len(edges)) if k not in tree]
    best = (np.inf, None)
    for bits in itertools.product((1, -1), repeat=len(cot)):
        s = np.ones(len(edges), int); s[cot] = bits
        if not _ok(n, edges, s): continue
        A = np.zeros((n, n))
        for (u, v), g in zip(edges, s): A[u, v] = A[v, u] = g
        r = np.max(np.abs(np.linalg.eigvalsh(A)))
        if r < best[0] - 1e-12: best = (r, s.copy())
    return best[1].tolist()
