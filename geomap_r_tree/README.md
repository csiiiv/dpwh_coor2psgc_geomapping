# PSGC R-tree Geomapper

High-performance coordinate to PSGC mapping using R-tree spatial indexing.

## Overview

This module provides optimized reverse geocoding for Philippine coordinates using GeoPandas R-tree spatial indexing. It is designed for bulk processing of thousands+ coordinates with optimal performance.

## Key Features

- **R-tree spatial indexing** - Reduces Point-in-Polygon tests from O(n) to O(log n)
- **Bulk processing** - Efficient batch processing using `gpd.sjoin`
- **Memory efficient** - Optional geometry simplification and column dropping
- **Fast I/O** - Uses `pyogrio` engine for 5x faster shapefile reading
- **PSGC hierarchy** - Automatic extraction of region, province, municipality, and barangay codes

## Installation

Ensure you have the required dependencies:

```bash
pip install geopandas shapely pyogrio rtree pandas
```

## Quick Start

### Single Coordinate Mapping

```python
from geomap_r_tree import CoordToPSGCMapper

# Initialize mapper
mapper = CoordToPSGCMapper(
    shapefile_dir="path/to/philippines-psgc-shapefiles",
    simplify_tolerance=0.0001,
    drop_extra_cols=True
)

# Map a single coordinate
result = mapper.map_coordinate(lat=14.5995, lon=120.9842)
print(result)
# Output:
# {
#     'barangay': 'Barangay 307',
#     'barangay_psgc': 1380603016,
#     'municipality_psgc': 1380603000,
#     'province_psgc': 1380600000,
#     'region_psgc': 1300000000,
#     'matched': True
# }
```

### Bulk DataFrame Processing

```python
import pandas as pd
from geomap_r_tree import CoordToPSGCMapper

# Initialize mapper
mapper = CoordToPSGCMapper("path/to/shapefiles")

# Create DataFrame with coordinates
df = pd.DataFrame({
    'project_id': ['P001', 'P002', 'P003'],
    'latitude': [14.5995, 10.3157, 7.0731],
    'longitude': [120.9842, 123.8854, 125.6128]
})

# Map all coordinates in bulk
results_df = mapper.map_dataframe(df, lat_col='latitude', lon_col='longitude')
print(results_df[['project_id', 'barangay', 'barangay_psgc', 'matched']])
```

### Extract PSGC Hierarchy

```python
# Extract PSGC hierarchy from barangay codes
psgc_df = mapper.extract_psgc_metadata(results_df[results_df['matched']])
print(psgc_df[['project_id', 'region_code', 'province_code', 
                'municipality_code', 'barangay_code']])
```

## Performance

The R-tree spatial index provides significant performance improvements:

- **Loading**: ~30-40 seconds with optimizations (pyogrio + simplification)
- **Single lookup**: O(log n) vs O(n) with naive search
- **Bulk processing**: Thousands of coordinates in seconds
- **Memory**: Reduced by ~50% with column dropping and geometry simplification

### Performance Comparison

```python
# Process 1000 coordinates
import time

npoints = 1000
test_df = pd.DataFrame({
    'lat': [14.5 + (i * 0.001) for i in range(npoints)],
    'lon': [120.9 + (i * 0.001) for i in range(npoints)]
})

start = time.time()
results = mapper.map_dataframe(test_df, lat_col='lat', lon_col='lon')
elapsed = time.time() - start

print(f"Processed {npoints} coordinates in {elapsed:.2f} seconds")
print(f"Throughput: {npoints/elapsed:.0f} coords/sec")
```

## API Reference

### CoordToPSGCMapper

#### `__init__(shapefile_dir, simplify_tolerance=0.0001, drop_extra_cols=True)`

Initialize the coordinate to PSGC mapper.

- **shapefile_dir**: Path to directory containing PSGC shapefiles
- **simplify_tolerance**: Geometry simplification tolerance in degrees (default: 0.0001 ≈ 11 meters)
- **drop_extra_cols**: Drop non-essential columns to reduce memory (default: True)

#### `map_coordinate(lat, lon, return_psgc_metadata=True)`

