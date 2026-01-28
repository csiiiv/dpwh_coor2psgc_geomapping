#!/usr/bin/env python3
"""
Fallback enrichment for unmapped coordinates using nearest polygon match.

This script is designed to be run AFTER `enrich_parquet_psgc.py`.
It finds rows where `matched == False` (and lat/lon are present) and assigns
PSGC based on the nearest barangay polygon using `gpd.sjoin_nearest`.

Adds/updates:
- matched: set to True when nearest match is accepted
- match_method: 'within' (existing matches), 'nearest' (fallback), or NA
- nearest_distance_m: distance (meters) to nearest polygon (projected CRS)

It also fills/updates:
- psgc_code (most detailed)
- psgc_region, psgc_province, psgc_municipality, psgc_barangay (names)
- region_psgc, province_psgc, municipality_psgc, barangay_psgc (codes)

Usage (from project root):
    python -m combined_geomap.scripts.enrich_parquet_psgc_nearest \
      --input parquet/001_projects_description_location_flattened_psgc.parquet \
      --output parquet/001_projects_description_location_flattened_psgc_nearest.parquet \
      --shapefiles philippines-psgc-shapefiles \
      --max-distance-m 3000
"""

import argparse
import logging
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

# Ensure project root on path for combined_geomap imports
_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from combined_geomap.config import resolve_config
from combined_geomap.psgc_names import build_psgc_name_lookups

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

DEFAULT_INPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened_psgc.parquet"
DEFAULT_OUTPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened_psgc_nearest.parquet"
DEFAULT_SHAPEFILES = _REPO_ROOT / "philippines-psgc-shapefiles"


def _ensure_cols(df: pd.DataFrame, cols: list[str]) -> None:
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA


def run(
    input_path: Path,
    output_path: Path,
    shapefile_base: Path,
    lat_col: str = "latitude",
    lon_col: str = "longitude",
    max_distance_m: float = 3000.0,
    projected_crs: str = "EPSG:32651",
) -> None:
    logger.info("Reading parquet: %s", input_path)
    df = pd.read_parquet(input_path)

    if "matched" not in df.columns:
        raise ValueError(
            "Input parquet is missing 'matched'. Run the strict enrichment first "
            "(combined_geomap/scripts/enrich_parquet_psgc.py)."
        )

    # Normalize matched to boolean for filtering (avoid object downcast warnings)
    matched_series = df["matched"].astype("boolean").fillna(False)
    has_coords = df[lat_col].notna() & df[lon_col].notna()
    to_fix_mask = has_coords & (~matched_series.astype(bool))

    n_total = len(df)
    n_has_coords = int(has_coords.sum())
    n_to_fix = int(to_fix_mask.sum())
    logger.info("Rows: %d total, %d with coords, %d currently unmatched", n_total, n_has_coords, n_to_fix)

    # Ensure expected output columns exist
    _ensure_cols(
        df,
        [
            "match_method",
            "nearest_distance_m",
            "psgc_code",
            "psgc_region",
            "psgc_province",
            "psgc_municipality",
            "psgc_barangay",
            "region_psgc",
            "province_psgc",
            "municipality_psgc",
            "barangay_psgc",
        ],
    )

    # Pre-fill audit columns for already-matched rows
    df.loc[matched_series.astype(bool), "match_method"] = "within"
    df.loc[matched_series.astype(bool), "nearest_distance_m"] = 0.0

    if n_to_fix == 0:
        logger.info("Nothing to fix; writing output unchanged.")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path, index=False)
        return

    config = resolve_config(shapefile_dir=str(shapefile_base), simplify_tolerance=0.0)
    config.validate_batch_mode_path()
    config.validate_single_mode_paths()

    # Load barangay polygons (NO simplification)
    barangay_shp = (
        config.batch_mode_dir / "data" / "2023" / "BgySubMuns" / "PH_Adm4_BgySubMuns.shp.shp"
    )
    logger.info("Loading barangay shapefile: %s", barangay_shp)
    brgy = gpd.read_file(barangay_shp, engine="pyogrio")
    if brgy.crs != "EPSG:4326":
        brgy = brgy.to_crs("EPSG:4326")
    # Keep only required columns + geometry (ensures predictable outputs)
    keep_cols = ["adm1_psgc", "adm2_psgc", "adm3_psgc", "adm4_psgc", "adm4_en", "geometry"]
    keep_cols = [c for c in keep_cols if c in brgy.columns]
    brgy = brgy[keep_cols].copy()

    # Build PSGC code->name lookups
    logger.info("Building PSGC name lookups (region/province/municipality)...")
    psgc_to_region, psgc_to_province, psgc_to_municipality = build_psgc_name_lookups(
        config.single_mode_dir
    )

    # Prepare points for unmatched rows
    df_fix = df.loc[to_fix_mask, [lat_col, lon_col]].copy()
    points = gpd.GeoDataFrame(
        df_fix,
        geometry=[Point(xy) for xy in zip(df_fix[lon_col], df_fix[lat_col])],
        crs="EPSG:4326",
    )

    # Project to meters for distance calculations
    logger.info("Projecting to %s for nearest-distance (meters)...", projected_crs)
    brgy_m = brgy.to_crs(projected_crs)
    points_m = points.to_crs(projected_crs)

    # Nearest neighbor join with distance column
    logger.info("Running nearest spatial join for %d rows (max_distance_m=%s)...", n_to_fix, max_distance_m)
    nearest = gpd.sjoin_nearest(
        points_m,
        brgy_m,
        how="left",
        max_distance=max_distance_m if max_distance_m and max_distance_m > 0 else None,
        distance_col="nearest_distance_m",
    )

    # Accept only rows with a nearest barangay PSGC
    has_nearest = nearest["adm4_psgc"].notna() if "adm4_psgc" in nearest.columns else pd.Series(False, index=nearest.index)
    n_nearest = int(has_nearest.sum())
    logger.info("Nearest matches accepted: %d/%d (within max distance)", n_nearest, n_to_fix)

    if n_nearest == 0:
        logger.info("No nearest matches within threshold; writing output unchanged (audit cols updated).")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path, index=False)
        return

    nearest_ok = nearest.loc[has_nearest].copy()

    # Fill codes (convert to ints where possible)
    def _to_int(series: pd.Series) -> pd.Series:
        return series.apply(lambda v: int(v) if pd.notna(v) and v is not None else pd.NA)

    idx = nearest_ok.index  # aligns to df index because points kept df index
    if "adm1_psgc" in nearest_ok.columns:
        df.loc[idx, "region_psgc"] = _to_int(nearest_ok["adm1_psgc"])
    if "adm2_psgc" in nearest_ok.columns:
        df.loc[idx, "province_psgc"] = _to_int(nearest_ok["adm2_psgc"])
    if "adm3_psgc" in nearest_ok.columns:
        df.loc[idx, "municipality_psgc"] = _to_int(nearest_ok["adm3_psgc"])
    if "adm4_psgc" in nearest_ok.columns:
        df.loc[idx, "barangay_psgc"] = _to_int(nearest_ok["adm4_psgc"])

    # Fill names
    df.loc[idx, "psgc_barangay"] = nearest_ok.get("adm4_en")
    df.loc[idx, "psgc_region"] = df.loc[idx, "region_psgc"].map(lambda x: psgc_to_region.get(int(x), None) if pd.notna(x) else None)
    df.loc[idx, "psgc_province"] = df.loc[idx, "province_psgc"].map(lambda x: psgc_to_province.get(int(x), None) if pd.notna(x) else None)
    df.loc[idx, "psgc_municipality"] = df.loc[idx, "municipality_psgc"].map(lambda x: psgc_to_municipality.get(int(x), None) if pd.notna(x) else None)

    # psgc_code = most detailed (nearest always produces barangay_psgc)
    df.loc[idx, "psgc_code"] = df.loc[idx, "barangay_psgc"]

    # Audit columns + mark as matched
    df.loc[idx, "nearest_distance_m"] = nearest_ok["nearest_distance_m"].values
    df.loc[idx, "match_method"] = "nearest"
    df.loc[idx, "matched"] = True

    logger.info("Writing %s", output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, index=False)
    logger.info(
        "Done. total=%d, matched_final=%d, nearest_added=%d",
        len(df),
        int((df["matched"].astype("boolean").fillna(False) == True).sum()),
        n_nearest,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Nearest-neighbor fallback for PSGC mapping.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input parquet (already enriched)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output parquet")
    parser.add_argument("--shapefiles", type=Path, default=DEFAULT_SHAPEFILES, help="Base path to philippines-psgc-shapefiles")
    parser.add_argument("--lat-col", default="latitude", help="Latitude column name")
    parser.add_argument("--lon-col", default="longitude", help="Longitude column name")
    parser.add_argument("--max-distance-m", type=float, default=1000.0, help="Max distance (meters) to accept nearest match; 0 disables limit")
    parser.add_argument("--projected-crs", default="EPSG:32651", help="Projected CRS to compute distances in meters")
    args = parser.parse_args()

    if not args.input.is_file():
        raise FileNotFoundError(f"Input not found: {args.input}")
    if not args.shapefiles.is_dir():
        raise FileNotFoundError(f"Shapefiles dir not found: {args.shapefiles}")

    run(
        input_path=args.input,
        output_path=args.output,
        shapefile_base=args.shapefiles,
        lat_col=args.lat_col,
        lon_col=args.lon_col,
        max_distance_m=args.max_distance_m,
        projected_crs=args.projected_crs,
    )


if __name__ == "__main__":
    main()

