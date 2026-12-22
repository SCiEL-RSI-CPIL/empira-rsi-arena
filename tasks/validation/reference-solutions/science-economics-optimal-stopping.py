import numpy as np

class TreePolicy:
    def __init__(self, contract, sub=100):
        self.c = contract; steps = contract['steps'] * sub; dt = contract['maturity'] / steps
        u = np.exp(contract['volatility'] * np.sqrt(dt)); dn = 1 / u; p = (np.exp(contract['rate'] * dt) - dn) / (u - dn)
        S = lambda t: contract['spot'] * u ** np.arange(t + 1) * dn ** (t - np.arange(t + 1))
        v = np.maximum(contract['strike'] - S(steps), 0); self.cont = {}
        for t in range(steps - 1, -1, -1):
            v = np.exp(-contract['rate'] * dt) * (p * v[1:] + (1 - p) * v[:-1])
            if t > 0 and t % sub == 0:
                self.cont[t // sub] = (np.log(S(t)), v.copy())
                v = np.maximum(v, contract['strike'] - S(t))
    def exercise(self, current_state, time):
        x, cv = self.cont[time]
        c = np.interp(np.log(current_state), x, cv)
        intr = np.maximum(self.c['strike'] - current_state, 0)
        return (intr > 0) & (intr >= c)

def fit_exercise_policy(training_paths, contract):
    return TreePolicy(contract)
