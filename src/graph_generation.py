"""Build the directed, weighted trade graph of a product in a given year."""

import networkx as nx
import polars as pl

from common import CASE_GRAPH, CASE_PRODUCT, CASE_YEAR, PROCESSED_DIR


def build_product_graph(year: int, product_code: int) -> nx.DiGraph:
    """Return the trade graph (Exporter -> Importer) of a product, weighted by trade value."""

    # 1) Load the selected product from the Parquet file of that year:
    df = pl.read_parquet(PROCESSED_DIR / f"trade_{year}.parquet")
    df = df.filter(pl.col("Product_Code") == product_code)
    if df.is_empty():
        raise ValueError(f"No trade data for product {product_code} in {year}.")

    # 2) Add up the trade value of each country pair. The rows are sorted because group_by does not
    # keep a stable order, and the node order affects the communities found by Louvain:
    df = (
        df.with_columns(pl.col("Exporter", "Importer").cast(pl.String))
        .group_by("Exporter", "Importer")
        .agg(pl.col("Value_Thousands_USD").sum().alias("weight"))
        .sort("Exporter", "Importer")
    )

    # 3) Create the graph:
    graph = nx.DiGraph()
    graph.add_weighted_edges_from(df.iter_rows())
    return graph


def generate_product_graph(year: int, product_code: int, output_filename: str) -> None:
    """Build the trade graph of a product and save it as .gexf in data/processed/."""

    output_path = PROCESSED_DIR / output_filename
    nx.write_gexf(build_product_graph(year, product_code), output_path)
    print(f"Graph successfully generated and saved at: {output_path}")


if __name__ == "__main__":
    generate_product_graph(CASE_YEAR, CASE_PRODUCT, CASE_GRAPH.name)
