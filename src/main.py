import os

from copy import deepcopy
from typing import Set, Tuple

from .example_graph import build_manual_city
from .graph_visual import draw_city_graph
from .search_core import Vehicle
from .loadjson import (
    load_vehicles_from_json,
    get_pickups,
    get_dropoffs,
    load_city_from_json,
)
from .traffic import apply_traffic_to_city 
from .autonomy_global import route_with_global_autonomy
from .simulation import run_simulation

VEHICLES_JSON_PATH = "src/data/vehicles.json"
CITY_JSON_PATH = "src/data/city.json"
REQUESTS_JSON_PATH = "src/data/requests.json"

try:
    from .search_core import run_algorithm  
    _HAS_RUN_ALGORITHM = True
except Exception:
    from .strategies import run_all         
    _HAS_RUN_ALGORITHM = False


RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
MAG = "\033[95m"
BOLD = "\033[1m"


def _print_header():
    print(CYAN + "=" * 30 + RESET)
    print(BOLD + CYAN + "TaxiGreen" + RESET)
    print(CYAN + "=" * 30 + RESET)
    print(GREEN + "1" + RESET + "- Desenhar Grafo e mostrar arestas")
    print(GREEN + "2" + RESET + "- Comparar estratégias")
    print(GREEN + "3" + RESET + "- Simulação dinâmica")
    print(GREEN + "4" + RESET + "- Avaliar algoritmos (dataset JSON)")
    print(GREEN + "0" + RESET + "- Sair")
    print()
    print(MAG + "Introduza a sua opção -> " + RESET, end="", flush=True)


def clear_console():
    os.system("cls" if os.name == "nt" else "clear")

def fmt(x):
    """Formata números removendo zeros e pontos desnecessários."""
    if x is None:
        return "n/a"
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return s

def pedir_hora_viagem() -> str:
    print("\n=== HORA DA VIAGEM ===")
    s = input("Indique a hora de partida (HH:MM) -> ").strip()
    try:
        if ":" not in s:
            h = int(s)
            m = 0
        else:
            hh, mm = s.split(":", 1)
            h = int(hh)
            m = int(mm)
        if 0 <= h <= 23 and 0 <= m <= 59:
            return f"{h:02d}:{m:02d}"
    except Exception:
        pass
    print("Valor inválido. A usar hora 09:00.")
    return "09:00"

def desenhar_grafo_e_mostrar_arestas(city):
    printed: Set[Tuple[str, str]] = set()
    print("\n--- ARESTAS (distância km / tempo min) ---")
    for u, nbrs in city.adjacency.items():
        for v, e in nbrs:
            key = tuple(sorted((u, v))) if getattr(e, "bidirectional", False) else (u, v)
            if key in printed:
                continue
            printed.add(key)
            road = getattr(e, "attrs", {}).get("road") if getattr(e, "attrs", None) else None
            dist = getattr(e, "distance_km", None)
            tmin = getattr(e, "time_base_min", None)
            dist_s = f"{dist:5.2f} km" if dist is not None else "  n/a  "
            time_s = f"{tmin:5.1f} min" if tmin is not None else "  n/a  "
            print(f"{u:15s} -> {v:23s} | {dist_s} | {time_s} | road={road}")

    draw_city_graph(city, save_path="graph.png", show=True)
    print(MAG + "\nImagem guardada em: graph.png" + RESET)


