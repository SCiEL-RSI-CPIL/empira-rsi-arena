import numpy as np
K = np.array([-8.44102146426431, -9.767130191364487, -66.16250544331572, -15.792682563911246])
def controller(state, t):
    return float(-K @ np.asarray(state))
