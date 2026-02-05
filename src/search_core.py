from dataclasses import dataclass
from typing import Optional

@dataclass
class Vehicle:
    vid: str = "V1"
    kind: str = "ice"  
    capacity: int = 4
    cost_per_km: float = 0.0
    emissions_g_per_km: float = 0.0
    autonomy_km: float = 0.0                
    autonomy_current_km: Optional[float] = None  


def run_algorithm(city, start, goal, vehicle, profile, alg_name):
    from .algorithms.uninformed import bfs, dfs, ucs
    from .algorithms.informed import greedy, astar

    alg_map = {
        "bfs": bfs.breadth_first_search,
        "dfs": dfs.depth_first_search,
        "ucs": ucs.uniform_cost_search,
        "greedy": greedy.greedy_search,
        "astar": astar.a_star_search,
    }
    alg = alg_map.get(str(alg_name).lower())
    if not alg:
        raise ValueError(f"Algoritmo '{alg_name}' não reconhecido")
    return alg(city, start, goal, vehicle, profile)

def search(city, start, goal, vehicle, profile, alg_name):
    return run_algorithm(city, start, goal, vehicle, profile, alg_name)
