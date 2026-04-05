from collections import deque
from algotrainer.graph import Graph, StandardGraphs, GraphFactory, GraphRepresentation
from algotrainer.practice import PracticeSession



if __name__ == "__main__":

    # ── 1. Inspect a standard graph ───────────────────────────────
    print("=" * 60)
    print("STANDARD GRAPH: course prerequisites")
    print("=" * 60)
    g = StandardGraphs.course_prerequisites()
    s = PracticeSession(g)
    s.info()

    # ── 2. Implement BFS and run it ───────────────────────────────
    def bfs_levels(graph: Graph, start: int = 0) -> dict[int, int]:
        dist  = {start: 0}
        queue = deque([start])
        while queue:
            u = queue.popleft()
            for v in graph.neighbours(u):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        return dist

    s.run("bfs_from_0", bfs_levels, start=0)

    # ── 3. Implement Kahn's topo sort and validate ─────────────────
    def kahn(graph: Graph) -> list[int] | None:
        ind   = graph.in_degrees()
        queue = deque(v for v in graph.nodes if ind[v] == 0)
        order = []
        while queue:
            u = queue.popleft()
            order.append(u)
            for v in graph.neighbours(u):
                ind[v] -= 1
                if ind[v] == 0:
                    queue.append(v)
        return order if len(order) == graph.n_nodes else None

    s.run("kahn_topo", kahn)
    s.check_topo("kahn_topo")

    # ── 4. Try a generated graph ──────────────────────────────────
    print("\n" + "=" * 60)
    print("GENERATED: layered DAG [1, 3, 3, 1] weighted")
    print("=" * 60)
    g2 = GraphFactory.layered_dag([1, 3, 3, 1], weighted=True, seed=7)
    s2 = PracticeSession(g2)
    s2.info()
    s2.show_repr(GraphRepresentation.EDGE_LIST)

    # ── 5. Weighted road network ──────────────────────────────────
    print("\n" + "=" * 60)
    print("STANDARD GRAPH: city road network — adjacency matrix")
    print("=" * 60)
    g3 = StandardGraphs.city_road_network()
    s3 = PracticeSession(g3)
    s3.show_repr(GraphRepresentation.ADJACENCY_MATRIX)






