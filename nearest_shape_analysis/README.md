# Nearest Shape Analysis

This directory contains analysis tools and visualizations for DPWH infrastructure projects with geographic coordinates and nearest barangay polygon matching.

## Directory Structure

```
nearest_shape_analysis/
├── web/                          # Interactive map visualization
│   ├── index.html               # Main HTML page
│   ├── style.css                # Map and popup styling
│   ├── main.js                  # Map initialization and marker logic
│   └── locations.geojson        # GeoJSON data for map (auto-generated)
│
├── scripts/                      # Python analysis scripts
│   ├── analyze_nearest_distance_bins.py       # Analyze distance distributions
│   ├── convert_csv_to_geojson.py              # Convert CSV to GeoJSON for map
│   ├── extract_nearest_and_no_psgc_to_csv.py  # Extract nearest and no-PSGC entries
│   └── extract_out_of_bounds_to_csv.py       # Extract out-of-bounds entries
│
├── data/                         # Source and processed data files
│   ├── nearest_match_entries.csv             # Entries with nearest barangay match
│   ├── no_psgc_entries.csv                  # Entries with no PSGC data
│   ├── out_of_bounds_entries.csv             # Entries outside Philippines bounds
│   ├── nearest_distance_bins.csv             # Distance bin statistics
│   └── nearest_distance_bin_samples.csv      # Sample entries per distance bin
│
└── docs/                         # Documentation and analysis reports
    ├── README.md                                # This file
    ├── nearest_distance_analysis.md             # Detailed distance analysis
    ├── nearest_and_no_psgc_summary.md          # Summary of PSGC matching
    ├── out_of_bounds_summary.md                # Summary of out-of-bounds entries
    ├── maplibre-reference.md                   # MapLibre GL JS reference
    └── nearest_distance_bin_samples.md          # Sample entries per distance bin
```

## Quick Start

### Visualize Projects on Map

```bash
# Generate GeoJSON from CSV (if needed)
cd nearest_shape_analysis
python3 scripts/convert_csv_to_geojson.py

# Serve the map locally
cd web
python3 -m http.server 8000

# Open browser to http://localhost:8000
```

### Run Analysis Scripts

```bash
# Analyze distance distributions
python3 scripts/analyze_nearest_distance_bins.py

# Extract nearest and no-PSGC entries from parquet
python3 scripts/extract_nearest_and_no_psgc_to_csv.py

# Extract out-of-bounds entries
python3 scripts/extract_out_of_bounds_to_csv.py
```

## Documentation

- **[Map Visualization Guide](./web/README.md)** - Detailed instructions for the interactive map
- **[Distance Analysis](./docs/nearest_distance_analysis.md)** - Distribution of distances to nearest barangay
- **[PSGC Matching Summary](./docs/nearest_and_no_psgc_summary.md)** - Overview of PSGC matching results
- **[Out of Bounds Summary](./docs/out_of_bounds_summary.md)** - Projects outside Philippines bounds

## Scripts

### analyze_nearest_distance_bins.py

Analyzes the distribution of distances to nearest barangay polygons by binning entries into decade-style bins (0-1 m, 1-10 m, 10-100 m, etc.).

**Usage:**
```bash
python3 scripts/analyze_nearest_distance_bins.py
python3 scripts/analyze_nearest_distance_bins.py --input data/nearest_match_entries.csv --out-dir docs
```

**Outputs:**
- `docs/nearest_distance_bins.csv` - Binned statistics
- `docs/nearest_distance_bin_samples.csv` - Sample entries per bin
- `docs/nearest_distance_bin_samples.md` - Markdown tables of samples

### convert_csv_to_geojson.py

Converts `nearest_match_entries.csv` to GeoJSON format for the interactive map.

**Usage:**
```bash
python3 scripts/convert_csv_to_geojson.py
```

**Output:**
- `web/locations.geojson` - GeoJSON file with all project locations

### extract_nearest_and_no_psgc_to_csv.py

Extracts two subsets from the PSGC-nearest parquet file:
1. Entries matched only by nearest polygon method
2. Entries with no PSGC data

**Usage:**
```bash
python3 scripts/extract_nearest_and_no_psgc_to_csv.py
python3 scripts/extract_nearest_and_no_psgc_to_csv.py --input parquet/001_projects_description_location_flattened_psgc_nearest.parquet --out-dir data
```

**Outputs:**
- `data/nearest_match_entries.csv` - Entries with nearest match
- `data/no_psgc_entries.csv` - Entries without PSGC data

### extract_out_of_bounds_to_csv.py

Extracts entries that have coordinates outside Philippines bounds (lat 4-22°N, lon 116-127°E).

**Usage:**
```bash
python3 scripts/extract_out_of_bounds_to_csv.py
python3 scripts/extract_out_of_bounds_to_csv.py --input parquet/001_projects_description_location_flattened_psgc_nearest.parquet --output data/out_of_bounds_entries.csv
```

**Output:**
- `data/out_of_bounds_entries.csv` - Entries outside Philippines bounds

## Data Files

### Source Data
- `data/nearest_match_entries.csv` - All entries with nearest barangay match (4,126 rows)
- `data/no_psgc_entries.csv` - Entries with no PSGC data
- `data/out_of_bounds_entries.csv` - Entries outside Philippines bounds

### Analysis Outputs
- `data/nearest_distance_bins.csv` - Distance bin statistics
- `data/nearest_distance_bin_samples.csv` - Sample entries per distance bin

### Map Data
- `web/locations.geojson` - GeoJSON format for MapLibre visualization

## Key Statistics

Based on `nearest_match_entries.csv`:
- **Total entries**: 4,126
- **Contracts** (isComponent=False): 1,862
- **Components** (isComponent=True): 2,264

Distance distribution to nearest barangay:
- **0-1 m**: 4.97% (205 entries)
- **1-10 m**: 25.84% (1,066 entries)
- **10-100 m**: 45.93% (1,895 entries)
- **100-1k m**: 13.11% (541 entries)
- **>1k m**: 10.15% (419 entries)

## Deployment to GitHub Pages

The interactive map can be deployed to GitHub Pages. See `web/README.md` for detailed instructions.

## Dependencies

- Python 3.7+
- pandas
- geopandas (for some operations)
- MapLibre GL JS (loaded via CDN in web/)

## License

Part of the DPWH GEOMAP project.
