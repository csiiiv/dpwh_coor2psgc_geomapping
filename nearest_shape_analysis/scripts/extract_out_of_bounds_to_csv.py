#!/usr/bin/env python3
"""
Extract rows from the PSGC-nearest parquet that have coordinates outside
Philippines bounds (lat 4–22°N, lon 116–127°E) and write them to a CSV.

Usage (from repo root):
    python nearest_shape_analysis/scripts/extract_out_of_bounds_to_csv.py
    python nearest_shape_analysis/scripts/extract_out_of_bounds_to_csv.py --input parquet/001_....parquet --output nearest_shape_analysis/data/out_of_bounds.csv
"""

import argparse
from pathlib import Path

import pandas as pd

# Philippines bounds (same as geomap_core / geomap_utils)
PH_LAT_MIN, PH_LAT_MAX = 4.0, 22.0
PH_LON_MIN, PH_LON_MAX = 116.0, 127.0

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_ANALYSIS_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened_psgc_nearest.parquet"
DEFAULT_OUTPUT = _ANALYSIS_DIR / "data" / "out_of_bounds_entries.csv"


def run(
    input_path: Path,
    output_path: Path,
    lat_col: str = "latitude",
    lon_col: str = "longitude",
) -> pd.DataFrame:
    """Load parquet, filter to rows outside PH bounds (with valid lat/lon), write CSV. Returns the filtered DataFrame."""
    df = pd.read_parquet(input_path)

    has_both = df[lat_col].notna() & df[lon_col].notna()
    lat = df.loc[has_both, lat_col].astype(float)
    lon = df.loc[has_both, lon_col].astype(float)

    out_of_bounds = (
        (lat < PH_LAT_MIN) | (lat > PH_LAT_MAX) |
        (lon < PH_LON_MIN) | (lon > PH_LON_MAX)
    )
    subset = df.loc[has_both].loc[out_of_bounds].copy()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    subset.to_csv(output_path, index=False)
    print(f"Total rows: {len(df)}")
    print(f"Rows with lat/lon: {has_both.sum()}")
    print(f"Rows outside Philippines bounds: {len(subset)}")
    print(f"Wrote: {output_path}")
    return subset


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract out-of-bounds entries to CSV.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input parquet path")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output CSV path")
    parser.add_argument("--lat-col", default="latitude", help="Latitude column name")
    parser.add_argument("--lon-col", default="longitude", help="Longitude column name")
    args = parser.parse_args()

    if not args.input.is_file():
        raise FileNotFoundError(f"Input not found: {args.input}")

    run(
        input_path=args.input,
        output_path=args.output,
        lat_col=args.lat_col,
        lon_col=args.lon_col,
    )


if __name__ == "__main__":
    main()
