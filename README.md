# DPWH Coordinate to PSGC Geomapping

A modular, high-performance geomapping library for transforming (latitude, longitude) coordinates into Philippine Standard Geographic Codes (PSGC) administrative divisions (Region, Province, Municipality, Barangay).

Designed for DPWH project data enrichment, but applicable to any Philippine coordinate dataset.

---

## Features

- **Single-point lookups** — fast, cached queries with full admin names + codes, municipality fallback
- **Batch processing** — R-tree spatial indexing and `gpd.sjoin` for large DataFrames
- **Nearest-neighbor fallback** — for points outside all polygons, using `gpd.sjoin_nearest` (configurable max distance)
- **Modular architecture** — separate modules for config, single mode, batch mode, PSGC name lookups
- **Parquet enrichment scripts** — ready-to-run CLI tools for DPWH project parquets
- **Interactive web visualization** — MapLibre GL JS-based map for visualizing DPWH project locations with filtering and multi-marker support

---

## Project Structure

```
DPWH_GEOMAP/
├── .github/
│   └── workflows/
│       └── static.yml       # GitHub Actions workflow for auto-deploy to GitHub Pages
├── combined_geomap/          # Unified geomapper: config, single, batch, nearest scripts
│   ├── config.py            # Path resolution (single/batch dirs), GeomapConfig dataclass
│   ├── single.py            # Single-point backend wrapper (geomap_core)
│   ├── batch.py             # Batch backend wrapper (geomap_r_tree)
│   ├── psgc_names.py       # PSGC code → name lookups from shapefiles
│   ├── combined_geomapper.py # CombinedPSGCGeomapper: geomap_point(), geomap_batch()
│   └── scripts/
│       ├── enrich_parquet_psgc.py          # Enrich parquet with PSGC (batch)
│       └── enrich_parquet_psgc_nearest.py  # Fallback for unmapped rows (nearest)
├── geomap/                    # Single-query engine
│   ├── geomap_core.py      # PSGCGeomapper: barangay-first, cache, fallback
│   ├── geomap_utils.py     # Coordinate extraction and validation utilities
│   ├── examples/           # Usage examples (simple_usage.py, benchmark.py, etc.)
│   └── ARCHITECTURE.md    # Detailed architecture and algorithm docs
├── geomap_r_tree/              # Batch-processing engine
│   ├── coord_to_psgc_rtree.py  # CoordToPSGCMapper: R-tree, sjoin_nearest
│   └── example_usage.py             # Example: map_coordinate(), map_dataframe()
├── combined_geomap/
│   ├── COMBINED_GEOMAP_CONCEPT.md # Design: single vs batch modes, API, config, perf
│   ├── nearest_shape_reference.md   # Reference for nearest-neighbor implementation
│   └── README.md                  # Combined geomapper quick start
├── nearest_shape_analysis/        # Analysis and visualization of DPWH projects
│   ├── web/                      # Interactive web visualization (MapLibre GL JS)
│   │   ├── index.html           # Main HTML page with map UI
│   │   ├── main.js              # Map logic, filtering, popups, style switching
│   │   ├── style.css            # Custom styles for map, legend, popups
│   │   ├── locations.geojson    # Raw GeoJSON (4,126 locations)
│   │   └── locations_grouped.geojson  # Grouped GeoJSON with pre-built popups
│   ├── scripts/                 # Data processing and conversion scripts
│   │   ├── convert_csv_to_geojson.py       # CSV → GeoJSON conversion
│   │   ├── preprocess_locations.py         # Group locations, build popups
│   │   ├── extract_out_of_bounds_to_csv.py # Extract out-of-bounds entries
│   │   ├── extract_nearest_and_no_psgc_to_csv.py # Extract nearest/no-PSGC entries
│   │   └── analyze_nearest_distance_bins.py    # Analyze distance distributions
│   ├── data/                    # Source CSV data
│   │   ├── nearest_match_entries.csv  # 4,126 projects with PSGC info
│   │   └── out_of_bounds_entries.csv  # Projects outside Philippines bounds
│   └── docs/                    # Analysis documentation and samples
│       ├── maplibre-reference.md           # MapLibre GL JS reference
│       ├── nearest_and_no_psgc_summary.md  # Summary of nearest/no-PSGC entries
│       ├── nearest_distance_analysis.md    # Distance distribution analysis
│       ├── nearest_distance_bins.csv       # Distance bin definitions
│       ├── nearest_distance_bin_samples.*  # Sample entries per bin
│       └── *.csv                           # Various analysis result CSVs
└── parquet/                    # DPWH project data (input and enriched outputs)
```

---

## Data Sources & References

### Shapefiles

- **High-resolution PSGC shapefiles (2023):** https://github.com/altcoder/philippines-psgc-shapefiles

