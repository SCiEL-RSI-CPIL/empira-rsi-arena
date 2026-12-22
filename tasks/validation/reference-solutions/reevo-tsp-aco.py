import numpy as np
from sklearn.preprocessing import StandardScaler

def heuristics_reevo(edge_attr):
    num_edges = edge_attr.shape[0]
    num_attributes = edge_attr.shape[1]

    heuristic_values = np.zeros_like(edge_attr)

    # Apply feature engineering on edge attributes
    transformed_attr = np.log1p(np.abs(edge_attr))  # Taking logarithm of absolute value of attributes
    
    # Normalize edge attributes
    scaler = StandardScaler()
    edge_attr_norm = scaler.fit_transform(transformed_attr)

    # Calculate correlation coefficients
    correlation_matrix = np.corrcoef(edge_attr_norm.T)

    # Calculate heuristic value for each edge attribute
    for i in range(num_edges):
        for j in range(num_attributes):
            if edge_attr_norm[i][j] != 0:
                heuristic_values[i][j] = np.exp(-8 * edge_attr_norm[i][j] * correlation_matrix[j][j])

    return heuristic_values

def heuristics(distance_matrix):
    d = np.array(distance_matrix, dtype=float); np.fill_diagonal(d, 1)
    heu = heuristics_reevo(d)
    heu = heu + 1e-9
    heu[heu < 1e-9] = 1e-9
    return heu