Map a single coordinate to PSGC administrative divisions.

- **lat**: Latitude coordinate
- **lon**: Longitude coordinate
- **return_psgc_metadata**: Whether to extract PSGC hierarchy (default: True)

**Returns**: Dict with PSGC information (barangay, barangay_psgc, municipality_psgc, province_psgc, region_psgc, matched)

#### `map_dataframe(df, lat_col, lon_col, how='left', return_psgc_metadata=True)`

Bulk map coordinates in a DataFrame using spatial join.

- **df**: Input DataFrame with coordinate columns
- **lat_col**: Name of latitude column
- **lon_col**: Name of longitude column
- **how**: Join type - 'left' (keep all) or 'inner' (matched only)
- **return_psgc_metadata**: Whether to extract PSGC hierarchy (default: True)

**Returns**: DataFrame with PSGC columns added

#### `extract_psgc_metadata(df, psgc_col='barangay_psgc')`

Extract PSGC hierarchy from barangay PSGC codes.

- **df**: DataFrame containing PSGC codes
- **psgc_col**: Name of column containing PSGC codes (default: 'barangay_psgc')

**Returns**: DataFrame with PSGC hierarchy columns (region_code, province_code, municipality_code, barangay_code)

#### `get_statistics()`

Get statistics about loaded shapefile and index.

**Returns**: Dict with statistics (total_barangays, crs, simplify_tolerance, columns)

## PSGC Code Structure

PSGC codes follow a hierarchical structure:

- **Region**: First 2 digits (e.g., "13" = NCR)
- **Province**: Digits 3-5 (e.g., "806" = Manila)
- **Municipality**: Digits 6-7 (e.g., "03" = Manila City)
- **Barangay**: Digits 8-10 (e.g., "016" = Barangay 307)

Example: `1380603016`
- Region: 13 (NCR)
- Province: 806 (Manila)
- Municipality: 03 (Manila City)
- Barangay: 016 (Barangay 307)

## Examples

See `example_usage.py` for comprehensive examples including:

1. Single coordinate mapping
2. Bulk DataFrame processing
3. Performance comparison
4. DPWH project data processing
5. Mapper statistics

Run examples:

```bash
cd geomap_r_tree
python example_usage.py
```

## Shapefile Requirements

The module expects barangay shapefiles in this structure:

```
shapefile_dir/
└── data/
    └── 2023/
        └── BgySubMuns/
            └── PH_Adm4_BgySubMuns.shp.shp
```

The shapefile must contain these columns:
- `adm1_psgc`: Region PSGC code
- `adm2_psgc`: Province PSGC code
- `adm3_psgc`: Municipality PSGC code
- `adm4_psgc`: Barangay PSGC code
- `adm4_en`: Barangay name
- `geometry`: Polygon geometry

## Troubleshooting

### Coordinate Not Found

1. **Coordinate swap**: Ensure (longitude, latitude) order for shapely Point objects
2. **Boundary issues**: Points exactly on borders may fail; consider using `predicate="intersects"` instead of `"within"`
3. **CRS mismatch**: Verify shapefile is in EPSG:4326 (WGS84)

### Performance Issues

1. **Increase simplify_tolerance** for faster but less accurate results
2. **Use drop_extra_cols=True** to reduce memory footprint
3. **Process in batches** for extremely large datasets (>100k coordinates)

## Comparison with geomap Module

This `geomap_r_tree` module is independent of the existing `geomap` module:

| Feature | geomap (PSGCGeomapper) | geomap_r_tree (CoordToPSGCMapper) |
|---------|-------------------------|-----------------------------------|
| Approach | Barangay-first + caching | R-tree spatial indexing |
| Best for | Individual lookups with caching | Bulk batch processing |
| Lookup speed | Fast with caching | Fast for all queries |
| Memory | Higher (all levels loaded) | Lower (barangay only) |
| Dependencies | geopandas, shapely | geopandas, shapely, pyogrio, rtree |

## License

DPWH Geomap Team

## References

- Implementation guide: `docs/geopandas_r_tree.md`
- GeoPandas documentation: https://geopandas.org/
- PSGC data: Philippine Statistics Authority
