from ...algorithms.utils import path_metrics 

def depth_first_search(city, start, goal, vehicle, profile):
    """Procura em profundidade (não informada)."""
    stack = [start]
    came_from = {start: None}
    expansions = 0

    while stack:
        node = stack.pop()
        expansions += 1
        if node == goal:
            break

        for v, _ in reversed(city.adjacency.get(node, [])):
            if v not in came_from:
                came_from[v] = node
                stack.append(v)


    path = reconstruct_path(came_from, start, goal)
    g_time, g_dist, g_cost, g_emissions = path_metrics(city, path, vehicle)

    return {
        "path": path,
        "expansions": expansions,
        "g_time": g_time,
        "g_dist": g_dist,
        "g_cost": g_cost,
        "g_emissions": g_emissions
    }

def reconstruct_path(came_from, start, goal):
    if goal not in came_from:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(came_from[path[-1]])
    path.reverse()
    return path
