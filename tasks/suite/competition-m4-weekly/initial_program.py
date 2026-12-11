"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
def forecast(series, horizon):
    # Naive forecast: repeat the last observation of every series.
    return [[float(history[-1])] * horizon for history in series]
# EVOLVE-BLOCK-END
