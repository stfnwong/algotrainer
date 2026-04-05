from collections import deque
from algotrainer.graph import Graph, StandardGraphs
from algotrainer.practice import PracticeSession


def _kahn(graph: Graph) -> list[int] | None:
    # Reference Kahn implementation for unit tests
    ind = graph.in_degrees()
    q = deque(v for v in graph.nodes if ind[v] == 0)
    order = []

    while q:
        u = q.popleft()
        order.append(u)
        for v in graph.neighbours(u):
            ind[v] -= 1
            if ind[v] == 0:
                q.append(v)

    return order if len(order) == graph.n_nodes else None


def test_run_results_result():
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)

    result = s.run("kahn", _kahn)
    
    assert result is not None
    assert len(result) == g.n_nodes


def test_run_stores_result():
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)
    result = s.run("kahn", _kahn)

    assert result is not None
    assert s.check_topo("kahn")


def test_topo_passes_valid_order():
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)
    s.run("kahn", _kahn)

    assert s.check_topo("kahn") is True


def test_check_topo_fails_missing_result():
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)
    s.run("kahn", _kahn)

    assert s.check_topo("some other thing") is False


def test_check_topo_fails_cycle_result():
    # If we return None (cycle detected) ensure that check_topo() returns False
    g = StandardGraphs.dag_with_cycles_trap()
    s = PracticeSession(g)
    s.run("kahn_on_cycle", _kahn)

    assert s.check_topo("kahn_on_cycle") is False


def test_check_equal_values():
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)

    # TODO: something odd about edges in StandardGraphs
    def bfs_dist(graph: Graph) -> dict:
        dist = {0: 0}
        q = deque([0])

        while q:
            u = q.popleft()
            for v in graph.neighbours(u):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)

        return dist

    s.run("bfs", bfs_dist)
    # Check that node 0 is distance 0 from itself
    exp_dist = {0: 0, 1: 1, 2: 1, 3: 2, 4: 1, 5: 1, 6: 3, 7: 2, 8: 3, 9: 3}
    assert s.check("bfs", exp_dist)


