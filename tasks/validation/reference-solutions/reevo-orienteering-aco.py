import numpy as np

def heuristics_reevo(prize: np.ndarray, distance: np.ndarray, maxlen: float) -> np.ndarray:

    n = prize.shape[0]
    heuristics = np.zeros((n, n))

    # Calculate the prize-to-distance ratio with a power transformation
    prize_distance_ratio = np.power(prize / distance, 3)

    # Find the indices of valid edges based on the distance constraint
    valid_edges = np.where(distance <= maxlen)

    # Assign the prize-to-distance ratio to the valid edges
    heuristics[valid_edges] = prize_distance_ratio[valid_edges]

    return heuristics

def heuristics(prizes, distance_matrix, max_len):
    d = np.array(distance_matrix, dtype=float); np.fill_diagonal(d, 1e9)
    heu = heuristics_reevo(np.asarray(prizes, dtype=float), d, max_len)
    heu = heu + 1e-9
    heu[heu < 1e-9] = 1e-9
    return heu
