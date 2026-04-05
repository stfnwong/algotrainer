import time
from typing import Any, Callable
from algotrainer.graph import Graph, GraphRepresentation, GraphVerify



class PracticeSession:
    """
    Wrap a graph for interactive algorithm practice. 

    Usage:
        ```python
        session = PracticeSession(StandardGraph.grap_generator_function)
        session.info()

        result = session.run("run name", my_solution_fn)  # Run your solution
        session.check("run name", expected_result)        # Validate
        ```

    """

    def __init__(
        self,
        graph: Graph,
        name: str = ""
    ):
        self.graph = graph
        self.name = name or graph.name
        self._log:   list[dict] = []
        self._store: dict[str, Any] = {}


    # Inspection
    def info(self) -> str:
        """ Print structural summary of the graph """ 
        out = [self.graph.describe()]
        out.append("\n")
        out.append(f"  is_dag:         {GraphVerify.is_dag(self.graph)}")
        out.append(f"  is_connected:   {GraphVerify.is_connected(self.graph)}")

        comps = GraphVerify.connected_components(self.graph)
        out.append(f"  components:     {len(comps)}")
        if self.graph.weighted:
            out.append(f"  negative_cycle: {GraphVerify.has_negative_cycle(self.graph)}")
        ind = self.graph.in_degrees()
        sources = [v for v, d in ind.items() if d == 0]
        sinks   = [v for v in self.graph.nodes if self.graph.out_degree(v) == 0]
        out.append(f"  sources (in=0): {sources}")
        out.append(f"  sinks (out=0):  {sinks}")

        return "\n".join(out)

    # TODO: go back and implement representation, then add show_repr() here
    def show_repr(self, rep: GraphRepresentation) -> str:
        """Print the graph in any representation."""

        out = []
        data = self.graph.as_repr(rep)
        out.append(f"\n── {rep.name} ──")
        if rep in (GraphRepresentation.ADJACENCY_LIST, GraphRepresentation.WEIGHTED_ADJ):
            for k, v in data.items():
                label = self.graph.nodes[k].label
                out.append(f"  {k} ({label}): {v}")
        elif rep == GraphRepresentation.ADJACENCY_MATRIX:
            ids = sorted(self.graph.nodes)
            labels = [self.graph.nodes[v].label for v in ids]
            out.append("  " + "  ".join(f"{l:>8}" for l in labels))
            for i, row in enumerate(data):
                out.append(f"  {labels[i]:>8}  " + "  ".join(
                    f"{'∞':>8}" if v == float("inf") else f"{v:>8.1f}"
                    for v in row
                ))
        elif rep == GraphRepresentation.EDGE_LIST:
            for u, v, w in data:
                out.append(f"  ({u}, {v}, {w:.2g})")
        elif rep == GraphRepresentation.CSR:
            offsets, targets, weights = data
            out.append(f"  offsets: {offsets}")
            out.append(f"  targets: {targets}")
            out.append(f"  weights: {[round(w,2) for w in weights]}")

        return "\n".join(out)

    def swap_repr(self, rep: GraphRepresentation) -> None:
        self.graph.representation = rep 
        print(f"Representation set to {rep}")

    # ======== Running algorithms ======== #
    def run(
        self,
        name: str,
        fn: Callable,
        *args, 
        **kwargs
    ) -> Any:
        """ 
        Run fn(graph, *args, **kwargs), time it, store and display the result.
        The graph is always the first argument passed to fn.
        """

        t0     = time.perf_counter()
        result = fn(self.graph, *args, **kwargs)
        ms     = (time.perf_counter() - t0) * 1000

        # Save results of this run
        self._store[name] = result
        entry = {"name": name, "result": result, "ms": ms}
        self._log.append(entry)

        print(f"\n── {name}  ({ms:.3f} ms) ──")
        print(f"  {result}")

        return result

    def check(self, name: str, expected: Any) -> bool:
        """ 
        Compared stored result for "name" against expected. 
        For checking topological order use check_topo() instead.
        """

        result = self._store.get(name)
        if result is None:
            print(f"No result stored for [{name}] - call run({name}, solution_fn) first")
            return False

        ok = result == expected
        last_log = self._log[-1]
        if ok:
            print(f" PASS: got result {result!r} in {last_log['ms']:.3f}ms")
        else:
            print(f" FAIL: \nexpected {expected!r}\n     got {result!r} \nin {last_log['ms']:.3f}ms")

        return ok

    def check_topo(self, name: str) -> bool:
        """
        Validate a stored topological ordering against the graph structure. 
        """

        order = self._store.get(name)
        if order is None:
            print(f"No result stored for [{name}]")
            return False

        ok = GraphVerify.topological_order_valid(self.graph, order)
        if ok:
            print(f"  {name}: valid topological order")
        else:
            print(f"  {name}: INVALID — some edge (u,v) has u after v")

        return ok


    def history_log(self) -> str:
        """ Format a string summary of all runs in this session """
        out = []

        if not self._log:
            out.append("No runs yet")
            return "\n".join(out)

        out.append(f"\n{'Algorithm':<24} {'Time (ms)':>10}  Result")
        out.append("─" * 60)
        for e in self._log:
            r = str(e["result"])
            if len(r) > 40:
                r = r[:37] + "…"
            out.append(f"  {e['name']:<22} {e['ms']:>10.3f}  {r}")

        return "\n".join(out)

    def history(self) -> None:
        print(self.history_log())


