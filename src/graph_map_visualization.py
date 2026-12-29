"""Draw a trade graph on a world map: figures for the notebooks and the interactive page."""

import json
from functools import lru_cache
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go

from common import (
    BACI_VERSION,
    CASE_COMMUNITIES,
    CASE_GRAPH,
    CASE_PRODUCT,
    CASE_YEAR,
    DATA_DIR,
    PROCESSED_DIR,
    RESULTS_DIR,
    load_graph,
)

COORDS_URL = (
    "https://gist.githubusercontent.com/tadast/8827699/raw/"
    "3cd639fa34eec5067080a61c69e3ae25e3076abb/countries_codes_and_coordinates.csv"
)
NODE_COLOR = "rgba(211, 47, 47, 0.8)"  # Red.
EDGE_COLOR = "rgba(30, 136, 229, 0.4)"  # Blue.
MAX_ROUTES = 2000  # Largest routes sent to the interactive map.


@lru_cache(maxsize=1)
def load_coordinates() -> dict[str, tuple[float, float]]:
    """Download the average (longitude, latitude) of each country, indexed by ISO3 code."""

    columns = ["Alpha-3 code", "Longitude (average)", "Latitude (average)"]
    df = pd.read_csv(COORDS_URL, usecols=columns, dtype="string")[columns]

    # The values are wrapped in quotes and spaces, and some countries appear more than once:
    df = df.apply(lambda col: col.str.replace('"', "", regex=False).str.strip())
    df = df.drop_duplicates("Alpha-3 code", keep="last")
    coords = {iso3: (float(lon), float(lat)) for iso3, lon, lat in df.itertuples(index=False)}
    coords["S19"] = coords["TWN"]  # BACI includes Taiwan as "Other Asia, not elsewhere specified".
    return coords


def filter_routes(graph: nx.DiGraph, threshold: float = 0, top_n: int | None = None) -> nx.DiGraph:
    """Keep only the top_n largest routes or, if top_n is None, those above the threshold."""

    edges = graph.edges(data=True)
    if top_n is not None:
        edges = sorted(edges, key=lambda edge: edge[2]["weight"], reverse=True)[:top_n]
    else:
        edges = [edge for edge in edges if edge[2]["weight"] > threshold]
    return nx.DiGraph(edges)


def build_map_figure(graph: nx.DiGraph, title: str = "", communities: dict[str, int] | None = None,
                     min_size: float = 3, colorscale: str = "Turbo") -> go.Figure:
    """
    Draw every route and country of the graph on a world map.
    If communities ({country: community id}) is given, the countries are colored accordingly.
    """
    coords = load_coordinates()

    # 1) Trade routes (None separates one line from the next):
    edge_lon, edge_lat = [], []
    for u, v in graph.edges():
        if u in coords and v in coords:
            edge_lon += [coords[u][0], coords[v][0], None]
            edge_lat += [coords[u][1], coords[v][1], None]

    # 2) Countries, sized by their total exports in the filtered network:
    nodes = [node for node in graph.nodes() if node in coords]
    exports = [graph.out_degree(node, weight="weight") for node in nodes]
    text = [f"{node}<br>Exports (M USD): {value / 1000:.1f}" for node, value in zip(nodes, exports)]
    marker = dict(
        size=[max(value / 800000, min_size) for value in exports],
        sizemode="area",
        color=NODE_COLOR,
        line=dict(width=1, color="black"),
    )

    if communities:
        marker.update(
            color=[communities[node] for node in nodes],
            colorscale=colorscale,
            showscale=True,
            colorbar=dict(title="Community"),
        )
        text = [f"{label}<br>Community: {communities[node]}" for node, label in zip(nodes, text)]

    # 3) Build the figure:
    fig = go.Figure([
        go.Scattergeo(lon=edge_lon, lat=edge_lat, mode="lines", hoverinfo="none",
                      line=dict(width=0.8, color=EDGE_COLOR)),
        go.Scattergeo(lon=[coords[node][0] for node in nodes], lat=[coords[node][1] for node in nodes],
                      mode="markers", hoverinfo="text", text=text, marker=marker),
    ])
    fig.update_layout(
        title_text=title,
        showlegend=False,
        geo=dict(
            showland=True,
            landcolor="rgb(243, 243, 243)",
            countrycolor="rgb(204, 204, 204)",
            showocean=True,
            oceancolor="rgb(230, 240, 255)",
            projection_type="equirectangular",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )
    return fig


def visualize_map_graph(input_filename: str, threshold: float = 500000, title: str = "",
                        communities: dict[str, int] | None = None, min_size: float = 3,
                        colorscale: str = "Turbo", top_n: int | None = None) -> go.Figure:
    """
    Read a .gexf graph from data/processed/ and draw its main routes on a world map (for the notebooks).
    If top_n is given, keeps only the top_n largest routes instead of filtering by threshold.
    """
    graph = filter_routes(load_graph(PROCESSED_DIR / input_filename), threshold, top_n)
    suffix = f"Top {top_n} routes" if top_n is not None else f"> {threshold / 1000:g}M USD"
    return build_map_figure(graph, f"{title} ({suffix})", communities, min_size, colorscale)


def build_map_data(graph: nx.DiGraph, year: int, product: int, title: str) -> dict:
    """Data that the interactive map needs to draw a graph: its largest routes and their countries."""

    # Some ISO3 codes are repeated for former countries (e.g. West Germany), listed after the current one:
    names = pd.read_csv(DATA_DIR / f"country_codes_{BACI_VERSION}.csv").drop_duplicates("country_iso3")
    names = names.set_index("country_iso3")["country_name"]
    coords = load_coordinates()
    graph = filter_routes(graph, top_n=MAX_ROUTES)

    countries = {}
    for iso3 in graph.nodes():
        lon, lat = coords.get(iso3, (None, None))
        countries[iso3] = {"name": names.get(iso3, iso3), "lon": lon, "lat": lat}
    routes = sorted(graph.edges(data="weight"), key=lambda route: route[2], reverse=True)
    return {"title": title, "year": year, "product": product, "countries": countries, "routes": routes}


def write_interactive_map() -> None:
    """Write results/mapa_interactivo.html, with the case study and its communities embedded."""

    data = build_map_data(load_graph(CASE_GRAPH), CASE_YEAR, CASE_PRODUCT, f"Petróleo crudo ({CASE_YEAR})")
    data["communities"] = json.loads(CASE_COMMUNITIES.read_text(encoding="utf-8"))

    # "<" is escaped so that no value can close the <script> tag that contains the data:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = Path(__file__).with_name("map_template.html").read_text(encoding="utf-8")
    output_path = RESULTS_DIR / "mapa_interactivo.html"
    output_path.write_text(template.replace("__CASE_STUDY__", payload), encoding="utf-8")
    print(f"Interactive map saved at: {output_path}")


if __name__ == "__main__":
    write_interactive_map()
