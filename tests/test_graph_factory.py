from algotrainer.graph import GraphFactory, reachable_from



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