def comparar_estrategias(city, vehicles):
    if not vehicles:
        print("Erro: nenhum veículo carregado do vehicles.json.")
        return

    print("\n=== Escolha do VEÍCULO ===")
    for i, v in enumerate(vehicles, start=1):
        kind = getattr(v, "kind", "?")
        auto = getattr(v, "autonomy_km", None)
        cost = getattr(v, "cost_per_km", None)
        emis = getattr(v, "emissions_g_per_km", None)
        extra = []
        if auto is not None:
            extra.append(f"autonomia={auto:.0f} km")
        if cost is not None:
            extra.append(f"custo={cost:.2f} €/km")
        if emis is not None:
            extra.append(f"CO2={emis:.0f} g/km")
        extra_s = " | ".join(extra)
        print(f"{i:2d} - tipo={kind}  {('(' + extra_s + ')') if extra_s else ''}")

    try:
        v_idx = int(input("\nSelecione o nº do veículo -> ")) - 1
        vehicle = vehicles[v_idx]
    except (ValueError, IndexError):
        print("Seleção inválida de veículo.")
        return

    time_str = pedir_hora_viagem()
    apply_traffic_to_city(city, time_str)
    hour = int(time_str.split(":")[0]) 

    pickups = get_pickups(city)
    dropoffs = get_dropoffs(city)

    if not pickups or not dropoffs:
        print("Erro: não há pickups ou dropoffs definidos no city.json.")
        return

    print("\n=== Escolha do ponto de RECOLHA (origem) ===")
    for i, name in enumerate(pickups, start=1):
        print(f"{i:2d} - {name}")
    try:
        p_idx = int(input("\nSelecione o nº do pickup -> ")) - 1
        start = pickups[p_idx]
    except (ValueError, IndexError):
        print("Seleção inválida de pickup.")
        return

    print("\n=== Escolha do ponto de DESTINO ===")
    for i, name in enumerate(dropoffs, start=1):
        print(f"{i:2d} - {name}")
    try:
        d_idx = int(input("\nSelecione o nº do destino -> ")) - 1
        goal = dropoffs[d_idx]
    except (ValueError, IndexError):
        print("Seleção inválida de destino.")
        return

    print(
        f"\nOrigem: {start}  |  Destino: {goal}  |  Veículo: tipo={getattr(vehicle, 'kind', '?')}"
    )

    if _HAS_RUN_ALGORITHM:
        algs = ["ucs", "greedy", "astar", "bfs", "dfs"]
        stats = []

        for alg in algs:
            vcopy = deepcopy(vehicle)
            out = route_with_global_autonomy(
                city,
                start=start,
                goal=goal,
                vehicle=vcopy,
                profile=None,
                alg_name=alg,
                hour=hour,
            )
            path = out.get("path", [])
            t = out.get("g_time", None)
            d = out.get("g_dist", None)
            c = out.get("g_cost", None)
            co2 = out.get("g_emissions", None)
            exp = out.get("expansions", None)

            stats.append(
                {
                    "alg": alg.upper(),
                    "time": t,
                    "dist": d,
                    "cost": c,
                    "co2": co2,
                    "exp": exp,
                    "path": path,
                }
            )

            print(
                f"[{alg.upper()}] expansões={exp} | "
                f"t={fmt(t)} min, "
                f"d={fmt(d)} km, "
                f"€={fmt(c)}, "
                f"CO2={fmt(co2)} g | "
                f"path={path if len(path)<=6 else path[:3]+['...']+path[-2:]}"
            )

            label = "recarregar" if getattr(vcopy, "kind", "") == "ev" else "abastecer"
            stops = out.get("refuel_stops", [])
            print(f"    Paragens para {label}: {stops if stops else 'nenhuma'}")

            legs = out.get("legs", []) or []
            if legs:
                print("    --- Pernas até às paragens ---")
                for j, leg in enumerate(legs, start=1):
                    a0 = leg.get("autonomy_before", None)
                    a1 = leg.get("autonomy_after", None)
                    serv = leg.get("service_min", 0.0)
                    print(
                        f"    {j}) {leg.get('from')} -> {leg.get('to')} | "
                        f"d={fmt(leg.get('dist_km'))} km | "
                        f"t={fmt(leg.get('time_min'))} min | "
                        f"autonomia {fmt(a0)} -> {fmt(a1)} km | "
                        f"+{fmt(serv)} min ({label})"
                    )

            print("    --- Totais ---")
            print(f"    Tempo total: {fmt(out.get('g_time'))} min")
            print(f"    Distância total: {fmt(out.get('g_dist'))} km")
            print(f"    Custo total: {fmt(out.get('g_cost'))} €")
            print(f"    CO2 total: {fmt(out.get('g_emissions'))} g")
            print(f"    Path: {out.get('path', [])}")

        def _best(metric_key):
            vals = [s for s in stats if s[metric_key] is not None]
            if not vals:
                return None

            best_val = min(s[metric_key] for s in vals)
            tol = 0.01 * max(1.0, abs(best_val))
            close = [s for s in vals if abs(s[metric_key] - best_val) <= tol]

            def tiebreak_key(s):
                def safe(x):
                    return float("inf") if x is None else x
                return (
                    safe(s.get("exp")),
                    safe(s.get("dist")),
                    safe(s.get("cost")),
                    s["alg"],
                )

            return min(close, key=tiebreak_key)

        best_time = _best("time")
        best_dist = _best("dist")
        best_cost = _best("cost")
        best_co2 = _best("co2")

        print(MAG + "\n=== Melhor algoritmo por métrica ===" + RESET)
        if best_time:
            print(
                f"Mais rápido (tempo): {best_time['alg']} ({fmt(best_time['time'])} min)"
            )
        if best_dist:
            print(
                f"Menor distância:     {best_dist['alg']} ({fmt(best_dist['dist'])} km)"
            )
        if best_cost:
            print(
                f"Mais barato:         {best_cost['alg']} ({fmt(best_cost['cost'])} €)"
            )
        if best_co2:
            print(
                f"Menos emissões CO2:  {best_co2['alg']} ({fmt(best_co2['co2'])} g)"
            )

    else:
        from .strategies import run_all
        res = run_all(city, start, goal, vehicle)
        print(
            "\nPerfil        | Alg   | tempo(min) | dist(km) | custo(€) | CO2(g) | expansões"
        )
        print("-" * 78)
        for (profile, alg), out in res.items():
            if out:
                print(
                    f"{profile:12s} | {alg:5s} | {out['g_time']:10.1f} | {out['g_dist']:8.2f} | "
                    f"{out['g_cost']:7.2f} | {out['g_emissions']:6.0f} | {out['expansions']:9d}"
                )
            else:
                print(f"{profile:12s} | {alg:5s} |  (sem solução)")