This repository provides up-to-date Philippine PSGC administrative boundaries sourced from the Philippine Statistics Authority (PSA). It uses Git LFS for the shapefiles.

For local use, download the shapefiles to `philippines-psgc-shapefiles/` or set the path via the `--shapefiles` argument in scripts.

> **Note:** Your `philippines-psgc-shapefiles` directory can be excluded from git (see `.gitignore`) because the files are large binary shapefiles. Clone the repository above if you need the source.

### Google Drive Archive

- **Shapefile archive download link:** https://drive.google.com/drive/folders/1GZi8QYmoojAp1lEU55J80nJXxm6gZ4et?usp=sharing

Alternative archive of shapefiles for reference or backup.

---

## Quick Start

### Install Dependencies

```bash
pip install geopandas shapely pandas pyogrio
```

### Single-point lookup

```python
from combined_geomap import CombinedPSGCGeomapper

mapper = CombinedPSGCGeomapper("philippines-psgc-shapefiles")
result = mapper.geomap_point(14.5995, 120.9842)
print(result["barangay"], result["municipality"], result["region"])
```

### Batch enrichment of a parquet file

Run from the project root:

```bash
# 1. Enrich with PSGC (batch spatial join)
python -m combined_geomap.scripts.enrich_parquet_psgc \
  --input parquet/001_projects_description_location_flattened.parquet \
  --output parquet/001_projects_description_location_flattened_psgc.parquet \
  --shapefiles philippines-psgc-shapefiles

# 2. Fallback for unmapped rows using nearest polygon (no geometry simplification)
python -m combined_geomap.scripts.enrich_parquet_psgc_nearest \
  --input parquet/001_projects_description_location_flattened_psgc.parquet \
  --output parquet/001_projects_description_location_flattened_psgc_nearest.parquet \
  --shapefiles philippines-psgc-shapefiles \
  --max-distance-m 1000
```

The output parquet will include:

- `psgc_code` – most detailed PSGC (barangay → municipality → province → region)
- `psgc_region`, `psgc_province`, `psgc_municipality`, `psgc_barangay` – admin names
- `region_psgc`, `province_psgc`, `municipality_psgc`, `barangay_psgc` – codes
- `matched` – whether the point matched a barangay polygon
- `match_method` – `'within'` for exact matches, `'nearest'` for fallback, or `None`
- `nearest_distance_m` – distance (meters) to nearest polygon (when match_method='nearest')

### Visualize projects on an interactive map

The `nearest_shape_analysis/web/` directory contains a complete web-based visualization system powered by MapLibre GL JS. It displays all 4,126 DPWH projects on an interactive map with advanced features.

**Live demo:** https://csiiiv.github.io/dpwh_coor2psgc_geomapping/

The site is automatically deployed to GitHub Pages on every push to the `master` branch via GitHub Actions. See `.github/workflows/static.yml` for the deployment configuration.

**Quick start (local development):**

```bash
cd nearest_shape_analysis/web
python -m http.server 8001
# Open http://localhost:8001 in your browser
```

**Features:**

- **Multiple map styles** — Streets, Satellite, Terrain, and Dark modes
- **Distance-based filtering** — Filter projects by proximity to barangay (8 configurable bins: <10m, 10-50m, 50-100m, 100-250m, 250-500m, 500m-1km, 1-5km, >5km)
- **Smart multi-marker support** — Automatic grouping for overlapping coordinates:
  - Purple pins: Contract + Component at same location
  - Yellow pins: Multiple entries at same location
  - Navigation controls within popups to browse multiple entries
- **Interactive popups** — Display project details including:
  - Contract/Component ID
  - Type of work and description
  - Location (municipality, province)
  - Nearest barangay and distance
  - Infrastructure type
  - Coordinates (latitude, longitude)
- **WebGL rendering** — Optimized for displaying thousands of points smoothly
- **Responsive design** — Works on desktop and mobile devices

**Data processing pipeline:**

```bash
# 1. Extract nearest-match entries from parquet
python -m nearest_shape_analysis.scripts.extract_nearest_and_no_psgc_to_csv \
  --input parquet/001_projects_description_location_flattened_psgc_nearest.parquet \
  --output-nearest nearest_shape_analysis/data/nearest_match_entries.csv

# 2. Convert CSV to GeoJSON
python nearest_shape_analysis/scripts/convert_csv_to_geojson.py

# 3. Preprocess and group locations (builds popups, groups overlapping points)
python nearest_shape_analysis/scripts/preprocess_locations.py
```

**Deployment:**

The project includes an automated GitHub Actions workflow (`.github/workflows/static.yml`) that deploys the web visualization to GitHub Pages whenever changes are pushed to the `master` branch.

