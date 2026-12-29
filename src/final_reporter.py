"""
Run the whole analysis on the crude oil graph and gather the results in a single report.

Requires data/processed/trade_2024.parquet (see data_processing.py). With --summary-only,
the report is written from the files already available in results/.
"""

import argparse
import json

import pandas as pd

from common import CASE_COMMUNITIES, CASE_GRAPH, CASE_NAME, CASE_PRODUCT, CASE_YEAR, RESULTS_DIR


def run_analysis() -> None:
    """Generate the graph and every partial result."""

    # Imported here so that --summary-only does not need the analysis libraries:
    from graph_communities import graph_communities_report
    from graph_generation import generate_product_graph
    from graph_map_visualization import write_interactive_map
    from graph_metrics import graph_metrics_report
    from random_graphs_comparison import random_graphs_comparison_report

    generate_product_graph(CASE_YEAR, CASE_PRODUCT, CASE_GRAPH.name)
    graph_metrics_report(CASE_GRAPH, graph_name=CASE_NAME)
    random_graphs_comparison_report(CASE_GRAPH, graph_name=CASE_NAME)
    graph_communities_report(CASE_GRAPH, CASE_COMMUNITIES)
    write_interactive_map()


def read_json(filename: str) -> dict:
    return json.loads((RESULTS_DIR / filename).read_text(encoding="utf-8"))


def ranking(df: pd.DataFrame, column: str, template: str, scale: float = 1, top: int = 5) -> str:
    """Text with the countries that have the highest values in a column."""
    values = df[column].nlargest(top) / scale
    return ", ".join(f"{country} ({template.format(value)})" for country, value in values.items())


def write_summary() -> None:
    """Gather the partial results in results/petrol_2024_final_report.md."""

    metrics = read_json(f"{CASE_NAME}_global_metrics.json")
    random_models = read_json(f"{CASE_NAME}_random_models_summary.json")
    communities = read_json(CASE_COMMUNITIES.name)
    nodes = pd.read_csv(RESULTS_DIR / f"{CASE_NAME}_node_metrics.csv", index_col="Country")

    lines = [
        f"# World trade network of crude oil ({CASE_YEAR})",
        "",
        "## Global metrics",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Countries | {metrics['nodes']} |",
        f"| Trade routes | {metrics['edges']} |",
        f"| Density | {metrics['density']:.4f} |",
        f"| Transitivity | {metrics['transitivity']:.4f} |",
        f"| Reciprocity | {metrics['reciprocity']:.4f} |",
        f"| Largest strongly connected component | {metrics['components']['largest_strong_component_size']} |",
        "",
        "## Key countries",
        "",
        f"* **Largest exporters (billion USD):** {ranking(nodes, 'Amount_Exports', '{:.1f}', 1e6)}",
        f"* **Largest importers (billion USD):** {ranking(nodes, 'Amount_Imports', '{:.1f}', 1e6)}",
        f"* **Highest betweenness:** {ranking(nodes, 'Betweenness', '{:.3f}')}",
        "",
        "## Comparison with random models",
        "",
        "| Graph | Average clustering | Average path length |",
        "| --- | --- | --- |",
    ]
    names = {"base_graph": "Crude oil network", "erdos_renyi": "Erdős-Rényi",
             "barabasi_albert": "Barabási-Albert", "watts_strogatz": "Watts-Strogatz"}
    lines += [f"| {name} | {random_models[key]['clustering']:.4f} | {random_models[key]['average_path_length']:.4f} |"
              for key, name in names.items()]

    lines += ["", "## Communities", "", "| Algorithm | Communities | Modularity |", "| --- | --- | --- |"]
    lines += [f"| {name} | {len(result['communities'])} | {result['modularity']:.4f} |"
              for name, result in communities.items()]
    lines.append("")

    output_path = RESULTS_DIR / f"{CASE_NAME}_final_report.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Final report saved at: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary-only", action="store_true", help="do not run the analysis again")
    args = parser.parse_args()

    if not args.summary_only:
        run_analysis()
    write_summary()