def choose_algorithm():
    print("\n=== Escolha do algoritmo ===")
    algs = {
        "1": ("UCS", "ucs"),
        "2": ("Greedy", "greedy"),
        "3": ("A*", "astar"),
        "4": ("BFS", "bfs"),
        "5": ("DFS", "dfs"),
    }

    for k, (name, _) in algs.items():
        print(f"{k} - {name}")

    opt = input("\nAlgoritmo -> ").strip()
    if opt not in algs:
        print("Algoritmo inválido. A usar UCS.")
        opt = "1"

    name, alg_key = algs[opt]

    def algorithm(city, start, goal, vehicle, profile):
        return route_with_global_autonomy(
            city,
            start=start,
            goal=goal,
            vehicle=vehicle,
            profile=profile,
            alg_name=alg_key,
            hour=9,
        )

    return name, algorithm


def avaliar_algoritmos_com_pedidos_json(city, vehicles):
    """Corre a simulação do dataset (5/10/20/30 pedidos) para vários algoritmos e imprime métricas."""
    if not vehicles:
        print("Erro: nenhum veículo carregado.")
        return

    print("\nQuantos pedidos queres carregar do dataset?")
    print("1 - 5 pedidos")
    print("2 - 10 pedidos")
    print("3 - 20 pedidos")
    print("4 - 30 pedidos")
    opt_n = input("Opção -> ").strip()

    n_requests = 30
    if opt_n in {"1", "5"}:
        n_requests = 5
    elif opt_n in {"2", "10"}:
        n_requests = 10
    elif opt_n in {"3", "20"}:
        n_requests = 20
    elif opt_n in {"4", "30", ""}:
        n_requests = 30
    else:
        print("Opção inválida. A usar 30 pedidos.")
        n_requests = 30

    algs = [
        ("UCS", "ucs"),
        ("Greedy", "greedy"),
        ("A*", "astar"),
        ("BFS", "bfs"),
        ("DFS", "dfs"),
    ]

    print(f"\n=== AVALIAÇÃO (DATASET: {n_requests} pedidos JSON) ===")
    print(f"Ficheiro: {REQUESTS_JSON_PATH}\n")

    results = []
    for name, alg_key in algs:
        def _alg(city_, start, goal, vehicle, profile, _k=alg_key):
            return route_with_global_autonomy(
                city_,
                start=start,
                goal=goal,
                vehicle=vehicle,
                profile=profile,
                alg_name=_k,
                hour=9,
            )

        metrics = run_simulation(
            city,
            vehicles,
            None,
            _alg,
            request_prob=0.0,
            sim_step_seconds=0.0,
            verbose=False,
            seed=42,
            requests_json_path=REQUESTS_JSON_PATH,
            max_dataset_requests=n_requests,
            show_metrics=False,
        )

        results.append((name, metrics))

    def f2(x):
        try:
            return f"{float(x):.2f}"
        except Exception:
            return "n/a"

    print("Alg    | atendidos | nao_atend | resp_med(min) | ocup(%) | custo(€) | CO2(g) | dead_km")
    print("-" * 96)
    for name, m in results:
        occ = (float(m.get("occupancy_rate", 0.0)) * 100.0)
        print(
            f"{name:6s} | "
            f"{int(m.get('served_requests', 0)):8d} | "
            f"{int(m.get('unserved_requests', 0)):8d} | "
            f"{f2(m.get('avg_response_time_min')):12s} | "
            f"{occ:6.1f} | "
            f"{f2(m.get('total_cost_eur')):8s} | "
            f"{f2(m.get('total_emissions_g')):7s} | "
            f"{f2(m.get('dead_km')):7s}"
        )

