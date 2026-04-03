import random
import uuid
import math
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Iterator, Optional, Self
from collections import deque


# Node data tpyes 


# Sub-class this to attach domain specific data
@dataclass 
class NodeData:
    label: str = ""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(label={self.label!r})"


@dataclass
class WeightedNodeData(NodeData):
    weight: float = 0.0


@dataclass 
class SpatialNodeData(NodeData):
    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: Self) -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)


@dataclass 
class SpatialNodeData(NodeData):
    """  Node with 2-d co-ordinates. """
    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: Self) -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)



# ==== Representations
# Graphs here are implemented as adjacency lists (dict-of-list implementaton)

class GraphRepresentation(Enum):
    ADJACENCY_LIST = auto()
    WEIGHTED_ADJ = auto()
    ADJACENCY_MATRIX = auto()
    EDGE_LIST = auto()
    CSR = auto()


# ==== Edges 

@dataclass
class Edge:
    src: int
    dst: int 
    weight: float = 1.0
    data: dict = field(default_factory=dict)

    def __repr__(self) -> str:
        w = f" w={self.weight:.2g}" if self.weight != 1.0 else ""
        return f"Edge({self.src} -> {self.dst}{w}"



# ======== Graph ======== #


class Graph: 
    """
    Core Graph class. 

    Nodes are identifed by integer ids. Node payload (label, weights, etc) live
    in self.nodes[id]
    """

    def __init__(
        self,
        directed: bool = True,
        weighted: bool = False,
        representation: GraphRepresentation = GraphRepresentation.ADJACENCY_LIST,
        name: str = str(uuid.uuid4())
    ):
        self.directed = directed
        self.weighted = weighted
        self.representation = representation
        self.name = name

        self.nodes: dict[int, NodeData] = {}
        # adj[u] = list of (v, weight)
        self._adj: dict[int, list[tuple[int, float]]] = {}
        self._n_edges = 0

    def add_node(self, node_id: int, data: NodeData | None = None) -> int:
        # TODO: do we want re-write by default behaviour?
        if node_id not in self.nodes:
            self.nodes[node_id] = data or NodeData(label=str(node_id))
            self._adj[node_id] = []

        return node_id

    def add_nodes(
        self,
        node_ids: list[int],
        data_factory: Callable[[int], NodeData] | None = None,
    ) -> None:
        for nid in node_ids:
            self.add_node(nid, data_factory(nid) if data_factory else None)

    def remove_node(self, node_id: int) -> None:
        self.nodes.pop(node_id, None)
        removed = len(self._adj.pop(node_id, []))
        self._n_edges -= removed

        for nbrs in self._adj.values():
            before = len(nbrs)
            nbrs[:] = [(v, w) for v, w in nbrs if v != node_id]
            self._n_edges -= before - len(nbrs)


    def add_edge(self, src: int, dst: int, weight: float = 1.0) -> None:
        self.add_node(src)
        self.add_node(dst)
        self._adj[src].append((dst, weight))
        self._n_edges += 1

        if not self.directed:
            self._adj[dst].append((src, weight))

    def remove_edge(self, src: int, dst: int) -> None:
        before = len(self._adj.get(src, []))
        self._adj[src] = [(v, w) for v, w in self._adj.get(src, []) if v != dst]
        self._n_edges -= before - len(self._adj[src])

        if not self.directed:
            before = len(self._adj.get(dst, []))
            self._adj[dst] = [(v, w) for v, w in self._adj.get(dst, []) if v != src]
            self._n_edges -= before - len(self._adj[dst])

    def has_edge(self, src: int, dst: int) -> bool:
        return any(v == dst for v, _ in self._adj.get(src, []))

    # ==== Access neighbours 
    def neighbours(self, node_id: int) -> list[int]:
        return [v for v, _ in self._adj.get(node_id, [])]

    def weighted_neighbours(self, node_id: int) -> list[tuple[int, float]]:
        return list(self._adj.get(node_id, []))

    def edges(self) -> Iterator[Edge]:
        seen: set[tuple[int, int]] = set()

        for src, nbrs in self._adj.items():
            for dst, w in nbrs:
                key = (src, dst) if self.directed else (min(src, dst), max(src, dst))

                if key not in seen:
                    seen.add(key)
                    yield Edge(src, dst, w)

    # ==== Degree helpers
    def out_degree(self, node_id: int) -> int:
        return len(self._adj.get(node_id, []))

    def in_degree(self, node_id: int) -> int:
        return sum(1 for nbrs in self._adj.values() for v, _ in nbrs if v == node_id)

    def in_degrees(self) -> dict[int, int]:
        """
        O(V+E) bulk in-degree computation (ie: Kahn's algorithm)
        """

        ind = {v: 0 for v in self.nodes}
        for nbrs in self._adj.values():
            for dst, _ in nbrs:
                ind[dst] += 1

        return ind

    # ==== Basic graph properties
    @property
    def n_nodes(self) -> int:
        return len(self.nodes)

    @property
    def n_edges(self) -> int:
        return self._n_edges

    def node_ids(self) -> list[int]:
        return sorted(self.nodes.keys())

    # ==== TODO: representations
    # These are functions that transform one graph representation to another



