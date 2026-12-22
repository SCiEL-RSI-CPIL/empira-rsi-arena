import numpy as np

def heuristics_reevo(distance_matrix: np.ndarray, coordinates: np.ndarray, demands: np.ndarray, capacity: int) -> np.ndarray:
    num_nodes = distance_matrix.shape[0]
    
    # Calculate the inverse of the distance matrix
    inverse_distance_matrix = np.divide(1, distance_matrix, where=(distance_matrix != 0))
    
    # Calculate total demand and average demand
    total_demand = np.sum(demands)
    average_demand = total_demand / num_nodes
    
    # Calculate the distance from each node to the starting depot
    depot_distances = distance_matrix[:, 0]
    
    # Calculate the remaining capacity of the vehicle for each node
    remaining_capacity = capacity - demands
    
    # Initialize the heuristic matrix
    heuristic_matrix = np.zeros_like(distance_matrix)
    
    # Calculate the demand factor and distance factor
    demand_factor = demands / total_demand
    normalized_distance = distance_matrix / np.max(distance_matrix)
    distance_factor = depot_distances / (normalized_distance + np.finfo(float).eps)
    
    # Iterate over each node
    for i in range(num_nodes):
        
        # Calculate the heuristic value based on distance and capacity constraints
        heuristic_values = inverse_distance_matrix[i] * (1 / (normalized_distance[i] ** 2))
        
        # Adjust the heuristic values based on the remaining capacity
        heuristic_values = np.where(remaining_capacity >= demands[i], heuristic_values, 0)
        
        # Adjust the heuristic values based on the demand factor
        heuristic_values *= demand_factor[i] / average_demand
        
        # Adjust the heuristic values based on the distance factor
        heuristic_values *= distance_factor[i]
        heuristic_values[0] = 0  # Exclude the depot node
        
        # Adjust the heuristic values based on the capacity utilization
        utilization_factor = np.where(remaining_capacity >= demands[i], capacity - demands[i], 0)
        heuristic_values *= utilization_factor
        
        # Set the heuristic values for the current node in the heuristic matrix
        heuristic_matrix[i] = heuristic_values
    
    return heuristic_matrix

def heuristics(distance_matrix, coordinates, demands, capacity):
    d = np.array(distance_matrix, dtype=float); np.fill_diagonal(d, 1)
    heu = heuristics_reevo(d, coordinates, demands, capacity)
    heu = heu + 1e-9
    heu[heu < 1e-9] = 1e-9
    return heu
