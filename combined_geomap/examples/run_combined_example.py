#!/usr/bin/env python3
"""
Example: Combined PSGC Geomapper — single-point and batch modes.

Run from project root (DPWH_GEOMAP) so geomap and geomap_r_tree are on the path:
    python -m combined_geomap.examples.run_combined_example

Or from this directory with PYTHONPATH set to project root:
    PYTHONPATH=/path/to/DPWH_GEOMAP python run_combined_example.py
"""

import sys
import time
from pathlib import Path

# Ensure project root is on path for geomap, geomap_r_tree, combined_geomap
_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from combined_geomap import CombinedPSGCGeomapper

def main() -> None:
    shapefile_base = _project_root / "philippines-psgc-shapefiles"
    if not shapefile_base.is_dir():
        print(f"Shapefile directory not found: {shapefile_base}")
        sys.exit(1)

    mapper = CombinedPSGCGeomapper(
        shapefile_dir=str(shapefile_base),
        cache_size=10_000,
        batch_threshold=5_000,
    )

    # --- Single-point mode ---
    print("=" * 60)
    print("Single-point mode: geomap_point(lat, lon)")
    print("=" * 60)
    coords = [(14.5995, 120.9842), (10.3157, 123.8854)]
    for lat, lon in coords:
        t0 = time.perf_counter()
        result = mapper.geomap_point(lat, lon)
        elapsed = (time.perf_counter() - t0) * 1000
        if result.get("success"):
            print(f"  ({lat}, {lon}) -> {result.get('barangay')}, {result.get('municipality')} ({elapsed:.2f} ms)")
        else:
            print(f"  ({lat}, {lon}) -> error: {result.get('error')} ({elapsed:.2f} ms)")
    stats = mapper.get_cache_stats()
    if stats:
        print(f"  Cache: {stats}")

    # --- Batch mode (small sample) ---
    print("\n" + "=" * 60)
    print("Batch mode: geomap_batch(df, lat_col, lon_col)")
    print("=" * 60)
    import pandas as pd
    df = pd.DataFrame({
        "lat": [14.5995, 14.6091, 10.3157],
        "lon": [120.9842, 121.0216, 123.8854],
        "label": ["Manila", "San Juan", "Cebu"],
    })
    t0 = time.perf_counter()
    enriched = mapper.geomap_batch(df, lat_col="lat", lon_col="lon")
    elapsed = (time.perf_counter() - t0) * 1000
    print(enriched[["label", "barangay", "municipality_psgc", "matched"]].to_string())
    print(f"  Batch elapsed: {elapsed:.2f} ms")

    print("\nDone.")


if __name__ == "__main__":
    main()
