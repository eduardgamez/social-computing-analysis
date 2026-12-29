"""Convert the raw BACI CSV files into clean Parquet files, one per year."""

import argparse

import polars as pl

from common import BACI_VERSION, DATA_DIR, PROCESSED_DIR, RAW_DIR


def process_year(year: int, version: str = BACI_VERSION) -> None:
    """Load, clean, and normalize BACI trade data for a single year."""

    # 1) Scan both files as LazyFrames in order to prevent RAM saturation:
    countries = pl.scan_csv(DATA_DIR / f"country_codes_{version}.csv").select("country_code", "country_iso3")
    df = pl.scan_csv(RAW_DIR / f"BACI_HS92_Y{year}_{version}.csv")

    # 2) Translate the numeric country codes into ISO3 codes (in BACI, i = exporter and j = importer):
    df = df.join(countries, left_on="i", right_on="country_code").rename({"country_iso3": "Exporter"})
    df = df.join(countries, left_on="j", right_on="country_code").rename({"country_iso3": "Importer"})

    # 3) Select the necessary columns, with their names and data types:
    df = df.select(
        pl.col("t").cast(pl.UInt16).alias("Year"),
        pl.col("Exporter").cast(pl.Categorical),
        pl.col("Importer").cast(pl.Categorical),
        pl.col("k").cast(pl.UInt32).alias("Product_Code"),
        pl.col("v").cast(pl.Float64).alias("Value_Thousands_USD"),
    )

    # 4) Save in Parquet format (more efficient than CSV):
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.collect().write_parquet(PROCESSED_DIR / f"trade_{year}.parquet")


def process_all_years(init_year: int, end_year: int, version: str = BACI_VERSION) -> None:
    """Load, clean, and normalize BACI trade data for every year in the given range."""

    if init_year > end_year:
        raise ValueError("init_year must be less than or equal to end_year.")

    # StringCache ensures that the categories are the same in all files:
    with pl.StringCache():
        for year in range(init_year, end_year + 1):
            print(f"Processing {year}...")
            process_year(year, version=version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=1995, help="first year to process (default: 1995)")
    parser.add_argument("--end", type=int, default=2024, help="last year to process (default: 2024)")
    args = parser.parse_args()

    process_all_years(args.start, args.end)
    print("Process completed successfully.")
