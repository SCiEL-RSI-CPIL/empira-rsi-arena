"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import random

NEIGHBOURS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def grow(ones):
    # Place 2, 3, ... greedily: each number goes to the first free cell (in sorted order)
    # whose eight neighbours currently sum to it; stop when no such cell exists.
    cells = {cell: 1 for cell in ones}
    sums = {}
    for (r, c) in ones:
        for dr, dc in NEIGHBOURS:
            sums[(r + dr, c + dc)] = sums.get((r + dr, c + dc), 0) + 1
    k = 2
    while True:
        spots = sorted(cell for cell, total in sums.items() if total == k and cell not in cells)
        if not spots:
            return cells, k - 1
        r, c = spots[0]
        cells[(r, c)] = k
        for dr, dc in NEIGHBOURS:
            sums[(r + dr, c + dc)] = sums.get((r + dr, c + dc), 0) + k
        k += 1


def construct(n):
    # Random layouts of the n ones in a small box (fixed seed); keep the layout whose greedy growth goes furthest.
    rng = random.Random(0)
    side = max(4, int(1.6 * n ** 0.5) + 2)
    best_cells, best_m = None, 0
    for _ in range(400):
        ones = set()
        while len(ones) < n:
            ones.add((rng.randrange(side), rng.randrange(side)))
        cells, m = grow(sorted(ones))
        if m > best_m:
            best_cells, best_m = cells, m
    r0 = min(r for r, _ in best_cells)
    c0 = min(c for _, c in best_cells)
    rows = max(r for r, _ in best_cells) - r0 + 1
    cols = max(c for _, c in best_cells) - c0 + 1
    grid = [[0] * cols for _ in range(rows)]
    for (r, c), value in best_cells.items():
        grid[r - r0][c - c0] = value
    return grid
# EVOLVE-BLOCK-END
