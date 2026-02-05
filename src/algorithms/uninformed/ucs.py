import heapq
from ...algorithms.utils import calc_cost, path_metrics

def uniform_cost_search(city, start, goal, vehicle, profile):
    frontier = [(0.0, start)]
    came_from = {start: None}
    cost_so_far = {start: 0.0}
    expansions = 0

    while frontier:
        current_cost, node = heapq.heappop(frontier)
        if current_cost > cost_so_far.get(node, float("inf")):
            continue

        expansions += 1
        if node == goal:
            break

        for v, e in city.adjacency.get(node, []):
            step = calc_cost(e, vehicle, profile)  
            new_cost = current_cost + step
            if v not in cost_so_far or new_cost < cost_so_far[v]:
                cost_so_far[v] = new_cost
                heapq.heappush(frontier, (new_cost, v))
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
