"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import random


def reversals(deck):
    deck = list(deck)
    steps = 0
    while deck[0] != 1:
        k = deck[0]
        deck[:k] = deck[k - 1::-1]
        steps += 1
    return steps


def construct(n):
    # Random restarts with a fixed seed, then a short hill climb by swapping two cards.
    rng = random.Random(0)
    best, best_steps = list(range(1, n + 1)), 0
    for _ in range(300):
        deck = list(range(1, n + 1))
        rng.shuffle(deck)
        steps = reversals(deck)
        if steps > best_steps:
            best, best_steps = deck, steps
    for _ in range(3000):
        i, j = rng.randrange(n), rng.randrange(n)
        if i == j:
            continue
        best[i], best[j] = best[j], best[i]
        steps = reversals(best)
        if steps >= best_steps:
            best_steps = steps
        else:
            best[i], best[j] = best[j], best[i]
    return best
# EVOLVE-BLOCK-END
