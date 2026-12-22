import numpy as np


def function_guessing_game_strategy() -> np.ndarray:
    # A degree-5 polynomial is fixed by 6 distinct samples; Chebyshev nodes keep the
    # least-squares reconstruction well conditioned. Six queries is the minimum.
    k = np.arange(6)
    return np.cos((2 * k + 1) * np.pi / 12)
