import json
import os
from typing import Union, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRAFFIC_JSON_PATH = os.path.join(BASE_DIR, "data", "traffic.json")

with open(TRAFFIC_JSON_PATH, "r", encoding="utf-8") as f:
    TRAFFIC_DATA = json.load(f)

TRAFFIC_PROFILES = TRAFFIC_DATA["profiles"]
TRAFFIC_RULES = TRAFFIC_DATA["rules"]


def _parse_time_to_minutes(t: Union[int, float, str]) -> int:
    if isinstance(t, int):
        if 0 <= t <= 23:
            return t * 60
        if 0 <= t <= 1439:
            return t
        raise ValueError(f"Hora/minutos fora do intervalo (hora 0-23 ou minutos 0-1439): {t}")
    if isinstance(t, float):
        if 0.0 <= t < 24.0:
            mins = int(round(t * 60))
            return max(0, min(1439, mins))
        raise ValueError(f"Hora fora do intervalo [0,24): {t}")
    if isinstance(t, str):
        s = t.strip()
        if not s:
            raise ValueError("Hora vazia")
        if ":" not in s:
            h = int(s)
            m = 0
        else:
            hh, mm = s.split(":", 1)
            h = int(hh)
            m = int(mm)
        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError(f"Hora inválida: {t}")
        return h * 60 + m
    raise TypeError(f"Tipo de hora não suportado: {type(t)}")


def _minutes_to_hhmm(minutes: int) -> str:
    minutes = int(minutes) % (24 * 60)
    h = minutes // 60
    m = minutes % 60
    return f"{h:02d}:{m:02d}"


def get_profile_for_time(time_value: Union[int, float, str]) -> str:
    minutes = _parse_time_to_minutes(time_value)
    hour_f = minutes / 60.0

    for interval, profile in TRAFFIC_RULES.items():
        start, end = map(int, interval.split("-"))
        if start <= hour_f < end:
            return profile
    return "normal"


def apply_traffic_to_city(city, time_value: Union[int, float, str], *, verbose: bool = True):
    minutes = _parse_time_to_minutes(time_value)
    profile = get_profile_for_time(minutes)
    factors = TRAFFIC_PROFILES.get(profile, TRAFFIC_PROFILES["normal"])

    if verbose:
        print(f"\n[INFO] Aplicado perfil de trânsito: '{profile}' (hora {_minutes_to_hhmm(minutes)})\n")

    for u, nbrs in city.adjacency.items():
        for v, edge in nbrs:
            attrs = edge.attrs or {}
            base_time = attrs.get("base_time_min", edge.time_base_min)
            road = attrs.get("road", "_default")

            factor = factors.get(road, factors["_default"])
            edge.time_base_min = base_time * factor