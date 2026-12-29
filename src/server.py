"""Local server for the interactive map: generates the map of any product and year on demand."""

import csv
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from common import BACI_VERSION, CASE_PRODUCT, CASE_YEAR, PROCESSED_DIR, RAW_DIR, RESULTS_DIR
from data_processing import process_year
from graph_generation import build_product_graph
from graph_map_visualization import build_map_data

HOST = "127.0.0.1"  # Only reachable from this computer.
PORT = 8080


def get_options() -> dict:
    """Years with raw data available, and every product of the BACI dictionary."""

    years = sorted(int(path.stem.split("_")[2][1:]) for path in RAW_DIR.glob(f"BACI_HS92_Y*_{BACI_VERSION}.csv"))
    with open(RAW_DIR / f"product_codes_HS92_{BACI_VERSION}.csv", encoding="utf-8-sig") as f:
        products = [{"code": row["code"], "description": row["description"]} for row in csv.DictReader(f)]
    return {"years": years, "products": products}


def get_routes(year: int, product: int) -> dict:
    """Data of the largest trade routes of a product."""

    if not (PROCESSED_DIR / f"trade_{year}.parquet").exists():
        print(f"Processing data for {year} (this might take a few seconds)...")
        process_year(year)
    return build_map_data(build_product_graph(year, product), year, product, f"Producto {product:06d} ({year})")


class MapHandler(SimpleHTTPRequestHandler):
    """Serves the results/ folder and the two endpoints used by mapa_interactivo.html."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RESULTS_DIR), **kwargs)

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}

        if url.path == "/api/options":
            action = get_options
        elif url.path == "/api/routes":
            def action():
                return get_routes(int(query.get("year", CASE_YEAR)), int(query.get("product", CASE_PRODUCT)))
        else:
            super().do_GET()
            return

        try:
            payload, status = action(), 200
        except (ValueError, FileNotFoundError) as e:  # Wrong parameters or missing data.
            payload, status = {"error": str(e)}, 400
        except Exception as e:
            print(f"Unexpected error: {e!r}")
            payload, status = {"error": str(e)}, 500
        self.send_json(payload, status)


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), MapHandler) as httpd:
        print(f"Servidor iniciado. Abre http://{HOST}:{PORT}/mapa_interactivo.html (Ctrl+C para salir)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")
