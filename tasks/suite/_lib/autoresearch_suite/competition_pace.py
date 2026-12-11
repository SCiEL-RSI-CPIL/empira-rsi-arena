"""Steiner tree in graphs as posed by the PACE 2018 challenge, scored exactly.

An instance is a file in the challenge's .gr format (Appendix A of the
statement): an undirected graph with positive integer edge weights on the
vertices 1..n and a set of terminals. A solution is a set of edges of the
graph that forms a tree containing every terminal; its score is the sum of
its edge weights, an exact integer. The checker recomputes membership of
every edge in the graph, acyclicity, connectivity and the weight; nothing the
candidate reports is trusted.
"""
from __future__ import annotations

from .competition_azspcs import integer, sequence
from .competition_data import load_text
from .runtime import require


def parse_gr(text):
    """Return (n, edges, terminals) of a PACE 2018 .gr file; edges are (u, v, w) with 1-based vertices."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    n = m = t = None
    edges, terminals = [], []
    section = None
    for tokens in lines:
        key = tokens[0].upper()
        if key == "SECTION":
            section = tokens[1].lower()
        elif key == "END":
            section = None
        elif key == "EOF":
            break
        elif section == "graph" and key == "NODES":
            n = int(tokens[1])
        elif section == "graph" and key == "EDGES":
            m = int(tokens[1])
        elif section == "graph" and key == "E":
            edges.append((int(tokens[1]), int(tokens[2]), int(tokens[3])))
        elif section == "terminals" and key == "TERMINALS":
            t = int(tokens[1])
        elif section == "terminals" and key == "T":
            terminals.append(int(tokens[1]))
    if n is None or m is None or t is None:
        raise ValueError("the file lacks a Nodes, Edges or Terminals line")
    if len(edges) != m or len(terminals) != t:
        raise ValueError(f"expected {m} edges and {t} terminals, found {len(edges)} and {len(terminals)}")
    if any(not (1 <= u <= n and 1 <= v <= n and u != v and w > 0) for u, v, w in edges):
        raise ValueError("an edge has an endpoint outside 1..n, is a loop or has a nonpositive weight")
    if len(set(terminals)) != t or any(not 1 <= x <= n for x in terminals):
        raise ValueError("terminals must be distinct vertices in 1..n")
    return n, edges, terminals


def instance(name, sha256):
    return parse_gr(load_text(name, sha256))


def steiner_tree(solution, n, edges, terminals):
    """Validate a Steiner tree and return its exact weight.

    ``solution`` is a sequence of edges (u, v) of the graph, in either
    orientation. It is valid when every pair is an edge of the graph, no edge
    is listed twice, the edges form one tree (connected and acyclic) and every
    terminal is a vertex of that tree. A single terminal is covered by the
    empty tree. Parallel edges of the instance count with their smallest weight.
    """
    weight = {}
    for u, v, w in edges:
        key = (u, v) if u < v else (v, u)
        weight[key] = min(w, weight.get(key, w))
    solution = sequence(solution, "solution")
    require(len(solution) <= n - 1, f"a tree on at most {n} vertices has at most {n - 1} edges")
    parent = {}

    def find(x):
        root = x
        while parent.setdefault(root, root) != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    total, seen = 0, set()
    for index, edge in enumerate(solution):
        edge = sequence(edge, f"edge {index}")
        require(len(edge) == 2, f"edge {index} must be a pair (u, v)")
        u, v = integer(edge[0], "vertex"), integer(edge[1], "vertex")
        key = (u, v) if u < v else (v, u)
        require(key in weight, f"edge {index} = ({u}, {v}) is not an edge of the graph")
        require(key not in seen, f"edge {index} = ({u}, {v}) is listed twice")
        seen.add(key)
        a, b = find(u), find(v)
        require(a != b, f"edge {index} = ({u}, {v}) closes a cycle")
        parent[a] = b
        total += weight[key]
    if len(terminals) > 1 or seen:
        missing = [x for x in terminals if x not in parent]
        require(not missing, f"{len(missing)} terminals are not in the tree; first: {missing[0] if missing else None}")
        roots = {find(x) for x in parent}
        require(len(roots) == 1, f"the edges form {len(roots)} components, not one tree")
    return total, {"weight": total, "tree_edges": len(seen), "tree_vertices": len(parent), "terminals": len(terminals),
                   "verification": "exact_tree_and_weight"}
