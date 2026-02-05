import heapq
from ...algorithms.utils import h_multi, calc_cost, path_metrics

def a_star_search(city, start, goal, vehicle, profile):
    h0 = h_multi(city, start, goal, profile)
    frontier = [(h0, 0.0, start)]

    came_from = {start: None}
    g_score = {start: 0.0}
    expansions = 0

    while frontier:
        f, g, node = heapq.heappop(frontier)

        if g != g_score.get(node, float("inf")):
            continue

        expansions += 1

        if node == goal:
            break

        for v, e in city.adjacency.get(node, []):
            step_cost = calc_cost(e, vehicle, profile)
            new_g = g + step_cost 

            if new_g < g_score.get(v, float("inf")):
                g_score[v] = new_g
                new_f = new_g + h_multi(city, v, goal, profile)
                heapq.heappush(frontier, (new_f, new_g, v))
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
