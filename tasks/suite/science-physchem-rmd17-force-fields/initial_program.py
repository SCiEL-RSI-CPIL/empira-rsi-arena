"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
import numpy as np

DEGREE = 3      # E = sum over atom pairs p and powers k = 1..DEGREE of c[p, k] * (r_p - mean r_p)^k + constant
RIDGE = 1e-6    # relative Tikhonov regularisation of the normal equations


def design(coords, mean_distance):
    """Force design matrix (rows: force components, columns: pair-power coefficients) and energy basis."""
    frames, atoms = coords.shape[:2]
    first, second = np.triu_indices(atoms, 1)
    difference = coords[:, first] - coords[:, second]
    distance = np.linalg.norm(difference, axis=2)
    unit = difference / distance[:, :, None]
    displacement = distance - mean_distance
    basis = np.stack([displacement ** k for k in range(1, DEGREE + 1)], axis=2)
    slope = np.stack([k * displacement ** (k - 1) for k in range(1, DEGREE + 1)], axis=2)
    jacobian = np.zeros((frames, len(first), atoms, 3))
    pairs = np.arange(len(first))
    jacobian[:, pairs, first] = unit
    jacobian[:, pairs, second] = -unit
    matrix = -(jacobian.reshape(frames, len(first), 1, atoms * 3) * slope[:, :, :, None])
    matrix = matrix.reshape(frames, len(first) * DEGREE, atoms * 3).transpose(0, 2, 1).reshape(frames * atoms * 3, -1)
    return matrix, basis.reshape(frames, -1)


def fit_predict(train, test_coords, info):
    """Pairwise-additive polynomial potential in all interatomic distances, fitted to the training forces."""
    coords = np.asarray(train["coords"], dtype=float)
    energies = np.asarray(train["energies"], dtype=float)
    forces = np.asarray(train["forces"], dtype=float)
    test = np.asarray(test_coords, dtype=float)
    atoms = coords.shape[1]
    first, second = np.triu_indices(atoms, 1)
    mean_distance = np.linalg.norm(coords[:, first] - coords[:, second], axis=2).mean(axis=0)
    size = len(first) * DEGREE
    normal, moment, bases = np.zeros((size, size)), np.zeros(size), []
    for start in range(0, len(coords), 100):
        matrix, basis = design(coords[start:start + 100], mean_distance)
        normal += matrix.T @ matrix
        moment += matrix.T @ forces[start:start + 100].reshape(-1)
        bases.append(basis)
    coefficients = np.linalg.solve(normal + RIDGE * np.trace(normal) / size * np.eye(size), moment)
    offset = float(np.mean(energies - np.vstack(bases) @ coefficients))
    predicted_energies, predicted_forces = [], []
    for start in range(0, len(test), 100):
        matrix, basis = design(test[start:start + 100], mean_distance)
        predicted_forces.append((matrix @ coefficients).reshape(-1, atoms, 3))
        predicted_energies.append(basis @ coefficients + offset)
    return {"energies": np.concatenate(predicted_energies).tolist(), "forces": np.concatenate(predicted_forces).tolist()}
# EVOLVE-BLOCK-END
