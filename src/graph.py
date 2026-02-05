from dataclasses import dataclass, field
from typing import Dict, Tuple, List, Optional

@dataclass
class Node:
    id: str
    kind: str 
    pos: Optional[Tuple[float, float]] = None 
    attrs: Dict = field(default_factory=dict)

@dataclass
class Edge:
    u: str
    v: str
    distance_km: float
    time_base_min: float
    bidirectional: bool = True
    attrs: Dict = field(default_factory=dict)

class CityGraph:
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.adjacency: Dict[str, List[Tuple[str, Edge]]] = {}

    def add_node(self, node: Node):
        if node.id in self.nodes:
            raise ValueError(f"Nó '{node.id}' já existe")
        self.nodes[node.id] = node
        self.adjacency.setdefault(node.id, [])

    def add_edge(self, edge: Edge):
        if edge.u not in self.nodes or edge.v not in self.nodes:
            raise ValueError("Aresta inclui nós inexistentes")
        self.adjacency.setdefault(edge.u, []).append((edge.v, edge))
        if edge.bidirectional:
            rev = Edge(edge.v, edge.u, edge.distance_km, edge.time_base_min, True, dict(edge.attrs))
            self.adjacency.setdefault(edge.v, []).append((edge.u, rev))

    def get_edge(self, u, v):
        for nb, e in self.adjacency.get(u, []):
            if nb == v:
                return e
        return None

