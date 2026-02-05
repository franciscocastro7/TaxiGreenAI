import random
import time
import sys
import select
from copy import deepcopy
import json
import os

from .loadjson import get_pickups, get_dropoffs
from .traffic import apply_traffic_to_city



MAX_WAIT = 10
MAX_TRIES = 4
SIM_STEP_SECONDS = 1.0

REFUEL_TIME_ICE = 5
REFUEL_TIME_EV = 25


def _time_str_from_minute_of_day(minute_of_day: int) -> str:
    minute_of_day = int(minute_of_day) % (24 * 60)
    h = minute_of_day // 60
    m = minute_of_day % 60
    return f"{h:02d}:{m:02d}"


def run_simulation(
    city,
    vehicles,
    profile,
    algorithm_func,
    request_prob=0.25,
    *,
    sim_step_seconds: float = SIM_STEP_SECONDS,
    verbose: bool = True,
    seed: int | None = None,
    requests_json_path: str | None = None,
    max_dataset_requests: int | None = None,
    show_metrics: bool = True,
    max_random_requests: int | None = None,
    max_wall_seconds: float | None = None,
):

    if seed is not None:
        random.seed(seed)

    if not vehicles:
        print("Erro: não existem veículos.")
        return

    pickups = get_pickups(city)
    dropoffs = get_dropoffs(city)

    if not pickups or not dropoffs:
        print("Erro: pickups ou dropoffs em falta.")
        return

    scheduled_by_minute = None
    dataset_last_minute = None
    if requests_json_path:
        path = requests_json_path
        if not os.path.isabs(path):
            if not os.path.exists(path):
                pkg_root = os.path.dirname(__file__)
                cand = os.path.join(pkg_root, path)
                if os.path.exists(cand):
                    path = cand

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        reqs = list(data.get("requests") or [])
        reqs.sort(key=lambda r: int(r.get("id", 0)))
        if max_dataset_requests is not None:
            reqs = reqs[: int(max_dataset_requests)]

        scheduled_by_minute = {}
        mins = []
        for r in reqs:
            m = int(r.get("minute_of_day", 0))
            mins.append(m)
            scheduled_by_minute.setdefault(m, []).append(dict(r))
        dataset_last_minute = max(mins) if mins else 0

    if verbose:
        if scheduled_by_minute is None:
            print("\n=== SIMULAÇÃO DINÂMICA ===\n")
        else:
            print("\n=== SIMULAÇÃO (DATASET JSON) ===\n")

    fleet = []
    for v in vehicles:
        fleet.append({
            "vehicle": deepcopy(v),
            "busy_until": 0,
            "location": random.choice(pickups)
        })

    queue = []

    total_requests = 0
    served_requests = 0
    expired_requests = 0
    failed_requests = 0

    sim_minutes = 0
    busy_vehicle_minutes = 0
    sum_response_time = 0.0  
    total_cost = 0.0

    wall_start = time.time()
    stop_generating = False

    total_emissions = 0.0
    total_dead_km = 0.0      

    t = 0  

    while True:
        sim_minutes += 1

        busy_now = sum(1 for f in fleet if f["busy_until"] > t)
        busy_vehicle_minutes += busy_now
        free_count = len(fleet) - busy_now

        if verbose:
            print(
                f"\n[MINUTO {t}] | "
                f"Fila: {len(queue)} | "
                f"Veículos livres: {free_count}/{len(fleet)}"
            )

        if scheduled_by_minute is None:
            if max_wall_seconds is not None and (time.time() - wall_start) >= float(max_wall_seconds):
                if verbose:
                    print(f"[INFO] Paragem: atingida duração {max_wall_seconds:.0f}s.")
                break

            if max_random_requests is not None and total_requests >= int(max_random_requests):
                stop_generating = True

            if stop_generating and not queue and busy_now == 0:
                if verbose:
                    print(f"[INFO] Paragem: processados {total_requests} pedidos aleatórios.")
                break
        else:
            if t > (dataset_last_minute or 0) and not queue and busy_now == 0:
                break

        if scheduled_by_minute is not None:
            scheduled_now = scheduled_by_minute.get(int(t), [])
            if scheduled_now:
                for r in scheduled_now:
                    total_requests += 1
                    req = dict(r)
                    req["id"] = int(req.get("id", total_requests))
                    req["time"] = int(t) 
                    req.setdefault("tries", 0)
                    req.setdefault("passengers", 1)
                    req.setdefault("eco_pref", False)
                    req.setdefault("premium", False)
                    req.setdefault("urgent", False)
                    req.setdefault("max_wait", MAX_WAIT)
                    req.setdefault("minute_of_day", int(t))
                    req.setdefault(
                        "priority",
                        ("premium" if req.get("premium") else ("urgent" if req.get("urgent") else "normal")),
                    )
                    queue.append(req)

                    if verbose:
                        ts = req.get("time_str") or _time_str_from_minute_of_day(req.get("minute_of_day", t))
                        print(
                            f"[NOVO PEDIDO #{req.get('id')}] ({ts}) {req.get('start')} -> {req.get('goal')} | pax={req.get('passengers', 1)}"
                        )
                        print(
                            f"[PREFERÊNCIAS] max_wait={req.get('max_wait', MAX_WAIT)} | eco={'SIM' if req.get('eco_pref') else 'NAO'}"
                        )
                        print(
                            f"[PRIORIDADE] premium={'SIM' if req.get('premium') else 'NAO'} | urgente={'SIM' if req.get('urgent') else 'NAO'}"
                        )

        if scheduled_by_minute is None:
            if stop_generating:
                create_random = False
            else:
                create_random = (random.random() < request_prob)
        else:
            create_random = False

        if create_random:
            total_requests += 1

            premium = (random.random() < 0.15)
            urgent = (not premium) and (random.random() < 0.10)

            if premium:
                max_wait = random.randint(7, 9)
            elif urgent:
                max_wait = random.randint(10, 12)
            else:
                max_wait = random.randint(13, 17)

            start = random.choice(pickups)
            goal = random.choice(dropoffs)
            while goal == start and len(dropoffs) > 1:
                goal = random.choice(dropoffs)

            minute_of_day = random.randint(0, 24 * 60 - 1)
            eco_pref = (random.random() < 0.5)
            req = {
                "id": total_requests,
                "start": start,
                "goal": goal,
                "time": t,
                "tries": 0,
                "passengers": random.randint(1, 5),
                "eco_pref": eco_pref,
                "premium": premium,
                "urgent": urgent,
                "priority": ("premium" if premium else ("urgent" if urgent else "normal")),
                "max_wait": max_wait,
                "minute_of_day": minute_of_day,
            }

            queue.append(req)

            if verbose:
                ts = _time_str_from_minute_of_day(req.get("minute_of_day", t))
                print(f"[NOVO PEDIDO #{req.get('id', total_requests)}] ({ts}) {req['start']} -> {req['goal']} | pax={req.get('passengers', 1)}")
                print(f"[PREFERÊNCIAS] max_wait={req.get('max_wait', MAX_WAIT)} | eco={'SIM' if req.get('eco_pref') else 'NAO'}")
                print(f"[PRIORIDADE] premium={'SIM' if req.get('premium') else 'NAO'} | urgente={'SIM' if req.get('urgent') else 'NAO'}")

        new_queue = []
        for req in queue:
            if t - req["time"] > req.get("max_wait", MAX_WAIT):
                expired_requests += 1
                if verbose:
                    print(f"[PEDIDO #{req['id']}] expirou (> {req.get('max_wait', MAX_WAIT)} min em espera)")
            else:
                new_queue.append(req)
        queue = new_queue
        queue.sort(key=lambda r: (0 if r.get("premium") else (1 if r.get("urgent") else 2), r.get("time", 0), r.get("id", 0)))

        i = 0
        while i < len(queue):
            req = queue[i]

            free_all = [f for f in fleet if f["busy_until"] <= t]
            if not free_all:
                break

            desired_kind = "ev" if req.get("eco_pref") else "ice"
            free = [f for f in free_all if getattr(f["vehicle"], "kind", "") == desired_kind]
            if not free:
                req["tries"] = int(req.get("tries", 0)) + 1
                if req["tries"] >= MAX_TRIES:
                    failed_requests += 1
                    if verbose:
                        print(f"[PEDIDO #{req['id']}] rejeitado (sem veículos do tipo {desired_kind})")
                    queue.pop(i)
                else:
                    i += 1
                continue

            best = None
            best_dist = float("inf")

            time_str = _time_str_from_minute_of_day(req["minute_of_day"])


            city_tmp = deepcopy(city)
            apply_traffic_to_city(city_tmp, time_str, verbose=verbose)

            for f in free:
                if getattr(f["vehicle"], "capacity", 0) < req.get("passengers", 1):
                    continue
                res = algorithm_func(
                    city_tmp,
                    start=f["location"],
                    goal=req["start"],
                    vehicle=deepcopy(f["vehicle"]),
                    profile=None
                )

                if res and res.get("g_dist") is not None:
                    if res["g_dist"] < best_dist:
                        best_dist = res["g_dist"]
                        best = f

            if best is None:
                req["tries"] += 1
                if req["tries"] >= MAX_TRIES:
                    failed_requests += 1
                    if verbose:
                        print(f"[PEDIDO #{req['id']}] descartado (sem solução)")
                    queue.pop(i)
                else:
                    i += 1
                continue

            f = best
            vehicle = f["vehicle"]
            if getattr(vehicle, "capacity", 0) < req.get("passengers", 1):
                req["tries"] += 1
                if req["tries"] >= MAX_TRIES:
                    failed_requests += 1
                    if verbose:
                        print(f"[PEDIDO #{req['id']}] descartado (sem solução)")
                    queue.pop(i)
                else:
                    i += 1
                continue


            vehicle_try = deepcopy(vehicle)

            plan_pick = algorithm_func(
                city_tmp,
                start=f["location"],
                goal=req["start"],
                vehicle=vehicle_try,
                profile=None
            )

            if not plan_pick or not plan_pick.get("path"):
                req["tries"] += 1
                if req["tries"] >= MAX_TRIES:
                    failed_requests += 1
                    if verbose:
                        print(f"[PEDIDO #{req['id']}] descartado (sem solução)")
                    queue.pop(i)
                else:
                    i += 1
                continue

            plan_trip = algorithm_func(
                city_tmp,
                start=req["start"],
                goal=req["goal"],
                vehicle=vehicle_try,
                profile=None
            )

            if not plan_trip or not plan_trip.get("path"):
                req["tries"] += 1
                if req["tries"] >= MAX_TRIES:
                    failed_requests += 1
                    if verbose:
                        print(f"[PEDIDO #{req['id']}] descartado (sem solução)")
                    queue.pop(i)
                else:
                    i += 1
                continue

            served_requests += 1

            dead_time = float(plan_pick.get("g_time") or 0.0)
            dead_dist = float(plan_pick.get("g_dist") or 0.0)
            trip_time = float(plan_trip.get("g_time") or 0.0)
            trip_dist = float(plan_trip.get("g_dist") or 0.0)

            travel_time = int(round(dead_time + trip_time))
            travel_dist = float(dead_dist + trip_dist)

            wait_assigned = max(0, int(t - req.get("time", t)))
            response_time = float(wait_assigned) + float(dead_time)
            sum_response_time += response_time
            total_dead_km += float(dead_dist)
            total_cost += float(plan_pick.get("g_cost") or 0.0) + float(plan_trip.get("g_cost") or 0.0)
            total_emissions += float(plan_pick.get("g_emissions") or 0.0) + float(plan_trip.get("g_emissions") or 0.0)

            if verbose:
                print(
                    f"[ATRIBUÍDO] Pedido #{req['id']} -> {vehicle.vid} | "
                    f"d={travel_dist:.2f} km | t={travel_time} min | trânsito@{time_str}"
                )

            try:
                vehicle.autonomy_current_km = vehicle_try.autonomy_current_km
            except Exception:
                pass

            stops_pick = list(plan_pick.get("refuel_stops") or [])
            stops_trip = list(plan_trip.get("refuel_stops") or [])

            if verbose:
                if stops_pick:
                    print("[AUTONOMIA] Paragens até ao pickup: " + ", ".join(stops_pick))
                if stops_trip:
                    print("[AUTONOMIA] Paragens durante a viagem: " + ", ".join(stops_trip))
                if not stops_pick and not stops_trip:
                    print("[AUTONOMIA] Sem paragens para abastecer/recarregar neste serviço.")

                try:
                    print(f"[AUTONOMIA] Autonomia após serviço: {float(vehicle.autonomy_current_km):.2f} km")
                except Exception:
                    pass

            extra_wait = 0
            if vehicle.autonomy_current_km is not None and vehicle.autonomy_current_km <= 0:
                if vehicle.kind == "ev":
                    extra_wait = REFUEL_TIME_EV
                    if verbose:
                        print(f"[VEÍCULO {vehicle.vid}] a carregar ({REFUEL_TIME_EV} min)")
                else:
                    extra_wait = REFUEL_TIME_ICE
                    if verbose:
                        print(f"[VEÍCULO {vehicle.vid}] a abastecer ({REFUEL_TIME_ICE} min)")

                vehicle.autonomy_current_km = vehicle.autonomy_km
                if verbose:
                    print(f"[AUTONOMIA] Autonomia final do {vehicle.vid}: {vehicle.autonomy_current_km:.2f} km")

            f["busy_until"] = t + travel_time + extra_wait
            f["location"] = req["goal"]

            queue.pop(i)

        t += 1
        if sim_step_seconds and sim_step_seconds > 0:
            time.sleep(sim_step_seconds)

    unserved = int(expired_requests + failed_requests + len(queue))
    avg_response = (sum_response_time / served_requests) if served_requests else 0.0
    occupancy = (busy_vehicle_minutes / (sim_minutes * len(fleet))) if (sim_minutes > 0 and fleet) else 0.0

    if show_metrics:
        print("\n=== RESUMO DA SIMULAÇÃO ===")
        print(f"Minutos simulados:    {sim_minutes}")
        print(f"Pedidos criados:      {total_requests}")
        print(f"Pedidos atendidos:    {served_requests}")
        print(f"Pedidos expirados:    {expired_requests}")
        print(f"Pedidos descartados:  {failed_requests}")
        print(f"Pedidos na fila:      {len(queue)}")

        print(f"Tempo médio de resposta ao pedido: {avg_response:.2f} min (criação -> pickup)")
        print(f"Taxa de ocupação da frota:         {occupancy*100:.1f}%")
        print(f"Custos operacionais totais:        {total_cost:.2f} €")
        print(f"Emissões de CO2 estimadas:         {total_emissions:.0f} g")
        print(f"Pedidos não atendidos/rejeitados:  {unserved}")
        print(f"Km percorridos sem passageiros:    {total_dead_km:.2f} km")

    metrics = {
        "sim_minutes": int(sim_minutes),
        "total_requests": int(total_requests),
        "served_requests": int(served_requests),
        "expired_requests": int(expired_requests),
        "failed_requests": int(failed_requests),
        "unserved_requests": int(unserved),
        "avg_response_time_min": float(avg_response),
        "occupancy_rate": float(occupancy),
        "total_cost_eur": float(total_cost),
        "total_emissions_g": float(total_emissions),
        "dead_km": float(total_dead_km),
    }

    return metrics