# Private helper functions for graphs 
def _w(weighted: bool, weight_range: tuple[float, float]) -> float:
    return round(random.uniform(*weight_range), 2) if weighted else 1.0

# TODO: put a static counter here so that we always generated nodes with 
# increasing node_ids?
class GraphFactory:
    """
    Namespace for static factory functions that return common graph shapes.
    These return graph objects with nodes attached.
    """

    @staticmethod 
    def path(
        n: int,
        directed: bool = True,
        weighted: bool = False,
        weight_range: tuple[float, float] = (1.0, 10.0),
    ) -> Graph:
        """ Makes a linear chain path from [0 -> 1 -> ... -> n-1] """
        # TODO: do we want UUIDs here?
        g = Graph(directed=directed, weighted=weighted, name=f"path(n={n})")
        g.add_nodes(list(range(n)))

        for i in range(n - 1):
            g.add_edge(i, i + 1, _w(weighted, weight_range))

        return g

    @staticmethod
    def cycle(
        n: int,
        directed: bool=True,
        weighted: bool=False,
        weight_range: tuple[float, float] = (1.0, 10.0)
    ) -> Graph:
        """ Makes a ring [0 -> 1 -> ... -> n-1 -> 0] """
        g = GraphFactory.path(n, directed, weighted, weight_range)
        g.name = f"cycle(n={n})"
        g.add_edge(n-1, 0, _w(weighted, weight_range))

        return g

    @staticmethod
    def complete(
        n: int,
        directed: bool = False,
        weighted: bool = False,
        weight_range: tuple[float, float] = (1.0, 10.0)
    ) -> Graph:
        """ Every pair of distinct nodes connected """

        g = Graph(directed=directed, weighted=weighted, name=f"K{n}")
        g.add_nodes(list(range(n)))

        for i in range(n):
            for j in range(n):
                if directed and i != j:
                    g.add_edge(i, j, _w(weighted, weight_range))
                elif not directed and i < j:
                    g.add_edge(i, j, _w(weighted, weight_range))

        return g

    @staticmethod
    def binary_tree(
        depth: int,
        weighted: bool = False,
        weight_range: tuple[float, float] = (1.0, 10.0)
    ) -> Graph:
        """"
        Complete binary tree. 
            - Root = 0, 
            - left child of i = 2i + i
            - right child of i = 2i + 2
            - n = 2**depth - 1 

        """

        n = 2 ** depth - 1
        g = Graph(directed=True, weighted=weighted, name=f"bintree(depth={depth})")
        g.add_nodes(list(range(n)))

        for i in range(n):
            l = 2*i+1
            r = 2*i+2
            if l < n:
                g.add_edge(i, l, _w(weighted, weight_range))
            if r < n:
                g.add_edge(i, r, _w(weighted, weight_range))
        
        return g

    @staticmethod
    def grid(
        rows: int,
        cols: int,
        directed: bool = False,
        weighted: bool = False,
        weight_range: tuple[float, float] = (1.0, 10.0),
    ) -> Graph:
        """
        Graph of a 2-d grid. Node id  = (row * n_cols + col)
        SpatialNodeData is attached to every node
        """

        g = Graph(
            directed=directed,
            weighted=weighted,
            name=f"grid({rows}x{cols})"
        )

        # Add spatial data 
        for r in range(rows):
            for c in range(cols):
                nid = r * cols + c
                g.add_node(nid, SpatialNodeData(label=f"({r},{c})", x=float(c), y=float(r)))

        # Add edges
        for r in range(rows):
            for c in range(cols):
                nid = r * cols + c
                if c + 1 < cols:
                    g.add_edge(nid, nid + 1, _w(weighted, weight_range))
                if r + 1 < rows:
                    g.add_edge(nid, nid + cols, _w(weighted, weight_range))

        return g






# ==== Graph utils 

def reachable_from(g: Graph, start: int) -> set[int]:
    """BFS reachability — used in several tests."""
    visited = {start}
    q = deque([start])

    while q:
        u = q.popleft()
        for v in g.neighbours(u):
            if v not in visited:
                visited.add(v)
                q.append(v)

    return visited
