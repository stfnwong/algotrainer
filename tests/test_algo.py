# Test algorithm contracts
from collections import deque
from algotrainer.graph import Graph, StandardGraphs, GraphFactory, GraphVerify


def _bfs_dist(g: Graph, start: int) -> dict[int, int]:
    # Sample algorithm to get distance by BFS
    dist = {start: 0}
    q = deque([start])

    while q:
        u = q.popleft()
        for v in g.neighbours(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)

    return dist


def _kahn(g: Graph) -> list[int] | None:
    ind = g.in_degrees()
    q = deque(v for v in g.nodes if ind[v] == 0)
    order = []

    while q:
        u = q.popleft()
        order.append(u)

        for v in g.neighbours(u):
            ind[v] -= 1
            if ind[v] == 0:
                q.append(v)

    return order if len(order) == g.n_nodes else None



def test_bfs_distance_source_is_zero():
    g = StandardGraphs.course_prerequisites()
    dist = _bfs_dist(g, 0)
    assert dist[0] == 0


def test_bfs_distance_non_negative():
    g = StandardGraphs.course_prerequisites()
    dist = _bfs_dist(g, 0)
    assert all(d >= 0 for d in dist.values())


def test_bfs_distance_triangle_inequality():
    # For any edge (u, v): dist[v] <= dist[u] + 1
    g = GraphFactory.random_dag(10, seed=5)
    dist = _bfs_dist(g, 0)

    for e in g.edges():
        if e.src in dist and e.dst in dist:
            assert dist[e.dst] <= dist[e.src] + 1


def test_kahn_visits_all_nodes_in_dag():
    g = StandardGraphs.course_prerequisites()
    order = _kahn(g)

    assert order is not None
    assert sorted(order) == sorted(g.node_ids())


def test_kahn_produces_valid_topo_order():
    for seed in range(5):
        g = GraphFactory.random_dag(10, seed=seed)
        order = _kahn(g)

        assert order is not None
        assert GraphVerify.topological_order_valid(g, order)


def test_kahn_returns_none_on_cycle():
    g = StandardGraphs.dag_with_cycles_trap()
    assert _kahn(g) is None



def test_kahn_with_multiple_valid_orderings():
    g = Graph(directed=True)
    # Diamond: 0 -> {1, 2} -> 3
    edges = [(0, 1), (0, 2), (1, 3), (2, 3)]
    for u, v in edges:
        g.add_edge(u, v)

    order = _kahn(g)

    assert order is not None
    assert GraphVerify.topological_order_valid(g, order)
    # [0, 1, 2, 3] and [0, 2, 1, 3] are valid orderings
    assert GraphVerify.topological_order_valid(g, [0, 1, 2, 3])
    assert GraphVerify.topological_order_valid(g, [0, 2, 1, 3])


def test_topo_sources_come_first():
    # All nodes with indegree zero must appear before any nodes they lead to 
    g = StandardGraphs.task_pipeline()
    order = _kahn(g)

    assert order is not None

    ind = g.in_degrees()
    sources = {v for v, d in ind.items() if d == 0}
    source_positions = {v: order.index(v) for v in sources}

    # Every neighbour of a souce must appear after the source 
    for src in sources:
        for nb in g.neighbours(src):
            assert source_positions[src] < order.index(nb)



# ===== Edge cases 
def test_single_node_graph_properties():
    g = Graph()
    g.add_node(0)

    assert g.n_nodes == 1
    assert g.n_edges == 0
    assert g.neighbours(0) == []
    assert g.in_degrees() == {0: 0}

    assert GraphVerify.is_dag(g)
    assert GraphVerify.is_connected(g)


def test_self_loop_in_degree():
    g = Graph(directed=True)
    g.add_node(0)
    g.add_edge(0, 0)

    assert g.in_degrees()[0] == 1
