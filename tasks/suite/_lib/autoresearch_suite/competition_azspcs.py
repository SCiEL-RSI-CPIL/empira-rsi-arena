"""Exact scorers for two of Al Zimmermann's Programming Contests (azspcs.com).

Topswops (contest of 2010-11): the raw score of a deck is the number of
prefix reversals performed until card 1 is on top. Stepping Stones (contest of
2022): the raw score of a grid is the largest integer placed. Both scorers
recompute everything from the returned object with integer arithmetic and
follow the contest's rule for one problem (one deck size, one number of ones);
the contest's own ranking divides each raw score by the best raw score
submitted for that problem and sums over 25 problems, which is not used here.

``parse_deck`` and ``parse_grid`` read the contest's submission formats; they
serve the record replays (scripts/human_results_competitions.py and the
tests), which score the solutions the organiser prints in the final reports.
"""
from __future__ import annotations

import numbers
import re

import numpy as np

from .runtime import require

MAX_GRID_CELLS = 250_000


def integer(value, name):
    """A Python or NumPy integer (booleans and floats are rejected)."""
    require(isinstance(value, numbers.Integral) and not isinstance(value, (bool, np.bool_)),
            f"{name} must be an integer (floats and booleans are not accepted)")
    return int(value)


def sequence(value, name):
    require(isinstance(value, (list, tuple, np.ndarray)), f"{name} must be a list, tuple or array")
    if isinstance(value, np.ndarray):
        require(value.ndim >= 1, f"{name} must not be a scalar array")
    return value


# --- Topswops ----------------------------------------------------------------

def topswops(deck, n):
    """Number of reversals of the Topswops process started from ``deck``.

    ``deck`` lists the cards from the top; it must be a permutation of 1..n.
    While the top card k is not 1, the order of the top k cards is reversed.
    The process always ends (Wilf: at most Fibonacci(n + 1) - 1 reversals); the
    count is exact.
    """
    n = integer(n, "n")
    require(n >= 1, "n must be positive")
    deck = sequence(deck, "deck")
    require(len(deck) == n, f"the deck must list exactly n = {n} cards")
    cards = [integer(card, "card") for card in deck]
    require(sorted(cards) == list(range(1, n + 1)), f"the deck must contain every card 1..{n} exactly once")
    steps = 0
    top = cards[0]
    while top != 1:
        cards[:top] = cards[top - 1::-1]
        steps += 1
        top = cards[0]
    return steps, {"n": n, "reversals": steps, "verification": "exact_simulation"}


def parse_deck(text):
    """A deck in the contest's submission format: comma-delimited card values."""
    return [int(token) for token in re.split(r"[\s,]+", text.strip()) if token]


# --- Stepping Stones ---------------------------------------------------------

def stepping_stones(grid, n):
    """Largest integer m of a valid Stepping Stones grid with exactly n ones.

    ``grid`` is a sequence of rows of integers; 0 is an empty cell and rows may
    have different lengths (missing cells are empty). The grid is valid when
    exactly n cells hold 1, the other filled cells hold 2, 3, ..., m once each,
    and for every k from 2 to m the eight neighbours of the cell holding k that
    hold a smaller number (the cells filled before k is placed) sum to k.
    """
    n = integer(n, "n")
    require(n >= 1, "n must be positive")
    grid = sequence(grid, "grid")
    require(len(grid) >= 1, "the grid has no rows")
    cells, total = {}, 0
    for r, row in enumerate(grid):
        row = sequence(row, f"row {r}")
        total += len(row)
        require(total <= MAX_GRID_CELLS, f"the grid may have at most {MAX_GRID_CELLS} cells")
        for c, value in enumerate(row):
            value = integer(value, "cell")
            require(value >= 0, "cells must be nonnegative integers (0 = empty)")
            if value:
                cells[(r, c)] = value
    ones = sum(1 for value in cells.values() if value == 1)
    require(ones == n, f"the grid must contain exactly n = {n} ones, found {ones}")
    position = {}
    for cell, value in cells.items():
        if value > 1:
            require(value not in position, f"the number {value} appears more than once")
            position[value] = cell
    m = len(position) + 1
    require(set(position) == set(range(2, m + 1)),
            f"the numbers above 1 must be exactly 2..m without gaps; {len(position)} numbers were placed and the largest is {max(position, default=1)}")
    for k in range(2, m + 1):
        r, c = position[k]
        total = 0
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr or dc:
                    value = cells.get((r + dr, c + dc), 0)
                    if value < k:
                        total += value
        require(total == k, f"the neighbours placed before {k} (row {r}, column {c}) sum to {total}, not {k}")
    return m, {"n": n, "largest": m, "filled_cells": len(cells), "verification": "exact_neighbour_sums"}


def parse_grid(text):
    """A grid in the contest's submission format.

    Rows are parenthesised comma-delimited lists; a positive integer is one
    filled cell and a nonpositive integer -k stands for k empty cells.
    """
    rows = re.findall(r"\(([^()]*)\)", text)
    if not rows:
        raise ValueError("no parenthesised rows found")
    grid = []
    for row in rows:
        cells = []
        for token in re.split(r"[\s,]+", row.strip()):
            if not token:
                continue
            value = int(token)
            cells.extend([value] if value > 0 else [0] * (-value))
        grid.append(cells)
    return grid
