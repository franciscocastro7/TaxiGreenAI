import heapq
from ...algorithms.utils import h_multi, path_metrics

def greedy_search(city, start, goal, vehicle, profile):
    frontier = [(h_multi(city, start, goal, profile), start)]
    came_from = {start: None}
    visited = set()
    expansions = 0

    while frontier:
        _, node = heapq.heappop(frontier)
        if node in visited:
            continue
        visited.add(node)
        expansions += 1

        if node == goal:
            break

        for v, e in city.adjacency.get(node, []):
            if v not in visited:
                h = h_multi(city, v, goal, profile)
                heapq.heappush(frontier, (h, v))
                if v not in came_from:
                    came_from[v] = node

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
