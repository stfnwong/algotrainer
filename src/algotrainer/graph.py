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
    """  Node with 2-d co-ordinates. """
    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: Self) -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)


@dataclass
class TaskNodeData(NodeData):
    """ Node which models a task in a project schedule """
    duration: int = 1
    priority: int = 0
    resources: list[str] = field(default_factory=list)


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

    def describe(self, max_nodes: int = 30) -> str:
        kind = ("Directed" if self.directed else "Undirected")
        kind += " weighted" if self.weighted else " unweighted"
        header = (
            f"{kind} graph '{self.name}'\n"
            f"  nodes={self.n_nodes}  edges={self.n_edges}\n"
        )
        lines = [header]
        for v in sorted(self.nodes)[:max_nodes]:
            data  = self.nodes[v]
            label = data.label if data.label != str(v) else str(v)
            nbrs  = self.weighted_neighbours(v)
            if self.weighted:
                nb_str = ", ".join(f"{nb}(w={w:.2g})" for nb, w in nbrs)
            else:
                nb_str = ", ".join(str(nb) for nb, _ in nbrs)
            lines.append(f"  [{v}] {label} → [{nb_str}]")
        if self.n_nodes > max_nodes:
            lines.append(f"  ... ({self.n_nodes - max_nodes} nodes omitted)")
        return "\n".join(lines)

    def __repr__(self) -> str:
        d = "D" if self.directed else "U"
        w = "W" if self.weighted else "U"
        return f"Graph({d}{w}, n={self.n_nodes}, e={self.n_edges}, '{self.name}')"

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
    def to_adjacency_list(self) -> dict[int, list[int]]:
        return {v: self.neighbours(v) for v in self.nodes}

    def to_weighted_adjacency_list(self) -> dict[int, list[tuple[int, float]]]:
        return {v: self.weighted_neighbours(v) for v in self.nodes}

    def to_adjacency_matrix(self) -> list[list[float]]:
        """ 
        Transform to dense matrix form. Unreachable nodes have the value inf, self
        nodes have the value 0
        """

        ids = sorted(self.nodes.keys())
        idx = {v: i for i, v in enumerate(ids)}
        INF = float("inf")
        n = len(ids)
        mat = [[INF] * n for _ in range(n)]

        # Fill diagonal
        for i in range(n):
            mat[i][i] = 0.0

        for src, nbrs in self._adj.items():
            for dst, w in nbrs:
                mat[idx[src]][idx[dst]] = w

        return mat

    def to_edge_list(self) -> list[tuple[int, int, float]]:
        return [(e.src, e.dst, e.weight) for e in self.edges()]

    def to_csr(self) -> tuple[list[int], list[int], list[float]]:
        """
        Return the compressed sparse row representation of the graph.
        
        CSR: (offset, targets, weights)
        Nodes are remapped to 0..n-1 in sorted order

        neighbours of node i: targets[offsets[i] : offsets[i + 1]]
        """

        ids = sorted(self.nodes.keys())
        idx = {v: i for i, v in enumerate(ids)}
        n   = len(ids)

        degree = [len(self._adj.get(ids[i], [])) for i in range(n)]
        offsets = [0] * (n + 1)
        for i in range(n):
            offsets[i + 1] = offsets[i] + degree[i]

        targets = [0] * offsets[n]
        weights = [1.0] * offsets[n]
        cursor  = offsets[:-1][:]

        for i, v in enumerate(ids):
            for nb, w in self._adj.get(v, []):
                targets[cursor[i]] = idx[nb]
                weights[cursor[i]] = w
                cursor[i] += 1

        return offsets, targets, weights

    def as_repr(self, rep: GraphRepresentation | None = None) -> Any:
        rep = rep or self.representation
        if rep == GraphRepresentation.ADJACENCY_LIST:
            return self.to_adjacency_list()
        if rep == GraphRepresentation.WEIGHTED_ADJ:
            return self.to_weighted_adjacency_list()
        if rep == GraphRepresentation.ADJACENCY_MATRIX:
            return self.to_adjacency_matrix()
        if rep == GraphRepresentation.EDGE_LIST:
            return self.to_edge_list()
        if rep == GraphRepresentation.CSR:
            return self.to_csr()

        raise ValueError(f"Unknown representation [{rep}]")


