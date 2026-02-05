from __future__ import annotations

from typing import Dict, List, Optional

from .algorithms.utils import path_metrics
from .search_core import run_algorithm

ICE_REFUEL_MIN_DEFAULT = 5.0
EV_CHARGE_MIN_DEFAULT = 25.0


def _is_station_for_vehicle(vehicle_kind: str, node_kind: str) -> bool:
    if node_kind == "service_area":
        return True
    if vehicle_kind == "ev" and node_kind == "charging":
        return True
    if vehicle_kind == "ice" and node_kind == "fuel":
        return True
    return False


def _station_open(city, node_id: str, hour: int) -> bool:
    node = city.nodes[node_id]
    attrs = getattr(node, "attrs", {}) or {}
    if attrs.get("open") is False:
        return False
    closed_hours = attrs.get("closed_hours")
    if isinstance(closed_hours, list) and hour in closed_hours:
        return False
    return True


def _station_service_time_min(city, node_id: str, vehicle_kind: str) -> float:
    node = city.nodes[node_id]
    attrs = getattr(node, "attrs", {}) or {}
    if vehicle_kind == "ev":
        return float(attrs.get("charge_time_min", EV_CHARGE_MIN_DEFAULT))
    else:
        return float(attrs.get("refuel_time_min", ICE_REFUEL_MIN_DEFAULT))


def _list_candidate_stations(city, vehicle_kind: str, hour: int) -> List[str]:
    out = []
    for nid, node in city.nodes.items():
        nk = getattr(node, "kind", "")
        if _is_station_for_vehicle(vehicle_kind, nk) and _station_open(city, nid, hour):
            out.append(nid)
    return out


def pick_best_station_reachable(
    city,
    current: str,
    goal: str,
    vehicle,
    profile,
    alg_name: str,
    autonomy_remaining_km: float,
    hour: int,
) -> Optional[Dict]:

    best = None
    for st in _list_candidate_stations(city, vehicle.kind, hour):
        if st == current:
            continue

        out1 = run_algorithm(city, current, st, vehicle, profile, alg_name)
        path1 = out1.get("path", [])
        if not path1:
            continue
        t1, d1, _, _ = path_metrics(city, path1, vehicle)
        if d1 > autonomy_remaining_km + 1e-9:
            continue

        out2 = run_algorithm(city, st, goal, vehicle, profile, alg_name)
        path2 = out2.get("path", [])
        if not path2:
            continue
        t2, d2, _, _ = path_metrics(city, path2, vehicle)

        service_min = _station_service_time_min(city, st, vehicle.kind)
        score = (t1 + t2 + service_min, d1 + d2)

        cand = {
            "station": st,
            "out_to_station": out1,          
            "path_to_station": path1,
            "t_to_station": t1,
            "d_to_station": d1,
            "path_station_to_goal": path2,
            "t_station_to_goal": t2,
            "d_station_to_goal": d2,
            "service_min": service_min,
            "score": score,
        }

        if best is None or cand["score"] < best["score"]:
            best = cand

    return best


def route_with_global_autonomy(
    city,
    start: str,
    goal: str,
    vehicle,
    profile,
    alg_name: str,
    hour: int,
    max_stops: int = 10,
) -> Dict:


    autonomy_remaining = float(
        vehicle.autonomy_km if vehicle.autonomy_current_km is None else vehicle.autonomy_current_km
    )
    autonomy_full = float(vehicle.autonomy_km)

    current = start
    full_path = [start]
    stops: List[str] = []
    extra_service_time = 0.0
    legs: List[Dict] = []

    expansions_total = 0 

    for _ in range(max_stops + 1):
        out = run_algorithm(city, current, goal, vehicle, profile, alg_name)
        path = out.get("path", [])
        if not path:
            return {
                "path": [],
                "refuel_stops": stops,
                "legs": legs,
                "reason": "sem caminho",
                "expansions": expansions_total,
            }

        t, d, c, e = path_metrics(city, path, vehicle)

        if d <= autonomy_remaining + 1e-9:
            expansions_total += int(out.get("expansions") or 0)

            autonomy_before = autonomy_remaining
            autonomy_remaining -= float(d)

            legs.append({
                "from": current,
                "to": goal,
                "path": path[:],
                "time_min": float(t),
                "dist_km": float(d),
                "cost_eur": float(c),
                "co2_g": float(e),
                "autonomy_before": float(autonomy_before),
                "autonomy_after": float(autonomy_remaining),
                "stop": False,
                "service_min": 0.0,
                "expansions": int(out.get("expansions") or 0),
            })

            if current == start:
                full_path = path[:]  
            else:
                full_path.extend(path[1:])

            try:
                vehicle.autonomy_current_km = float(autonomy_remaining)
            except Exception:
                pass

            total_t, total_d, total_c, total_e = path_metrics(city, full_path, vehicle)
            total_t += extra_service_time

            return {
                "path": full_path,
                "refuel_stops": stops,
                "legs": legs,
                "g_time": total_t,
                "g_dist": total_d,
                "g_cost": total_c,
                "g_emissions": total_e,
                "expansions": expansions_total,   
            }

        choice = pick_best_station_reachable(
            city=city,
            current=current,
            goal=goal,
            vehicle=vehicle,
            profile=profile,
            alg_name=alg_name,
            autonomy_remaining_km=autonomy_remaining,
            hour=hour,
        )
        if choice is None:
            return {
                "path": [],
                "refuel_stops": stops,
                "legs": legs,
                "reason": "sem estação atingível",
                "expansions": expansions_total,
            }

        st = choice["station"]
        out1 = choice["out_to_station"]
        path1 = choice["path_to_station"]
        t1, d1, c1, e1 = path_metrics(city, path1, vehicle)

        expansions_total += int(out1.get("expansions") or 0)

        if current == start and full_path == [start]:
            full_path = path1[:]  
        else:
            full_path.extend(path1[1:])

        autonomy_before = autonomy_remaining
        autonomy_remaining -= d1

        service_min = choice["service_min"]
        extra_service_time += service_min

        legs.append({
            "from": current,
            "to": st,
            "dist_km": d1,
            "time_min": t1,
            "autonomy_before": autonomy_before,
            "autonomy_after": autonomy_remaining,
            "stop": True,
            "service_min": service_min,
            "expansions": int(out1.get("expansions") or 0),
        })

        stops.append(st)
        autonomy_remaining = autonomy_full
        current = st

    return {
        "path": [],
        "refuel_stops": stops,
        "legs": legs,
        "reason": "limite de paragens",
        "expansions": expansions_total,
    }