def main():
    if os.path.exists(CITY_JSON_PATH):
        city = load_city_from_json(CITY_JSON_PATH)
    else:
        city = build_manual_city()

    vehicles = load_vehicles_from_json(VEHICLES_JSON_PATH)

    while True:
        clear_console()
        _print_header()
        opt = input().strip()

        if opt == "1":
            desenhar_grafo_e_mostrar_arestas(city)
            input(MAG + "\n[Enter] para voltar ao menu..." + RESET)

        elif opt == "2":
            comparar_estrategias(city, vehicles)
            input(MAG + "\n[Enter] para voltar ao menu..." + RESET)

        elif opt == "3":
            alg_name, alg_func = choose_algorithm()
            print(f"\nSimulação com {alg_name}")

            print("\nModo de paragem da simulação:")
            print("  1 - Parar após N pedidos aleatórios")
            print("  2 - Parar após X segundos")
            mode = input("Escolha (1/2) -> ").strip()

            max_req = None
            max_secs = None

            if mode == "1":
                try:
                    n_str = input("Número de pedidos aleatórios a gerar -> ").strip()
                    max_req = int(n_str)
                    if max_req <= 0:
                        max_req = 1
                except Exception:
                    max_req = 20
                    print("Valor inválido. A usar 20 pedidos.")

            elif mode == "2":
                try:
                    s_str = input("Duração da simulação em segundos -> ").strip()
                    max_secs = float(s_str)
                    if max_secs <= 0:
                        max_secs = 30.0
                except Exception:
                    max_secs = 30.0
                    print("Valor inválido. A usar 30s.")

            else:
                max_secs = 60.0
                print("Opção inválida. A simulação vai correr 60s por defeito.")

            run_simulation(
                city,
                vehicles,
                None,
                alg_func,
                max_random_requests=max_req,
                max_wall_seconds=max_secs,
                sim_step_seconds=1.0,
            )

            input(MAG + "\n[Enter] para voltar ao menu..." + RESET)

        elif opt == "4":
            avaliar_algoritmos_com_pedidos_json(city, vehicles)
            input(MAG + "\n[Enter] para voltar ao menu..." + RESET)

        elif opt == "0":
            print("Até já!")
            break

        else:
            print("Opção inválida.")
            input(MAG + "\n[Enter] para voltar..." + RESET)


if __name__ == "__main__":
    main()