# Private helper functions for graphs 
def _w(weighted: bool, weight_range: tuple[float, float]) -> float:
    return round(random.uniform(*weight_range), 2) if weighted else 1.0


def _seed(seed: int | None = None) -> None:
    if seed is not None:
        random.seed(seed)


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

    @staticmethod
    def random_dag(
        n: int,
        edge_prob: float=0.35,
        weighted: bool = False,
        weight_range: tuple[float, float] = (1.0, 10.0),
        seed: int | None = None
    ) -> Graph:
        """ 
        Generate a random DAG. Edges only go from lower to higher index . 
        The canonical topological order is therefore [0, 1, ..., n-1]
        """

        _seed(seed)
        g = Graph(directed=True, weighted=weighted, name=f"rand_dag(n={n})")
        g.add_nodes(list(range(n)))

        for i in range(n):
            for j in range(i + 1, n):
                if random.random() < edge_prob:
                    g.add_edge(i, j, _w(weighted, weight_range))

        return g

    @staticmethod
    def random_graph(
        n: int,
        edge_prob: float=0.30,
        directed: bool=True,
        weighted: bool=False,
        weight_range: tuple[float, float] = (1.0, 10.0),
        seed: int | None = None
    ) -> Graph:
        """
        Erdos-Renyi G(n, p). May contain cycles
        """

        _seed(seed)
        g = Graph(directed=directed, weighted=weighted, name=f"rand(n={n})")
        g.add_nodes(list(range(n)))

        for i in range(n):
            for j in range(i + 1, n):
                if random.random() < edge_prob:
                    g.add_edge(i, j, _w(weighted, weight_range))

        return g

    @staticmethod
    def layered_dag(
        layer_sizes: list[int],
        edge_prob: float=0.50,
        weighted: bool=False,
        weight_range: tuple[float, float] = (1.0, 10.0),
        seed: int | None = None
    ) -> Graph:
        """
        DAG with explicit layers. Edges only cross from layer i to layer i+1.
        Use for task scheduling, pipeline modelling, course pre-reqs, etc

        layer_sizes = [1, 3, 3, 1] gives a diamond shaped DAG
        """

        _seed(seed)
        g = Graph(directed=True, weighted=weighted, name=f"layered({layer_sizes})")

        layers: list[list[int]] = []
        nid = 0

        # Nodes
        for li, size in enumerate(layer_sizes):
            layer = []
            for _ in range(size):
                g.add_node(nid, NodeData(label=f"L{li}-{nid}"))
                layer.append(nid)
                nid += 1

            layers.append(layer)

        # Edges 
        for i in range(len(layers) - 1):
            for u in layers[i]:
                for v in layers[i + 1]:
                    # Maybe add an edge 
                    if random.random() < edge_prob:
                        g.add_edge(u, v, _w(weighted, weight_range))

        return g

    @staticmethod
    def bipartite(
        n_left: int,
        n_right: int,
        edge_prob: float=0.40,
        weighted: bool=False,
        weight_range: tuple[float, float] = (1.0, 10.0),
        seed: int | None = None
    ) -> Graph:
        """ 
        Bipartite graph 

        Left nodes  : ids 0, ..., n_left - 1   (labels L0, L1, ...)
        Right nodes : ids n_left ... n_left + n_right - 1  (labels R0, R1, ...)
        """

        _seed(seed)
        g = Graph(directed=False, weighted=weighted, name=f"bipartite({n_left},{n_left})")

        # Nodes
        for i in range(n_left):
            g.add_node(i, NodeData(label=f"L{i}"))
        for i in range(n_right):
            nid = n_left + i
            g.add_node(nid, NodeData(label=f"R{i}"))

        # Edges
        for u in range(n_left):
            for v in range(n_left, n_left + n_right):
                if random.random() < edge_prob:
                    g.add_edge(u, v, _w(weighted, weight_range))

        return g

    @staticmethod
    def with_node_data(
        g: Graph,
        factory: Callable[[int], NodeData],
    ) -> Graph:
        for nid in g.nodes:
            g.nodes[nid] = factory(nid)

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



