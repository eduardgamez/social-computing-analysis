# World Trade Web Analysis

Social network analysis of international trade, developed for the **Social Computing and Personalization** course at the **Technical University of Madrid (UPM)**.

The **World Trade Web** is a directed and weighted network: the nodes are countries and the edges are trade flows from exporter to importer. This project builds it from the **[BACI dataset](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37)** (HS92 revision) and studies the trade of **crude oil in 2024** (HS code 270900) as a case study.

![Crude oil trade in 2024, with the communities detected by Louvain](results/mapa_interactivo.png)


## Results

The full summary is in [`results/petrol_2024_final_report.md`](results/petrol_2024_final_report.md).

* **Topology:** 173 countries and 1,267 trade routes. The network is sparse (density 0.04) and not very reciprocal (0.24): most countries either sell or buy crude oil. Only 112 countries belong to the largest strongly connected component.
* **Key countries:** Saudi Arabia is the largest exporter (187 billion USD) and China the largest importer (303 billion USD), but the USA is by far the main intermediary, with a betweenness centrality of 0.49.
* **Comparison with random models:** the average clustering (0.42) is much higher than in the Erdős-Rényi (0.07) and Barabási-Albert (0.15) models, with a similar average path length (2.5 compared to 2.3). This is the signature of a small-world network.
* **Communities:** Louvain finds the best partition, with 7 trade blocs (modularity 0.40), followed by InfoMap (23 communities, 0.25). Girvan-Newman does not find a relevant structure (0.03).

> The geodetic distances use the inverse of the trade value as length. BACI includes routes worth as little as 1 USD, so the diameter and the eccentricities are dominated by a few marginal flows.


## Interactive Trade Map

`results/mapa_interactivo.html` shows the largest trade routes and, for the case study, the communities detected by each algorithm. The map was contributed by [@eduardgamez](https://github.com/eduardgamez), and its interface is in Spanish.

* **Crude oil in 2024:** download the file and open it in a browser (an internet connection is needed to load the base map).
* **Any product and year:** with the BACI data in `data/raw/`, run `python src/server.py` and open <http://127.0.0.1:8080/mapa_interactivo.html>.


## Getting Started

### 1) Installation

With [Conda](https://docs.conda.io/en/latest/) installed:

```bash
git clone https://github.com/eduardgamez/_social-computing-analysis.git
cd _social-computing-analysis
conda env create -f environment.yml
conda activate computacion_social
```

### 2) Data

Download the HS92 files from [CEPII BACI](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37) (version `202601`) and place in `data/raw/`:

* `BACI_HS92_Y2024_V202601.csv`, and any other year you want to explore.
* `product_codes_HS92_V202601.csv`, only needed by the map server.

The country codes are already included in `data/`.

### 3) Execution

```bash
python src/data_processing.py --start 2024 --end 2024   # Raw CSV files -> Parquet.
python src/final_reporter.py                            # Graph, metrics, communities, map and report.
```

The second command takes a couple of minutes, most of them spent on Girvan-Newman. Each step can also be run separately with its own script.

### GPU acceleration (optional)

The algorithms run on [NetworkX](https://networkx.org/), which can delegate the supported ones to an NVIDIA GPU through [nx-cugraph](https://rapids.ai/nx-cugraph/) without changing the code. On Linux or WSL2:

```bash
pip install nx-cugraph-cu12 --extra-index-url https://pypi.nvidia.com
export NETWORKX_BACKEND_PRIORITY=cugraph
```


## Repository Structure

The notebooks contain the step-by-step exploration, and the scripts the final version of each step:

| Step | Notebook | Script |
| --- | --- | --- |
| 1. Data cleaning | `data_processing_pipeline_gist.ipynb` | `data_processing.py` |
| 2. Graph generation | `graph_generation.ipynb` | `graph_generation.py` |
| 3. Map visualization | `graph_map_visualization.ipynb` | `graph_map_visualization.py`, `server.py` |
| 4. Metrics | `graph_metrics.ipynb` | `graph_metrics.py` |
| 5. Community detection | `graph_communities.ipynb` | `graph_communities.py` |
| 6. Comparison with random models | `random_graphs_comparison.ipynb` | `random_graphs_comparison.py` |
| 7. Final report | | `final_reporter.py` |

    data/               # Country codes, and raw and processed datasets (not included).
    notebooks/          # Exploratory analysis. Run them in the order of the table.
    results/            # Interactive map, metrics, plots and final report.
    src/                # Python scripts (common.py contains the shared paths and helpers).
    environment.yml     # Conda environment.


## Future Work

* Eigenvector centrality and PageRank of each country.
* Robustness of the network against targeted attacks on its main hubs.
* Evolution of the network across different years.


## Authors

Original project by [@Martin-Kugler](https://github.com/Martin-Kugler/Social-Computing-Analysis). Interactive map and later improvements by [@eduardgamez](https://github.com/eduardgamez). Distributed under the license in [`LICENSE`](LICENSE).
