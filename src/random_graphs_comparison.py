"""Compare a trade graph with the Erdős-Rényi, Barabási-Albert and Watts-Strogatz models."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from common import CASE_GRAPH, CASE_NAME, RESULTS_DIR, load_graph


def giant_component(graph: nx.Graph) -> nx.Graph:
    """Return a copy of the largest connected component of an undirected graph."""
    return graph.subgraph(max(nx.connected_components(graph), key=len)).copy()


def path_lengths(graph: nx.Graph) -> list[int]:
    """Distances between all pairs of nodes (excluding the distance to itself)."""
    return [length for source, targets in nx.all_pairs_shortest_path_length(graph)
            for target, length in targets.items() if source != target]


def summarize(graph: nx.Graph) -> dict:
    """Metrics used to compare the graphs."""
    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "clustering": nx.average_clustering(graph),
        "average_path_length": nx.average_shortest_path_length(graph),
    }


def plot_comparison(graph: nx.Graph, models: dict[str, nx.Graph], graph_name: str, output_path: Path) -> None:
    """Matrix of histograms: each row is a metric and each column a random model."""

    # Name, function that extracts the values, axis label and color of each metric:
    metrics = [
        ("degree", lambda g: [k for _, k in g.degree()], "Degree (k)", "#ff7f0e"),
        ("clustering", lambda g: list(nx.clustering(g).values()), "Local clustering coefficient (C)", "#2ca02c"),
        ("path", path_lengths, "Geodetic length (L)", "#d62728"),
    ]

    fig, axes = plt.subplots(len(metrics), len(models), figsize=(20, 18))
    fig.suptitle(f"Distribution analysis: {graph_name} vs random models", fontsize=18, fontweight="bold", y=0.96)

    for row, (metric, extract, label, color) in enumerate(metrics):
        original = extract(graph)
        for col, (model_name, model) in enumerate(models.items()):
            ax = axes[row, col]
            values = extract(model)

            # Same bins for both histograms, so that they are comparable:
            low, high = min(original + values), max(original + values)
            if metric == "path":
                bins = [length - 0.5 for length in range(1, high + 2)]
            else:
                bins = [low + (high - low) * i / 25 for i in range(26)]

            ax.hist(original, bins=bins, alpha=0.5, density=True, label="Original", color="#1f77b4")
            ax.hist(values, bins=bins, alpha=0.5, density=True, label="Model", color=color)
            ax.set_xlabel(label)
            ax.legend()
            if metric == "degree":
                ax.set_yscale("log")
            if row == 0:
                ax.set_title(model_name, fontsize=14, pad=15)
            if col == 0:
                ax.set_ylabel("Probability density", fontweight="bold")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def random_graphs_comparison_report(graph_path: str | Path, output_dir: str | Path = RESULTS_DIR,
                                    graph_name: str = "graph", ws_rewire_prob: float = 0.1,
                                    random_seed: int = 42) -> None:
    """
    Compare a real graph with three random models of the same size, and export
    the distributions and a summary of the metrics to the output directory.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1) The classic random models are undirected and unweighted, so our graph
    # is converted accordingly, considering only its giant component:
    print(f"Loading graph from {graph_path}...")
    graph = giant_component(nx.Graph(load_graph(graph_path)))
    n = graph.number_of_nodes()
    m = graph.number_of_edges()
    k_avg = 2 * m / n  # Average degree.

    # 2) Parameters that give each model approximately the same average degree:
    p_er = k_avg / (n - 1)
    m_ba = max(round(m / n), 1)
    k_ws = max(round(k_avg) // 2 * 2, 2)  # Watts-Strogatz needs an even number of neighbors.

    models = {
        "Erdős-Rényi": giant_component(nx.erdos_renyi_graph(n, p_er, seed=random_seed)),
        "Barabási-Albert": nx.barabasi_albert_graph(n, m_ba, seed=random_seed),
        "Watts-Strogatz": giant_component(nx.watts_strogatz_graph(n, k_ws, ws_rewire_prob, seed=random_seed)),
    }

    # 3) Compare the distributions:
    print("Comparing the distributions...")
    plot_comparison(graph, models, graph_name, output_dir / f"{graph_name}_random_models_distributions.png")

    # 4) Export the summary:
    summary = {
        "graph_name": graph_name,
        "base_graph": {"average_degree": k_avg, **summarize(graph)},
        "erdos_renyi": {"p": p_er, **summarize(models["Erdős-Rényi"])},
        "barabasi_albert": {"m": m_ba, **summarize(models["Barabási-Albert"])},
        "watts_strogatz": {"k": k_ws, "p": ws_rewire_prob, **summarize(models["Watts-Strogatz"])},
    }
    with open(output_dir / f"{graph_name}_random_models_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)

    print(f"Report generation complete. Check the '{output_dir}' folder.")


if __name__ == "__main__":
    random_graphs_comparison_report(CASE_GRAPH, graph_name=CASE_NAME)
