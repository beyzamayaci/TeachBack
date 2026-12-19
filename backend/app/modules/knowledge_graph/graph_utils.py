"""Pure graph helpers built on NetworkX (no database access, easy to unit-test)."""
from collections.abc import Iterable

import networkx as nx

PREREQUISITE = "prerequisite"


def build_prerequisite_graph(edges: Iterable[tuple[int, int, str]], concept_ids: Iterable[int] = ()) -> nx.DiGraph:
    """Directed graph of prerequisite edges only: source -> target means 'source before target'."""
    graph = nx.DiGraph()
    graph.add_nodes_from(concept_ids)
    for source, target, relation_type in edges:
        if relation_type == PREREQUISITE:
            graph.add_edge(source, target)
    return graph


def would_create_cycle(graph: nx.DiGraph, source: int, target: int) -> bool:
    """True if adding source -> target to the graph would close a cycle."""
    if source == target:
        return True
    return source in graph and target in graph and nx.has_path(graph, target, source)


def prerequisite_order(graph: nx.DiGraph, difficulty: dict[int, int]) -> list[int]:
    """Concept ids in a stable prerequisite order (easier and older concepts first among equals).

    If the data contains a cycle (it should not), the ids fall back to difficulty and id order.
    """
    try:
        return list(nx.lexicographical_topological_sort(graph, key=lambda n: (difficulty.get(n, 1), n)))
    except nx.NetworkXUnfeasible:
        return sorted(graph.nodes, key=lambda n: (difficulty.get(n, 1), n))