# ==== Generators for leetcode style graphs 
# This a factory class that generates the kinds of graphs that turn up in 
# interview questions.
class StandardGraphs:
    @staticmethod 
    def course_prerequisites() -> Graph:
        """
        DAG - topological sort, cycle detection, longest path 
        Edges: u -> v means "u is a prerequisite for v"
        """

        g = Graph(directed=True, weighted=False, name="course_prerequisites")
        courses = {
            0: "Calculus I", 
            1: "Calculus II", 
            2: "Linear Algebra", 
            3: "Probability", 
            4: "Statistics", 
            5: "ML Foundations", 
            6: "Deep Learning", 
            7: "Optimisation", 
            8: "System Design", 
            9: "Computer Architecture", 
        }

        for nid, name in courses.items():
            g.add_node(nid, NodeData(label=name))

        # TODO: can we randomly generate some solutions later? This solution
        # here is fixed (and so each time we should discover the same)
        for u, v in [(0, 1), (0, 2), (1, 3), (1, 4), (1, 5), (4, 6), (3, 6), (2, 7), (7, 8), (7, 9)]:
            g.add_edge(u, v)

        return g

    @staticmethod
    def city_road_network() -> Graph:
        """ 
        Undirected weighted - use with Diklstra, Prim, Kruskal, A*.
        Spatial node data lets use compute distance based heuristics.
        """

        g = Graph(directed=False, weighted=True, name="city_road_network")
        cities = {
            0: SpatialNodeData(label="London",     x=0.0,  y=0.0),
            1: SpatialNodeData(label="Oxford",     x=-1.0, y=0.5),
            2: SpatialNodeData(label="Cambridge",  x=0.8,  y=0.8),
            3: SpatialNodeData(label="Bristol",    x=-2.5, y=-0.5),
            4: SpatialNodeData(label="Birmingham", x=-1.0, y=1.5),
            5: SpatialNodeData(label="Manchester", x=-1.0, y=1.5),
            6: SpatialNodeData(label="Leeds",      x=-0.5, y=2.8),
            7: SpatialNodeData(label="Sheffield",  x=-0.8, y=3.0),
            8: SpatialNodeData(label="Hull",       x=1.3,  y=2.5),
            9: SpatialNodeData(label="Newcastle",  x=1.2,  y=3.1),
        }

        for nid, data in cities.items():
            g.add_node(nid, data)

        graph_edges = [
            (0, 1, 60), 
            (0, 2, 55), 
            (0, 3, 120), 
            (1, 3, 90), 
            (1, 4, 80),
            (2, 4, 100), 
            (4, 5, 85), 
            (4, 7, 65), 
            (5, 6, 45), 
            (5, 7, 40), 
            (6, 7, 34),
            (7, 8, 56),
            (7, 9, 54),
        ]

        for u, v, w in graph_edges:
            g.add_edge(u, v, float(w))

        return g

    @staticmethod
    def task_pipeline() -> Graph:
        """ 
        Weighted DAG (topological sort with durations)
        TaskNodeData carries duration and priority for scheduling problems
        """

        g = Graph(directed=True, weighted=True, name="task_pipeline")
        tasks = {
            0: TaskNodeData(label="Requirements", duration=3, priority=1),
            1: TaskNodeData(label="Architecture", duration=5, priority=2),
            2: TaskNodeData(label="DB Schema",    duration=2, priority=2),
            3: TaskNodeData(label="Backend API",  duration=8, priority=3),
            4: TaskNodeData(label="Frontend",     duration=6, priority=3),
            5: TaskNodeData(label="Integration",  duration=3, priority=4),
            6: TaskNodeData(label="Testing",      duration=4, priority=4),
            7: TaskNodeData(label="Deployment",   duration=2, priority=5),
        }

        for nid, data in tasks.items():
            g.add_node(nid, data)

        graph_edges = [
            (0, 1, 3),
            (0, 2, 3),
            (1, 3, 5),
            (1, 4, 5),
            (2, 3, 2),
            (3, 5, 8),
            (4, 5, 6),
            (5, 6, 3),
            (6, 7, 4),
        ]

        for u, v, w in graph_edges:
            g.add_edge(u, v, float(w))

        return g


    @staticmethod
    def disconnected(
        n_components: int=3, 
        component_size: int=4,
        seed: int=0,
    ) -> Graph:
        """ 
        Multiple isolated components.
        Useful for BGS/DFS component enumeration, flood fill
        """
        random.seed(seed)
        g = Graph(directed=False, weighted=False, name=f"disconnectd({n_components}x{component_size})")

        for c in range(n_components):
            base = c * component_size
            for i in range(component_size):
                g.add_node(base + i, NodeData(label=f"C{c}x{i}"))
            for i in range(component_size - 1):
                g.add_edge(base + i, base + i + 1)

            if component_size > 2:
                u = base + random.randint(0, component_size - 1)
                v = base + random.randint(0, component_size - 1)
                
                if u != v:
                    g.add_edge(u, v)

        return g
    
    @staticmethod
    def negative_weights(n: int=16) -> Graph:
        """
        Directed weighted with negative edges, no negative cycles. 
        (Bellman-Ford)
        """
        g = Graph(directed=True, weighted=True, name="negative_weights")
        g.add_nodes(list(range(n)))

        graph_edges = [
            (0, 1, 4),
            (0, 2, 2),
            (1, 3, 2),
            (1, 2, -1),
            (2, 3, 5),
            (2, 4, 3),
            (3, 5, 1),
            (4, 5, 2),
            (4, 3, -2),
        ]

        for u, v, w in graph_edges:
            if u < n and v < n:
                g.add_edge(u, v, w)

        return g

    @staticmethod
    def dag_with_cycles_trap() -> Graph:
        """ 
        A directed graph that looks like a DAG but contains a cycle
        """
        g = Graph(directed=True, weighted=False, name="dag_with_cycles_trap")
        g.add_nodes(list(range(6)))

        # Put a cycle [1 -> 2 -> 3 -> 1]
        edges = [
            (0, 1),
            (1, 2),
            (2, 3),
            (3, 4),
            (4, 5),
            (3, 1),
        ]

        for u, v in edges:
            g.add_edge(u, v)

        return g


