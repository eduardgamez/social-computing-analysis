"""Compute the main metrics of a trade graph and export them as CSV, JSON and plots."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import seaborn as sns

from common import CASE_GRAPH, CASE_NAME, RESULTS_DIR, add_distance, load_graph


def plot_degree_distributions(df_metrics: pd.DataFrame, graph_name: str, output_path: Path) -> None:
    """Histograms of the in and out degree, both unweighted and weighted."""

    # Column, title and color of each subplot (first row: exports, second row: imports):
    panels = [
        ("Num_Exports", "Out-degree (number of export partners)", "#d1495b"),
        ("Amount_Exports", "Weighted out-degree (export volume)", "#e76f51"),
        ("Num_Imports", "In-degree (number of import partners)", "#0077b6"),
        ("Amount_Imports", "Weighted in-degree (import volume)", "#219ebc"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(18, 12))
    for ax, (column, title, color) in zip(axes.flat, panels):
        if column.startswith("Num"):
            sns.histplot(data=df_metrics, x=column, discrete=True, kde=True, color=color, alpha=0.8, ax=ax)
            ax.set_xlabel("Number of partners")
        else:
            sns.histplot(data=df_metrics, x=column, bins=30, kde=True, color=color, alpha=0.75, ax=ax)
            ax.set_xlabel("Thousands of USD")
            ax.ticklabel_format(style="sci", axis="x", scilimits=(0, 0))
        ax.set_title(title)
        ax.set_ylabel("Number of countries")
        ax.grid(alpha=0.25)

    fig.suptitle(f"Degree distributions of {graph_name}", fontsize=18, y=1.02)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def plot_path_lengths(distances: list[float], avg_path: float, diameter: float,
                      graph_name: str, output_path: Path) -> None:
    """Histogram of the geodetic path lengths."""

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.histplot(distances, kde=True, color="green", bins=30, edgecolor="black", ax=ax)
    ax.axvline(avg_path, color="red", linestyle="--", label=f"Average: {avg_path:.2f}")
    ax.axvline(diameter, color="orange", linestyle="--", label=f"Diameter: {diameter:.2f}")
    ax.set_title(f"Distribution of geodetic path lengths ({graph_name})")
    ax.set_xlabel("Path length (sum of 1 / trade value)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


@plt.rc_context()  # Restores the plot style at the end, so that it does not affect other scripts.
def graph_metrics_report(graph_path: str | Path, output_dir: str | Path = RESULTS_DIR,
                         graph_name: str = "graph") -> None:
    """
    Read a directed weighted graph and generate a complete metrics report, exporting
    the metrics of each node, the global metrics and the plots to the output directory.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="talk")

    print(f"Loading graph from {graph_path}...")
    graph = load_graph(graph_path)
    add_distance(graph)

    # 1) Degrees: number of partners (unweighted) and volume of trade (weighted):
    print("Calculating degree metrics...")
    df_metrics = pd.DataFrame({
        "Num_Exports": dict(graph.out_degree()),
        "Num_Imports": dict(graph.in_degree()),
        "Amount_Exports": dict(graph.out_degree(weight="weight")),
        "Amount_Imports": dict(graph.in_degree(weight="weight")),
    }).sort_values(by="Amount_Exports", ascending=False, kind="stable")
    average_degrees = df_metrics.mean()
    plot_degree_distributions(df_metrics, graph_name, output_dir / f"{graph_name}_degree_distributions.png")

    # 2) Betweenness centrality and local clustering coefficient of each country:
    print("Calculating betweenness and clustering...")
    df_metrics["Betweenness"] = pd.Series(nx.betweenness_centrality(graph, weight="distance"))
    df_metrics["Local_Clustering"] = pd.Series(nx.clustering(graph))

    # 3) Geodetic paths, calculated in the largest strongly connected component (SCC) because
    # the distance between two countries is only defined if there is a path between them:
    print("Calculating geodetic paths...")
    weak_components = list(nx.weakly_connected_components(graph))
    strong_components = list(nx.strongly_connected_components(graph))
    graph_scc = graph.subgraph(max(strong_components, key=len))

    paths = dict(nx.all_pairs_dijkstra_path_length(graph_scc, weight="distance"))
    distances = [length for source, targets in paths.items()
                 for target, length in targets.items() if source != target]
    eccentricity = {source: max(targets.values()) for source, targets in paths.items()}
    diameter = max(eccentricity.values())
    avg_path = sum(distances) / len(distances)

    df_metrics["Eccentricity"] = pd.Series(eccentricity)
    plot_path_lengths(distances, avg_path, diameter, graph_name, output_dir / f"{graph_name}_geodetic_paths.png")

    # 4) Export the results:
    df_metrics.to_csv(output_dir / f"{graph_name}_node_metrics.csv", index_label="Country")

    global_metrics = {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "density": nx.density(graph),
        "transitivity": nx.transitivity(graph),
        "reciprocity": nx.reciprocity(graph),
        "diameter_scc": diameter,
        "average_geodesic_path_scc": avg_path,
        "average_degrees": average_degrees.to_dict(),
        "components": {
            "num_weak_components": len(weak_components),
            "num_strong_components": len(strong_components),
            "largest_weak_component_size": len(max(weak_components, key=len)),
            "largest_strong_component_size": graph_scc.number_of_nodes(),
        },
    }
    with open(output_dir / f"{graph_name}_global_metrics.json", "w", encoding="utf-8") as f:
        json.dump(global_metrics, f, indent=4)

    print(f"Report generation complete. Check the '{output_dir}' folder.")


if __name__ == "__main__":
    graph_metrics_report(CASE_GRAPH, graph_name=CASE_NAME)
