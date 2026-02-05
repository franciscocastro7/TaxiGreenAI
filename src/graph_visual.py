from typing import Dict, Tuple
import math
import matplotlib.pyplot as plt

def _layout_positions_if_missing(nodes: Dict[str, "Node"]) -> Dict[str, Tuple[float, float]]:
    have_all = all(n.pos is not None for n in nodes.values())
    if have_all:
        return {nid: n.pos for nid, n in nodes.items()}

    ids = list(nodes.keys())
    k = len(ids)
    R = 10.0
    pos = {}
    for i, nid in enumerate(ids):
        ang = 2 * math.pi * i / max(1, k)
        pos[nid] = (R * math.cos(ang), R * math.sin(ang)) if nodes[nid].pos is None else nodes[nid].pos
    return pos

def draw_city_graph(city, with_labels=True, save_path=None, show=True):
    pos = _layout_positions_if_missing(city.nodes)

    color_map = {
        'pickup': '#2ecc71',        
        'dropoff': '#e74c3c',       
        'service_area': '#f39c12',  
        'fuel': '#9b59b6',          
        'charging': '#3498db'       
    }

    default_color = '#95a5a6'

    fig, ax = plt.subplots(figsize=(12, 10))  

    drawn = set()
    for u, nbrs in city.adjacency.items():
        for v, e in nbrs:
            key = tuple(sorted((u, v))) if e.bidirectional else (u, v)
            if key in drawn:
                continue
            drawn.add(key)
            x = [pos[u][0], pos[v][0]]
            y = [pos[u][1], pos[v][1]]
            plt.plot(x, y, linewidth=1)

    for kind in set(n.kind for n in city.nodes.values()):
        nodes_of_kind = [nid for nid, n in city.nodes.items() if n.kind == kind]
        xs = [pos[nid][0] for nid in nodes_of_kind]
        ys = [pos[nid][1] for nid in nodes_of_kind]
        color = color_map.get(kind, default_color)
        plt.scatter(xs, ys, s=400, c=color, label=kind, zorder=2, edgecolors='white', linewidth=1.5)
    

    if with_labels:
        for nid in city.nodes:
            x, y = pos[nid]
            plt.text(x, y, f" {nid}", fontsize=9, ha="left", va="center")

    ax.axis("equal")
    ax.set_title("Grafo da Cidade", fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3)
    
    ax.legend(
        loc='upper center',
        bbox_to_anchor=(0.5, -0.05),
        ncol=5,
        frameon=True,
        framealpha=0.9,
        fontsize=10,
        edgecolor='black'
    )
    
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, bbox_inches="tight", dpi=150)
    if show:
        plt.show()
    plt.close()