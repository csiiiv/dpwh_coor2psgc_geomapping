# Combined PSGC Geomap Concept

**Comprehensive documentation** for the unified geomapping approach that merges the strengths of **geomap_core** (single-query, full PSGC names + codes) and **geomap_r_tree** (batch processing with R-tree and spatial join).

---

## Table of Contents

1. [Overview](#overview)
2. [Goals](#goals)
3. [Source Codebases](#source-codebases)
4. [Dual Execution Modes](#dual-execution-modes)
5. [What Is Taken from Each Codebase](#what-is-taken-from-each-codebase)
6. [Unified API Concept](#unified-api-concept)
7. [When to Use Which Mode](#when-to-use-which-mode)
8. [Configuration Options](#configuration-options)
9. [Output Formats](#output-formats)
10. [Performance Comparison](#performance-comparison)
11. [Implementation Notes](#implementation-notes)
12. [Usage Examples](#usage-examples)
13. [Data Sources and Dependencies](#data-sources-and-dependencies)

---

## Overview

The **combined geomap** concept provides a single, flexible interface for turning **(latitude, longitude) → Philippine PSGC** (Region, Province, Municipality, Barangay). It supports:

- **Single-point lookups** — optimized for one-off or low-volume queries (e.g. APIs, interactive tools).
- **Batch processing** — optimized for large datasets (DataFrames, Parquet, CSV) using spatial indexing and vectorized joins.

One implementation can expose both modes and choose the right strategy based on input size or explicit user choice.

---

## Goals

| Goal | Description |
|------|-------------|
| **Unified API** | One module/class that supports both single-point and batch geomapping. |
| **Best of both worlds** | Single mode: cache + full names + municipality fallback. Batch mode: R-tree + `gpd.sjoin` + minimal memory. |
| **Consistent output** | Same logical fields (region, province, municipality, barangay + PSGC codes) whether single or batch. |
| **Configurable** | Shapefile path, cache size, batch size, optional geometry simplification. |
| **Documentation** | Clear guidance on when to use single vs batch and how to integrate with existing pipelines. |

---

## Source Codebases

### geomap_core (`geomap/geomap_core.py`)

| Aspect | Details |
|--------|---------|
| **Class** | `PSGCGeomapper` |
| **Single-point API** | `geomap_point(lat, lon)` → full result dict. |
| **Shapefiles** | All four levels: Regions, ProvDists, MuniCities, BgySubMuns. |
| **Algorithm** | Barangay-first spatial lookup; municipality fallback if no barangay match. |
| **Optimizations** | PSGC code indexes (O(1) name lookup), `@lru_cache` on spatial lookup, pre-computed Philippines bounds. |
| **Output** | Full: `success`, `region`, `region_psgc`, `province`, `province_psgc`, `municipality`, `municipality_psgc`, `barangay`, `barangay_psgc`, `error`, `flags`. |
| **Batch** | Not provided; batch = repeated single calls (slow for large N). |

### geomap_r_tree (`geomap_r_tree/coord_to_psgc_rtree.py`)

| Aspect | Details |
|--------|---------|
| **Class** | `CoordToPSGCMapper` |
| **Single-point API** | `map_coordinate(lat, lon)` → codes + barangay name; no region/province/municipality *names*. |
| **Shapefiles** | Barangay only (`PH_Adm4_BgySubMuns.shp.shp`); hierarchy from barangay columns. |
| **Algorithm** | R-tree `sindex.intersection(point.bounds)` then point-in-polygon on candidates. |
| **Optimizations** | pyogrio engine, optional geometry simplify, `gpd.sjoin` for bulk. |
| **Output** | `barangay`, `barangay_psgc`, `municipality_psgc`, `province_psgc`, `region_psgc`, `matched`. No admin names above barangay. |
| **Batch API** | `map_dataframe(df, lat_col, lon_col)` → DataFrame with PSGC columns added. |

---

## Dual Execution Modes

| Mode | Best for | Backend idea | Typical use |
|------|----------|--------------|-------------|
| **Single** | 1–10K points, APIs, interactive | geomap_core style: one point → cache check → barangay-first (+ muni fallback) → PSGC indexes for names | `geomap_point(lat, lon)` or `map_coordinate(lat, lon)` |
| **Batch** | 10K+ points, ETL, Parquet/CSV | geomap_r_tree style: build point GeoDataFrame → `gpd.sjoin` with barangay layer → attach PSGC columns | `geomap_batch(df, lat_col, lon_col)` or `map_dataframe(...)` |

A **combined** implementation can:

- Use **single mode** by default for scalar/iterative calls.
- Use **batch mode** when input is a DataFrame (or list of coords above a threshold).
- Optionally **auto-choose** based on input length (e.g. if `len(df) > N`, use batch).

---

## What Is Taken from Each Codebase

| Feature | From geomap_core | From geomap_r_tree |
|---------|------------------|--------------------|
| Barangay-first lookup | ✓ | ✓ |
| R-tree / spatial index | ✓ (all 4 layers) | ✓ (barangay only) |
| Single-point API | ✓ `geomap_point` | ✓ `map_coordinate` |
| Batch API | — | ✓ `map_dataframe` |
| Full admin names (region, province, municipality, barangay) | ✓ | Only barangay name |
| PSGC code indexes (O(1) names) | ✓ | — (hierarchy from barangay row) |
| Municipality fallback (no barangay match) | ✓ | — |
| Coordinate cache (LRU) | ✓ | — |
| Pre-computed PH bounds | ✓ | — |
| pyogrio engine | — | ✓ |
| Geometry simplify option | — | ✓ |
| `gpd.sjoin` bulk join | — | ✓ |
| `extract_psgc_metadata()` (hierarchy from code string) | — | ✓ |

**Combined design:** Use geomap_core behavior for single-point (cache, names, fallback). Use geomap_r_tree behavior for batch (one barangay GDF, sjoin). Optionally add name resolution for batch by joining PSGC codes to small lookup tables built from the same shapefiles or from geomap_core-style indexes.

---

## Unified API Concept

A combined geomapper can expose:

| Method | Input | Output | Mode |
|--------|--------|--------|------|
| `geomap_point(lat, lon)` | Two floats | Dict: success, region, region_psgc, province, province_psgc, municipality, municipality_psgc, barangay, barangay_psgc, error, flags | Single |
| `geomap_batch(df, lat_col, lon_col, **kwargs)` | DataFrame + column names | DataFrame: original + PSGC columns (+ optional admin names) | Batch |
| `map_coordinate(lat, lon)` | Two floats | Dict: same as geomap_point or simplified (e.g. codes + matched) | Single (alias or simplified) |
| `map_dataframe(df, lat_col, lon_col)` | DataFrame + column names | DataFrame: original + PSGC columns | Batch |

Optional:

- `set_batch_threshold(N)` — use batch path when number of points ≥ N.
- `geomap_points(list_of_(lat,lon))` — list of coords; internally uses single loop with cache or batch depending on length.

---

## When to Use Which Mode

| Scenario | Prefer | Reason |
|----------|--------|--------|
| REST API or CLI: one coordinate per request | Single | Cache makes repeated/near-duplicate coords cheap; full names and errors in one call. |
| Enriching a table &lt; ~5K rows | Single (or small batch) | Overhead of building GeoDataFrame + sjoin may not pay off. |
| Enriching Parquet/CSV 10K+ rows | Batch | sjoin is vectorized; one pass over the barangay layer. |
| Real-time dashboard, one point at a time | Single | Low latency with cache. |
| Nightly ETL of 500K coordinates | Batch | Throughput and memory efficiency. |
| Need municipality when barangay has no match | Single (geomap_core path) | Fallback implemented in core; batch can add similar fallback if needed. |

**Rule of thumb:** Use **single** for interactive/low-volume; use **batch** for bulk datasets (e.g. ≥ 10K rows).

---

## Configuration Options

| Option | Single (geomap_core) | Batch (geomap_r_tree) | Combined default |
|--------|----------------------|------------------------|------------------|
| `shapefile_dir` | ✓ | ✓ | Required; same base path. |
| Subpaths | `Regions/`, `Provdists/`, `Municities/`, `BgySubMuns/` | `data/2023/BgySubMuns/` | Support both layouts or single config. |
| `cache_size` | 10_000 (LRU) | — | 10_000 |
| `simplify_tolerance` | — | 0.0001 | 0 for single; 0.0001 for batch (optional). |
| `drop_extra_cols` | — | True | True for batch GDF. |
| `batch_threshold` | — | — | e.g. 5000 (use batch if points ≥ this). |
| `return_names` (batch) | — | — | True: add region, province, municipality names (via PSGC lookup). |

---

## Output Formats

### Single-point (geomap_core style)

```python
{
    "success": True,
    "region": "National Capital Region",
    "region_psgc": 1300000000,
    "province": "Metro Manila",
    "province_psgc": 1380100000,
    "municipality": "City of Manila",
    "municipality_psgc": 1380100000,
    "barangay": "Ermita",
    "barangay_psgc": 1380106000,
    "error": None,
    "flags": []
}
```

### Batch (geomap_r_tree style, extendable)

DataFrame columns added:

- `barangay`, `barangay_psgc`, `municipality_psgc`, `province_psgc`, `region_psgc`, `matched`.

Optional (combined): `region`, `province`, `municipality` via PSGC code lookups.

### Hierarchical PSGC code (optional)

For downstream use, one column can store the full hierarchy, e.g.:

- `psgc_code`: 1380106000 (barangay level).
- `psgc_level`: `"barangay"` | `"municipality"` | `"province"` | `"region"`.

Parent codes derivable by string slicing or integer division (see geomap_r_tree `extract_psgc_metadata`).

---

## Performance Comparison

| Metric | Single (geomap_core) | Batch (geomap_r_tree) |
|--------|----------------------|------------------------|
| Init time | ~3.5 s (4 shapefiles + indexes) | ~1–2 s (barangay + pyogrio + simplify) |
| Per-point (cold) | ~2–3 ms | N/A (bulk) |
| Per-point (cached) | &lt;0.1 ms | N/A |
| 10K points | ~20–30 s (loop + cache) | ~5–15 s (one sjoin) |
| 500K points | Impractical (loop) | Minutes (single sjoin pass) |
| Memory | 4 GDFs + dict indexes | 1 GDF + points GDF |

**Conclusion:** Single mode wins for low volume and when cache hit rate is high; batch mode wins for large N.

---

## Implementation Notes

1. **Single mode**  
   Reuse or mirror geomap_core: load all four shapefiles, build barangay spatial index and PSGC name indexes, implement barangay-first + municipality fallback, and wrap the spatial lookup with `@lru_cache` (or equivalent). Validate with pre-computed Philippines bounds.

2. **Batch mode**  
   Reuse or mirror geomap_r_tree: load only the barangay shapefile (with pyogrio and optional simplify), build point GeoDataFrame from `(lat_col, lon_col)`, run `gpd.sjoin(points_gdf, barangay_gdf, predicate="within")`, then map columns to `barangay`, `barangay_psgc`, `municipality_psgc`, `province_psgc`, `region_psgc`, and `matched`. Optionally add name columns by joining PSGC codes to small lookup dicts built from the same or from the four shapefiles.

3. **Unified class**  
   One class can hold:
   - For single: same state as PSGCGeomapper (four GDFs + indexes + cache).
   - For batch: barangay GDF (or lazy-load when first batch call is made).
   Alternatively, two internal mappers (core + r_tree) and a thin facade that delegates by mode.

4. **Shapefile paths**  
   geomap_core expects `shapefile_dir/Regions/`, `.../Provdists/`, etc. geomap_r_tree expects `shapefile_dir/data/2023/BgySubMuns/`. Combined config can accept one base path and derive both layouts, or two optional overrides.

5. **Parquet/CSV pipeline**  
   Read table → extract lat/lon columns → if rows &gt; threshold, `geomap_batch(df, lat_col, lon_col)` → write enriched table (with optional single `psgc_code` + `psgc_level`).

---

## Usage Examples

### Single-point (combined or geomap_core)

```python
from pathlib import Path
from geomap.geomap_core import PSGCGeomapper

shapefile_dir = Path("philippines-psgc-shapefiles/data/2023")  # or parent with Regions/ etc.
mapper = PSGCGeomapper(shapefile_dir=str(shapefile_dir), cache_size=10000)

result = mapper.geomap_point(lat=14.5995, lon=120.9842)
if result["success"]:
    print(result["barangay"], result["municipality_psgc"])
else:
    print(result["error"], result["flags"])
```

### Batch (combined or geomap_r_tree)

```python
import pandas as pd
from geomap_r_tree.coord_to_psgc_rtree import CoordToPSGCMapper

mapper = CoordToPSGCMapper(shapefile_dir="philippines-psgc-shapefiles", simplify_tolerance=0.0001)
df = pd.read_parquet("parquet/001_projects_description_location_flattened.parquet")
enriched = mapper.map_dataframe(df, lat_col="latitude", lon_col="longitude")
# enriched has: barangay, barangay_psgc, municipality_psgc, province_psgc, region_psgc, matched
```

### Combined (conceptual)

```python
# One mapper, two modes
mapper = CombinedPSGCGeomapper(shapefile_dir="...", batch_threshold=5000)

# Single
r = mapper.geomap_point(14.5995, 120.9842)

# Batch (auto or explicit)
big_df = pd.read_parquet("...")
out = mapper.geomap_batch(big_df, lat_col="latitude", lon_col="longitude")
```

---

## Data Sources and Dependencies

- **Shapefiles:** Only the `philippines-psgc-shapefiles/data/2023/` (or equivalent) structure is required. For full single-point behavior (with municipality fallback and names), all four layers (Regions, ProvDists, MuniCities, BgySubMuns) are needed; for batch-only, barangay layer suffices.
- **Python:** geopandas, shapely, pandas. Optional: pyogrio (for faster batch load).
- **CRS:** All geometries in WGS84 (EPSG:4326) for lat/lon input.

---

## Summary

| Topic | Combined concept |
|-------|------------------|
| **Single mode** | geomap_core: barangay-first, cache, PSGC indexes, municipality fallback, full names + codes. |
| **Batch mode** | geomap_r_tree: one barangay GDF, R-tree, `gpd.sjoin`, add PSGC columns (and optionally names). |
| **API** | `geomap_point(lat, lon)` and `geomap_batch(df, lat_col, lon_col)` (or equivalent names). |
| **When** | Single for APIs and small N; batch for 10K+ rows and ETL. |
| **Config** | One shapefile base path, cache size, batch threshold, optional simplify for batch. |
| **Output** | Single: full dict; batch: DataFrame with PSGC columns (+ optional admin names and `psgc_code`/`psgc_level`). |

This document is the single reference for the combined geomap concept and how it unifies geomap_core and geomap_r_tree.
