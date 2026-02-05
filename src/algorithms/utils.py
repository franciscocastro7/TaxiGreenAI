import math

DEFAULT_WEIGHTS = (1.0, 0.0, 0.0, 0.0) 

def path_metrics(city, path, vehicle):
    if not path or len(path) < 2:
        return 0.0, 0.0, 0.0, 0.0

    total_t = total_d = total_c = total_e = 0.0
    for u, v in zip(path, path[1:]):
        e = city.get_edge(u, v) or city.get_edge(v, u)
        if e is None:
            raise ValueError(f"Não existe aresta entre '{u}' e '{v}'.")
        d = e.distance_km
        t = e.time_base_min
        c = d * vehicle.cost_per_km
        eCO2 = d * vehicle.emissions_g_per_km
        total_d += d
        total_t += t
        total_c += c
        total_e += eCO2
    return total_t, total_d, total_c, total_e


def _weights(profile):
    if profile is None:
        return DEFAULT_WEIGHTS
    w = getattr(profile, "weights", None)
    return w if w is not None else DEFAULT_WEIGHTS

def calc_cost(edge, vehicle, profile):
    w_time, w_dist, w_cost, w_emiss = _weights(profile)
    t = edge.time_base_min
    d = edge.distance_km
    c = d * vehicle.cost_per_km
    e = d * vehicle.emissions_g_per_km
    return w_time*t + w_dist*d + w_cost*c + w_emiss*e

def h_multi(city, node, goal, profile):
    if node not in city.nodes or goal not in city.nodes:
        return 0.0
    (x1, y1), (x2, y2) = city.nodes[node].pos, city.nodes[goal].pos
    dist = math.hypot(x2 - x1, y2 - y1)

    w_time, w_dist, w_cost, w_emiss = _weights(profile)
    return w_time*dist + w_dist*dist + w_cost*0.05*dist + w_emiss*0.01*dist