# ======== Graph verification ======== #
class GraphVerify:
    @staticmethod
    def is_dag(g: Graph) -> bool:
        """ Returns true if and only if g has no directed cycles. """
        ind = g.in_degrees()
        queue = deque(v for v in g.nodes if ind[v] == 0)
        count = 0
        
        while queue:
            u = queue.popleft()
            count += 1

            for v in g.neighbours(u):
                ind[v] -= 1
                if ind[v] == 0:
                    queue.append(v)

        return count == g.n_nodes

    @staticmethod
    def is_connected(g: Graph) -> bool:
        if g.n_nodes == 0:
            return True

        # Just get whatever the first node on the graph is
        start = next(iter(g.nodes))
        visited = {start}
        queue = deque([start])

        while queue:
            u = queue.popleft()
            for v in g.neighbours(u):
                if v not in visited:
                    visited.add(v)
                    queue.append(v)

        return len(visited) == g.n_nodes

    @staticmethod
    def connected_components(g: Graph) -> list[set[int]]:
        """ Return a list of connected components as sets of node ids """
        visited = set()
        components = []

        for start in g.nodes:
            if start in visited:
                continue 

            comp = set()
            queue = deque([start])
            while queue:
                u = queue.popleft()
                if u in visited:
                    continue

                visited.add(u)
                comp.add(u)
                for v in g.neighbours(u):
                    if v not in visited:
                        queue.append(v)

            # We have now visited everything in this component
            components.append(comp)

        return components

    @staticmethod
    def has_negative_cycle(g: Graph) -> bool:
        """ 
        Bellman-Ford n-th pass. 
        Returns true if and only if a negative weight cycle exists
        """
        INF = float("inf")
        dist = {v: INF for v in g.nodes}  
        start = next(iter(g.nodes))  # just pick the "natural" starting point
        
        dist[start] = 0.0
        n = g.n_nodes

        # Keep relaxing edges
        for _ in range(n-1):
            for e in g.edges():
                if dist[e.src] + e.weight < dist[e.dst]:
                    dist[e.dst] = dist[e.src] + e.weight

        # Check for negative weights 
        for e in g.edges():
            if dist[e.src] + e.weight < dist[e.dst]:
                return True

        return False

    @staticmethod
    def topological_order_valid(g: Graph, order: list[int]) -> bool:
        """
        Check that a proposed topplogical ordering is correct.
        Returns True if and only if for every edge (u, v), u appears before v in order
        """

        pos = {v: i for i, v in enumerate(order)}
        for e in g.edges():
            if pos.get(e.src, -1) >= pos.get(e.dst, g.n_nodes):
                return False

        return True
