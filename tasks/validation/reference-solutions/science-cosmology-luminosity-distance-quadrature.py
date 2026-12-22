import numpy as np
def construct():
    x, w = np.polynomial.legendre.leggauss(8)
    return {"nodes": ((x + 1) / 2).tolist(), "weights": (w / w.sum()).tolist()}
