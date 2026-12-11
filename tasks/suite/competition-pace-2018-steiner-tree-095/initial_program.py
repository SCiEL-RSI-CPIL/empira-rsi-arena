"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import heapq


def solve(n, edges, terminals):
    # Shortest-path heuristic (Takahashi and Matsuyama): grow a tree from the first terminal and
    # repeatedly attach the terminal that is closest to the current tree by a shortest path.
    adjacency = [[] for _ in range(n + 1)]
    for u, v, w in edges:
        adjacency[u].append((v, w))
        adjacency[v].append((u, w))
    in_tree = [False] * (n + 1)
    in_tree[terminals[0]] = True
    remaining = set(terminals[1:])
    tree = []
    while remaining:
        distance = [None] * (n + 1)
        previous = [0] * (n + 1)
        heap = [(0, v) for v in range(1, n + 1) if in_tree[v]]
        for _, v in heap:
            distance[v] = 0
        target = None
        while heap:
            d, v = heapq.heappop(heap)
            if d > distance[v]:
                continue
            if v in remaining:
                target = v
                break
            for u, w in adjacency[v]:
                if distance[u] is None or d + w < distance[u]:
                    distance[u] = d + w
                    previous[u] = v
                    heapq.heappush(heap, (d + w, u))
        if target is None:
            raise ValueError("a terminal is not connected to the tree")
        v = target
        while not in_tree[v]:
            in_tree[v] = True
            tree.append((previous[v], v))
            v = previous[v]
        remaining.discard(target)
        remaining -= {t for t in remaining if in_tree[t]}
    return tree
# EVOLVE-BLOCK-END
