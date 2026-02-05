from collections import deque
from ...algorithms.utils import path_metrics  

def breadth_first_search(city, start, goal, vehicle, profile):
    frontier = deque([start])
    came_from = {start: None}
    expansions = 0

    while frontier:
        node = frontier.popleft()
        expansions += 1
        if node == goal:
            break

        for v, e in city.adjacency.get(node, []):
            if v not in came_from:
                came_from[v] = node
                frontier.append(v)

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
