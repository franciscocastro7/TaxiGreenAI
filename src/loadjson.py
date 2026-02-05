import json
from math import hypot

from .search_core import Vehicle
from .graph import CityGraph, Node, Edge

_ALLOWED_KINDS = {"ev", "ice"}

def load_vehicles_from_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    vehicles = []
    for i, v in enumerate(data, start=1):
        kind = (v.get("kind") or "").lower()
        if kind not in _ALLOWED_KINDS:
            continue

        vid = str(v.get("id") or v.get("vid") or f"V{i}")
        autonomy_km = float(v.get("autonomy_km", 0.0))

        cur = v.get("autonomy_current_km", None)
        autonomy_current_km = None if cur is None else float(cur)
        if autonomy_current_km is not None and autonomy_km > 0:
            autonomy_current_km = min(autonomy_current_km, autonomy_km)

        vehicles.append(
            Vehicle(
                vid=vid,
                kind=kind,
                capacity=int(v.get("capacity", 4)),
                cost_per_km=float(v.get("cost_per_km", 0.0)),
                emissions_g_per_km=float(v.get("emissions_g_per_km", 0.0)),
                autonomy_km=autonomy_km,
                autonomy_current_km=autonomy_current_km,
            )
        )
    return vehicles


def get_pickups(city: CityGraph):
    return [node_id for node_id, node in city.nodes.items() if node.kind == "pickup"]


def get_dropoffs(city: CityGraph):
    return [node_id for node_id, node in city.nodes.items() if node.kind == "dropoff"]


def load_city_from_json(path: str) -> CityGraph:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    g = CityGraph()

    road_factors = data.get("road_factors", {})
    default_factor = road_factors.get("_default", 3.2)

    for n in data.get("nodes", []):
        node_id = n["id"]
        kind = n["kind"]
        pos = n.get("pos")
        if pos is not None:
            pos = (float(pos[0]), float(pos[1]))
        attrs = n.get("attrs", {})
        g.add_node(Node(node_id, kind, pos, attrs))

    def _time_for_edge(road: str, distance_km: float) -> float:
        factor = road_factors.get(road, default_factor)
        return distance_km * factor

    def _dist_km(u: str, v: str) -> float:
        pu = g.nodes[u].pos
        pv = g.nodes[v].pos
        if pu is None or pv is None:
            raise ValueError(f"Nó sem posição: {u if pu is None else v}")
        return hypot(pu[0] - pv[0], pu[1] - pv[1])

    for e in data.get("edges", []):
        u = e["u"]
        v = e["v"]
        road = e.get("road", "_default")
        bidir = e.get("bidirectional", True)

        if "distance_km" in e:
            dist = float(e["distance_km"])
        else:
            dist = _dist_km(u, v)

        if "time_base_min" in e:
            t_base = float(e["time_base_min"])
        else:
            t_base = _time_for_edge(road, dist)

        attrs = dict(e.get("attrs", {}))
        attrs.setdefault("road", road)
        attrs.setdefault("base_time_min", t_base)

        g.add_edge(
            Edge(
                u=u,
                v=v,
                distance_km=dist,
                time_base_min=t_base,  
                bidirectional=bidir,
                attrs=attrs,
            )
        )

    return g
