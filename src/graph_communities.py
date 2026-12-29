"""Detect the communities of a trade graph with Louvain, Girvan-Newman and InfoMap."""

import itertools
import json
from pathlib import Path

import networkx as nx
from infomap import Infomap

from common import CASE_COMMUNITIES, CASE_GRAPH, add_distance, load_graph


def louvain_communities(graph: nx.DiGraph, random_seed: int = 42) -> list[set[int]]:
    """Communities detected by the Louvain algorithm."""
    return nx.community.louvain_communities(graph, seed=random_seed, weight="weight")


def girvan_newman_communities(graph: nx.DiGraph, divisions: int = 20) -> list[set[int]]:
    """Partition with the highest modularity among the first divisions of Girvan-Newman."""

    graph = graph.copy()
    add_distance(graph)

    def heaviest_edge_betweenness(g):
        centrality = nx.edge_betweenness_centrality(g, weight="distance")
        return max(centrality, key=centrality.get)

    partitions = nx.community.girvan_newman(graph, most_valuable_edge=heaviest_edge_betweenness)
    best = max(
        itertools.islice(partitions, divisions),
        key=lambda partition: nx.community.modularity(graph, partition, weight="weight"),
    )
    return list(best)


def infomap_communities(graph: nx.DiGraph) -> list[set[int]]:
    """Communities detected by the InfoMap algorithm (the nodes must be integers)."""

    im = Infomap(silent=True, directed=True, two_level=True)
    for u, v, weight in graph.edges(data="weight"):
        im.add_link(u, v, weight)
    im.run()

    communities = {}
    for node in im.tree:
        if node.is_leaf:
            communities.setdefault(node.module_id, set()).add(node.node_id)
    return list(communities.values())


def graph_communities_report(graph_path: str | Path, output_path: str | Path,
                             gn_divisions: int = 20, random_seed: int = 42) -> None:
    """
    Compare the three algorithms on a graph, and export the modularity
    and the communities found by each one, from the largest to the smallest.
    """
    print(f"Loading graph from {graph_path}...")
    graph = load_graph(graph_path)

    # The nodes are replaced by integers because InfoMap requires them, and because the order of a
    # set of strings changes in each execution, which would make the results not reproducible:
    names = list(graph.nodes())
    graph = nx.convert_node_labels_to_integers(graph)

    algorithms = {
        "Louvain": lambda: louvain_communities(graph, random_seed),
        "Girvan-Newman": lambda: girvan_newman_communities(graph, gn_divisions),
        "InfoMap": lambda: infomap_communities(graph),
    }

    report = {}
    for name, detect in algorithms.items():
        print(f"Detecting {name} communities...")
        partition = detect()
        modularity = nx.community.modularity(graph, partition, weight="weight")
        communities = sorted((sorted(names[node] for node in community) for community in partition),
                             key=lambda community: (-len(community), community))
        report[name] = {"modularity": modularity, "communities": communities}

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    print(f"Report generated successfully. Saved at: {output_path}")


if __name__ == "__main__":
    graph_communities_report(CASE_GRAPH, CASE_COMMUNITIES)
