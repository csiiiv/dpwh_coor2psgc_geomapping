#!/usr/bin/env python3
"""
Enrich a parquet file with PSGC data using combined geomap (batch mode).

Adds:
- psgc_code: most detailed PSGC code (barangay -> municipality -> province -> region)
- psgc_region, psgc_province, psgc_municipality, psgc_barangay: admin names

Usage (from project root):
    python -m combined_geomap.scripts.enrich_parquet_psgc

Or with args:
    python -m combined_geomap.scripts.enrich_parquet_psgc \\
        --input parquet/001_projects_description_location_flattened.parquet \\
        --output parquet/001_projects_description_location_flattened_psgc.parquet \\
        --shapefiles philippines-psgc-shapefiles
"""

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

# Project root on path for geomap, geomap_r_tree, combined_geomap
_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from combined_geomap import CombinedPSGCGeomapper
from combined_geomap.config import resolve_config
from combined_geomap.psgc_names import build_psgc_name_lookups

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

DEFAULT_INPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened.parquet"
DEFAULT_OUTPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened_psgc.parquet"
DEFAULT_SHAPEFILES = _REPO_ROOT / "philippines-psgc-shapefiles"


def _most_detailed_psgc(row: pd.Series):
    """Compute psgc_code = most detailed level (barangay > municipality > province > region)."""
    b = row.get("barangay_psgc")
    m = row.get("municipality_psgc")
    p = row.get("province_psgc")
    r = row.get("region_psgc")
    for v in (b, m, p, r):
        if pd.notna(v) and v is not None:
            try:
                return int(v)
            except (TypeError, ValueError):
                return v
    return pd.NA


def run(
    input_path: Path,
    output_path: Path,
    shapefile_base: Path,
    lat_col: str = "latitude",
    lon_col: str = "longitude",
    simplify_tolerance: float = 0.0,
) -> None:
    """Load parquet, enrich with PSGC (batch + name lookups), write new parquet."""
    logger.info("Reading parquet: %s", input_path)
    df = pd.read_parquet(input_path)

    # Rows with valid coordinates for geomapping
    has_coords = df[lat_col].notna() & df[lon_col].notna()
    n_total = len(df)
    n_with_coords = has_coords.sum()
    logger.info("Rows: %d total, %d with coordinates", n_total, n_with_coords)

    if n_with_coords == 0:
        logger.warning("No rows with valid lat/lon; writing original with null PSGC columns.")
        for col in ("psgc_code", "psgc_region", "psgc_province", "psgc_municipality", "psgc_barangay"):
            df[col] = pd.NA
        df.to_parquet(output_path, index=False)
        return

    # Batch geomap on rows that have coordinates (index preserved from df)
    df_coords = df.loc[has_coords].copy()
    coords_idx = df_coords.index
    config = resolve_config(shapefile_dir=str(shapefile_base), simplify_tolerance=simplify_tolerance)
    mapper = CombinedPSGCGeomapper(shapefile_dir=str(shapefile_base), config=config)
    logger.info("Running batch geomap on %d rows...", len(df_coords))
    enriched = mapper.geomap_batch(df_coords, lat_col=lat_col, lon_col=lon_col)
    # sjoin can duplicate rows if a point matches multiple polygons; take first per original row
    if len(enriched) > len(df_coords):
        enriched = enriched.groupby(enriched.index).first()

    # Name lookups from shapefiles (for psgc_region, psgc_province, psgc_municipality)
    logger.info("Building PSGC name lookups...")
    psgc_to_region, psgc_to_province, psgc_to_municipality = build_psgc_name_lookups(
        config.single_mode_dir
    )

    # Most detailed psgc_code
    enriched["psgc_code"] = enriched.apply(_most_detailed_psgc, axis=1)

    # Name columns: map codes to names; barangay name from batch result
    enriched["psgc_region"] = enriched["region_psgc"].map(
        lambda x: psgc_to_region.get(int(x), None) if pd.notna(x) and x is not None else None
    )
    enriched["psgc_province"] = enriched["province_psgc"].map(
        lambda x: psgc_to_province.get(int(x), None) if pd.notna(x) and x is not None else None
    )
    enriched["psgc_municipality"] = enriched["municipality_psgc"].map(
        lambda x: psgc_to_municipality.get(int(x), None) if pd.notna(x) and x is not None else None
    )
    enriched["psgc_barangay"] = enriched["barangay"]  # batch already has barangay name

    # Build result with original row order: start from full df, assign enriched values where we have coords
    result = df.copy()
    psgc_cols = [
        "psgc_code", "psgc_region", "psgc_province", "psgc_municipality", "psgc_barangay",
        "region_psgc", "province_psgc", "municipality_psgc", "barangay_psgc", "matched",
    ]
    for col in psgc_cols:
        result[col] = pd.NA
    # Assign enriched values to rows that had coordinates (align by position: enriched index 0..n-1 maps to has_coords indices)
    coords_idx = df.index[has_coords]
    for col in psgc_cols:
        if col in enriched.columns:
            result.loc[coords_idx, col] = enriched[col].values

    logger.info("Writing %s", output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(output_path, index=False)
    n_matched = (result["matched"] == True).sum() if "matched" in result.columns else 0
    logger.info("Done. Rows: %d, matched: %d, output: %s", len(result), n_matched, output_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich parquet with PSGC columns (batch geomap).")
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Input parquet path",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output parquet path",
    )
    parser.add_argument(
        "--shapefiles",
        type=Path,
        default=DEFAULT_SHAPEFILES,
        help="Base path to philippines-psgc-shapefiles",
    )
    parser.add_argument(
        "--simplify-tolerance",
        type=float,
        default=0.0,
        help="Geometry simplification tolerance for batch mapper (0 disables simplification)",
    )
    parser.add_argument("--lat-col", default="latitude", help="Latitude column name")
    parser.add_argument("--lon-col", default="longitude", help="Longitude column name")
    args = parser.parse_args()

    if not args.input.is_file():
        logger.error("Input file not found: %s", args.input)
        sys.exit(1)
    if not args.shapefiles.is_dir():
        logger.error("Shapefile directory not found: %s", args.shapefiles)
        sys.exit(1)

    run(
        input_path=args.input,
        output_path=args.output,
        shapefile_base=args.shapefiles,
        lat_col=args.lat_col,
        lon_col=args.lon_col,
        simplify_tolerance=args.simplify_tolerance,
    )


if __name__ == "__main__":
    main()
