"""Paths and helpers shared by every script of the project."""

from pathlib import Path

import networkx as nx

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = BASE_DIR / "results"

BACI_VERSION = "V202601"

# Case study used throughout the project: crude oil (HS92 code 270900) in 2024.
CASE_YEAR = 2024
CASE_PRODUCT = 270900
CASE_NAME = "petrol_2024"
CASE_GRAPH = PROCESSED_DIR / f"world_trade_network_{CASE_NAME}.gexf"
CASE_COMMUNITIES = RESULTS_DIR / f"{CASE_NAME}_communities.json"


def load_graph(graph_path: str | Path) -> nx.DiGraph:
    """Read a trade graph from a .gexf file, with a helpful error if it does not exist."""
    graph_path = Path(graph_path)
    if not graph_path.exists():
        raise FileNotFoundError(f"{graph_path} not found. Run src/graph_generation.py first.")
    return nx.read_gexf(graph_path)


def add_distance(graph: nx.DiGraph) -> None:
    """
    Add a 'distance' attribute to every edge, defined as the inverse of its weight.

    Shortest-path algorithms read weights as costs, but a large trade flow means that two
    countries are close, not far apart. The 1e-6 term avoids divisions by zero.
    """
    for _, _, data in graph.edges(data=True):
        data["distance"] = 1 / (data["weight"] + 1e-6)