**To enable GitHub Pages:**
1. Go to repository Settings → Pages
2. Set Source to "GitHub Actions"
3. The workflow will automatically deploy on the next push

**Manual deployment:**
- Trigger the workflow manually from the Actions tab
- The site will be deployed to: `https://<username>.github.io/dpwh_coor2psgc_geomapping/`

**Alternative static hosting:**
- The `nearest_shape_analysis/web/` directory can be deployed to any static hosting service (Netlify, Vercel, etc.)
- Simply upload or connect the directory as your site root

**Architecture details:**

- **Single-page application** — Pure HTML/CSS/JS (no build process required)
- **GeoJSON data** — Pre-processed and grouped for optimal performance
- **Layer filtering** — Uses MapLibre's `setFilter()` for instant filter updates without DOM manipulation
- **Single popup instance** — Efficient popup management with content transitions
- **State management** — Explicit visibility tracking for reliable filter behavior

See `nearest_shape_analysis/web/README.md` for more details on the visualization architecture and performance optimizations.

### Configuration options

Both scripts and `CombinedPSGCGeomapper` accept configuration options:

| Option | Default | Description |
|---------|-----------|-------------|
| `--shapefiles` | `philippines-psgc-shapefiles` | Base path to PSGC shapefiles |
| `--simplify-tolerance` | `0.0` (disabled) | Geometry simplification for batch mapper (`0.0` preserves exact boundaries) |
| `--max-distance-m` | `1000.0` | Max distance (meters) to accept nearest match |
| `--projected-crs` | `EPSG:32651` | Projected CRS for distance calculations (meters) |
| `cache_size` | `10_000` | LRU cache size for single-point lookups |
| `batch_threshold` | `5_000` | Informational threshold for batch vs single mode |

---

## Modules

### combined_geomap

**`CombinedPSGCGeomapper`** — unified API with lazy-loaded backends

- `geomap_point(lat, lon)` → full result dict (single)
- `geomap_batch(df, lat_col, lon_col)` → enriched DataFrame (batch)
- `get_cache_stats()` → cache hit/miss/size

**`GeomapConfig`** — path resolution and defaults

- Resolves a single base path into `single_mode_dir` (geomap_core) and `batch_mode_dir` (geomap_r_tree).
- Defaults: no geometry simplification, 10K cache size, 5K batch threshold.

**`psgc_names.py`** — PSGC code → name lookups

- `build_psgc_name_lookups(shapefile_dir)` → `psgc_to_region`, `psgc_to_province`, `psgc_to_municipality`.

### geomap

**`PSGCGeomapper`** — single-query engine

- Barangay-first spatial lookup with municipality fallback
- LRU cache on spatial lookups (`@lru_cache`)
- PSGC name indexes for O(1) lookups
- Pre-computed Philippines bounds for fast validation

See `geomap/ARCHITECTURE.md` for detailed algorithm and optimizations.

### geomap_r_tree

**`CoordToPSGCMapper`** — batch engine

- R-tree spatial indexing (`gdf.sindex`)
- `map_coordinate(lat, lon)` → single result (codes + barangay name)
- `map_dataframe(df, lat_col, lon_col)` → enriched DataFrame (`gpd.sjoin`)
- Optional geometry simplification (`simplify_tolerance`)
- pyogrio engine for fast shapefile reads

---

## Performance

- **Single point:** ~2–3 ms (cold cache), <0.1 ms (cache hit)
- **Batch (10K rows):** ~5–15 s (one `gpd.sjoin` pass)
- **Batch (500K rows):** ~60–120 s, memory ~500–700 MB
- **Nearest fallback:** adds ~1–3 s for ~4K unmatched rows (within 1 km threshold)

Use single mode for APIs and interactive tools; use batch mode for large datasets (≥10K rows) or ETL pipelines.

---

## Development

### Running examples

```bash
# Combined geomapper example (single + batch)
python -m combined_geomap.examples.run_combined_example
```

### Testing

```bash
# Test geomap imports
python geomap/test_import.py
```

### Linting

The project includes no linter errors; run checks via:

```bash
python -m flake8 combined_geomap/ geomap/ geomap_r_tree/
```

---

## License

MIT License — see LICENSE file for details.

---

## Acknowledgments

- **PSGC shapefiles** – Philippine Statistics Authority (PSA) and the [altcoder/philippines-psgc-shapefiles](https://github.com/altcoder/philippines-psgc-shapefiles) repository
- **GeoPandas** – spatial indexing, `sjoin`, `sjoin_nearest`
- **Shapely** — point-in-polygon and geometry operations
- **Philippine Standard Geographic Code** – PSA classification system

---

## Contact

Issues and questions: use the [GitHub repository](https://github.com/csiiiv/dpwh_coor2psgc_geomapping).
