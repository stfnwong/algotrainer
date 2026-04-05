from algotrainer.graph import Graph

# ==== Helper functions 
def make_triangle(directed:bool=True, weight:float=1.0) -> Graph:
    # Make a triangular graph [0 -> 1 -> 2 -> 0] or its undirected equivalent
    g = Graph(directed=directed, weighted=(weight != 1.0))
    for i in range(3):
        g.add_node(i)

    g.add_edge(0, 1, weight)
    g.add_edge(1, 2, weight)
    g.add_edge(2, 0, weight)

    return g


def make_line(n: int, directed:bool=True) -> Graph:
    # Make a linear graph [0 -> 1 -> 2 -> ... -> n-1]
    g = Graph(directed=directed)

    for i in range(n):
        g.add_node(i)
    for i in range(n-1):
        g.add_edge(i, i + 1)

    return g

