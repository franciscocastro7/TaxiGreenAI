from .search_core import search
from .algorithms.utils import h_multi

def run_all(city, start, goal, vehicle):
    results = {}
    profile = None
    results[("DEFAULT","UCS")]    = search(city, start, goal, vehicle, profile, strategy="ucs")
    results[("DEFAULT","GREEDY")] = search(city, start, goal, vehicle, profile, strategy="greedy", heuristic=h_multi)
    results[("DEFAULT","A*")]     = search(city, start, goal, vehicle, profile, strategy="astar", heuristic=h_multi)
    return results
