from algotrainer.graph import (
    Graph,
    GraphFactory, 
    StandardGraphs,
    GraphVerify,
    # Node types
    SpatialNodeData, 
    TaskNodeData,
    reachable_from,
)

from algotrainer.test_utils import make_line, make_triangle


def test_path_node_count():
    assert GraphFactory.path(5).n_nodes == 5


def test_path_edge_count():
    assert GraphFactory.path(5).n_edges == 4


def test_path_is_linear():
    g = GraphFactory.path(4)

    assert g.out_degree(0) == 1
    assert g.out_degree(3) == 0   # <- Sink


def test_path_directed_reachability():
    g = GraphFactory.path(5, directed=True)
    assert reachable_from(g, 0) == {0, 1, 2, 3, 4} 
    assert reachable_from(g, 4) == {4} 


# ==== Test binary tree construction ==== #
def test_tree_node_count():
    for depth in (1, 2, 3, 4):
        g = GraphFactory.binary_tree(depth)
        assert g.n_nodes == 2 ** depth - 1


def test_binary_tree_root_has_two_children():
    g = GraphFactory.binary_tree(3)
    assert g.out_degree(0) == 2


def test_tree_leaves_have_no_children():
    depth = 3
    g = GraphFactory.binary_tree(depth)
    n = g.n_nodes
    leaf_start = n // 2

    for leaf in range(leaf_start, n):
        assert g.out_degree(leaf) == 0


# ==== Test grid construction ==== #
def test_grid_node_count():
    g = GraphFactory.grid(3, 4)
    assert g.n_nodes == (3 * 4)


def test_grid_has_spatial_data():
    g = GraphFactory.grid(2, 2)

    for nid in g.node_ids():
        assert isinstance(g.nodes[nid], SpatialNodeData)


def test_grid_corner_degree_undirected():
    # Corner nodes in a unidirected grid have degree 2 (since edges are 
    # either vertical or horizontal)
    g = GraphFactory.grid(4, 4, directed=False)
    assert g.out_degree(0) == 2


def test_grid_interior_degree_undirected():
    # Interior nodes in a undirected grid have degree 4 as the edges 
    # are connected both horizontally and vertically
    g = GraphFactory.grid(4, 4, directed=False)
    interior = 1 * 4 + 1  # row 1, col 1
    assert g.out_degree(interior) == 4



# ==== Standard graphs ==== #
# Test that we can construct graphs that describe common question patterns

# Course prerequisites
def test_course_prerequisites_is_dag():
    g = StandardGraphs.course_prerequisites()
    assert GraphVerify.is_dag(g)


def test_course_prerequisites_node_count():
    g = StandardGraphs.course_prerequisites()
    assert g.n_nodes == 10


def test_course_prerequisites_calc_i_is_source():
    g = StandardGraphs.course_prerequisites()
    ind = g.in_degrees()
    assert ind[0] == 0


def test_course_prerequisites_comp_arch_is_sink():
    g = StandardGraphs.course_prerequisites()
    assert g.out_degree(9) == 0


# City road network
def test_city_road_network_undirected():
    g = StandardGraphs.city_road_network()
    for nid in g.node_ids():
        assert isinstance(g.nodes[nid], SpatialNodeData)


def test_city_road_network_connected():
    g = StandardGraphs.city_road_network()
    assert GraphVerify.is_connected(g)


# Task pipeline 
def test_task_pipeline_is_dag():
    g = StandardGraphs.task_pipeline()
    assert GraphVerify.is_dag(g)


def test_task_pipeline_has_task_nodes():
    g = StandardGraphs.task_pipeline()
    for nid in g.node_ids():
        assert isinstance(g.nodes[nid], TaskNodeData)


def test_task_pipeline_durations_positive():
    g = StandardGraphs.task_pipeline()
    for nid in g.node_ids():
        assert g.nodes[nid].duration > 0



# ==== GraphVerify tests
# DAG
def test_tag_true_for_line():
    assert GraphVerify.is_dag(make_line(3))


def test_dag_false_for_directed_cycle():
    assert not GraphVerify.is_dag(make_triangle(directed=True))


def test_dag_true_for_single_node():
    g = Graph()
    g.add_node(0)

    assert GraphVerify.is_dag(g)


def test_dag_true_for_empty_graph():
    assert GraphVerify.is_dag(Graph())


def test_dag_true_for_tree():
    assert GraphVerify.is_dag(GraphFactory.binary_tree(3))


def test_dag_false_for_self_loop():
    g = Graph(directed=True)
    g.add_node(0)
    g.add_edge(0, 0)

    assert not GraphVerify.is_dag(g)


# Connected
def test_connected_true_for_line():
    assert GraphVerify.is_connected(GraphFactory.path(5, directed=False))


def test_connected_false_for_disconnected():
    g = Graph(directed=False)
    for i in range(4):
        g.add_node(i)

    g.add_edge(0, 1)
    g.add_edge(2, 3)
    
    assert not GraphVerify.is_connected(g)


def test_connected_true_for_empty():
    assert GraphVerify.is_connected(Graph())


def test_connected_true_for_single_node():
    g = Graph()
    g.add_node(0)

    assert GraphVerify.is_connected(g)


# Negative cycles
def test_no_negative_cycle_for_positive_weights():
    g = StandardGraphs.city_road_network()
    assert not GraphVerify.has_negative_cycle(g)


def test_detects_negative_cycles():
    g = Graph(directed=True, weighted=True)
    g.add_nodes([0, 1, 2])
    g.add_edge(0, 1, 1.0)
    g.add_edge(1, 2, 1.0)
    g.add_edge(2, 0, -3.0)  # cycle 0 -> 1 -> 2 -> 0 has weight -1 

    assert GraphVerify.has_negative_cycle(g)


# Valid topological ordering
def test_topo_valid_for_correct_kahn_order():
    from collections import deque
    
    g = StandardGraphs.course_prerequisites()
    ind = g.in_degrees().copy()
    q = deque(v for v in g.nodes if ind[v] == 0)
    order = []

    while q:
        u = q.popleft()
        order.append(u)
        for v in g.neighbours(u):
            ind[v] -= 1
            if ind[v] == 0:
                q.append(v)

    assert GraphVerify.topological_order_valid(g, order)


def test_topo_invalid_for_wrong_order():
    g = StandardGraphs.course_prerequisites()
    # Reversed order of a correct topological sort must be invalid
    # (since there is at least one edge, the reverse violates it)
    ids = g.node_ids()
    assert not GraphVerify.topological_order_valid(g, list(reversed(ids)))


def test_topo_valid_for_linear_graph():
    g = make_line(4)
    assert GraphVerify.topological_order_valid(g, [0, 1, 2, 3])


def test_topo_invalid_if_edge_violated():
    g = make_line(3)   # 0 -> 1 -> 2 
    # Putting 2 before 1 violates edge 1 -> 2 
    assert not GraphVerify.topological_order_valid(g, [0, 2, 1])
