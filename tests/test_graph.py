# Topology tests for graphs
from algotrainer.graph import Graph
from algotrainer.test_utils import make_line, make_triangle



# ==== Tests 
def test_empty_graph():
    g = Graph()
    assert g.n_nodes == 0
    assert g.n_edges == 0


def test_add_node_increments_count():
    g = Graph()
    g.add_node(0)
    assert g.n_nodes == 1
    g.add_node(1)
    assert g.n_nodes == 2


def test_add_node_idempotent():
    g = Graph()
    g.add_node(0)
    g.add_node(0)
    
    assert g.n_nodes == 1


def test_add_node_auto_creates_on_edge():
    g = Graph()
    g.add_edge(0, 1)

    assert 0 in g.nodes
    assert 1 in g.nodes

    assert g.n_nodes == 2


def test_add_edge_directed_symmetric():
    g = Graph(directed=False)
    g.add_edge(0, 1)

    assert 1 in g.neighbours(0)
    assert 0 in g.neighbours(1)

def test_add_edge_directed_asymmetric():
    g = Graph(directed=True)
    g.add_edge(0, 1)

    assert 1 in g.neighbours(0)
    assert 0 not in g.neighbours(1)


def test_edge_count_directed():
    g = make_triangle(directed=True)

    assert g.n_edges == 3
    assert g.n_nodes == 3


def test_edge_count_undirected():
    # Since this is undirected each add_edge counts as 1 edge even though its 
    # stored twice
    g = make_triangle(directed=False)

    assert g.n_edges == 3
    assert g.n_nodes == 3


def test_has_edge_true():
    g = make_line(3, directed=True)

    assert g.has_edge(0, 1)
    assert g.has_edge(1, 2)


def test_has_edge_false():
    g = make_line(3, directed=True)
    assert not g.has_edge(2, 0)  # Line doesn't have back edge 2 -> 0
    assert not g.has_edge(1, 0)  # Also no back edge 1 -> 0 


def test_remove_node():
    g = make_line(4, directed=True)
    g.remove_node(2)

    assert 2 not in g.nodes
    assert 2 not in g.neighbours(1)


def test_remove_node_updates_edge_count():
    g = make_line(3, directed=True)   # [0 -> 1, 1 -> 2]
    edges_before = g.n_edges

    g.remove_node(1)
    assert g.n_edges == edges_before - 2


def test_remove_edge():
    g = make_triangle()
    g.remove_edge(0, 1)
    assert not g.has_edge(0, 1)  # This edge is removed
    assert g.has_edge(1, 2)      # This edge is untouched


