# PSGC Geomapping Library

A modular Python library for performing spatial lookups against Philippine PSGC (Philippine Standard Geographic Code) shapefiles. Optimized for high-performance coordinate-to-PSGC mapping with ~200x speedup using barangay-first spatial lookup.

## 🚀 Quick Start

### Installation

```bash
pip install geopandas shapely pandas
```

### Basic Usage

```python
from geomap import PSGCGeomapper

# Initialize geomapper
mapper = PSGCGeomapper("path/to/shapefiles/data/2023")

# Perform geomapping
result = mapper.geomap_point(lat=14.5995, lon=120.9842)

if result['success']:
    print(f"Barangay: {result['barangay']}")
    print(f"Municipality: {result['municipality']}")
    print(f"Province: {result['province']}")
    print(f"Region: {result['region']}")
    print(f"PSGC Code: {result['barangay_psgc']}")
else:
    print(f"Error: {result['error']}")
```

## 📦 Modules

### geomap_core.py

**Classes:**

- **PSGCGeomapper**: Main geomapping class
  - `geomap_point(lat, lon)`: Perform spatial lookup
  - `geomap_point_simple(lat, lon)`: Simplified version (returns None on failure)
  - `get_cache_stats()`: Get cache performance statistics

- **CoordinateCache**: LRU cache for coordinate lookups
  - `get(lat, lon)`: Retrieve cached result
  - `put(lat, lon, result)`: Store result
  - `stats()`: Get cache statistics

### geomap_utils.py

**Functions:**

- `extract_coordinates(data)`: Extract lat/lon from various data structures
- `extract_component_coordinates(data)`: Extract per-component coordinates
- `extract_lat_lon_from_record(record, lat_fields, lon_fields)`: Extract from database records
- `validate_coordinates(lat, lon, bounds)`: Validate coordinate values
- `normalize_coordinate(value)`: Normalize to float

### geomap_tar_projects.py

Script for processing JSON files from tar archives with PSGC enrichment.

## 📋 Usage Examples

### Example 1: Simple Coordinate Lookup

```python
from geomap import PSGCGeomapper

mapper = PSGCGeomapper("path/to/shapefiles/data/2023")
result = mapper.geomap_point(14.5995, 120.9842)

print(f"Located in: {result['barangay']}, {result['municipality']}")
```

### Example 2: JSON Data Processing

```python
from geomap import PSGCGeomapper, extract_coordinates, extract_component_coordinates

mapper = PSGCGeomapper("path/to/shapefiles/data/2023")

# Handle various JSON structures
data = {
    "project": "Bridge Construction",
    "data": {
        "location": {
            "coordinates": {
                "latitude": 14.5995,
                "longitude": 120.9842
            }
        }
    }
}

lat, lon = extract_coordinates(data)
result = mapper.geomap_point(lat, lon)
```

### Example 3: CSV/Database Records

```python
from geomap import PSGCGeomapper, extract_lat_lon_from_record, validate_coordinates

mapper = PSGCGeomapper("path/to/shapefiles/data/2023")

records = [
    {"id": 1, "name": "Project A", "lat": 14.5995, "lon": 120.9842},
    {"id": 2, "name": "Project B", "lat": 14.5833, "lon": 121.0167},
]

for record in records:
    lat, lon = extract_lat_lon_from_record(record)
    is_valid, error = validate_coordinates(lat, lon)
    
    if is_valid:
        result = mapper.geomap_point(lat, lon)
        record['barangay'] = result['barangay']
        record['municipality'] = result['municipality']
```

### Example 4: Processing Tar Archive

```bash
# Command line usage
python geomap_tar_projects.py \
    --tar_file projects.tar \
    --shapefile_dir path/to/shapefiles/data/2023 \
    --output_dir output/
```

## 📊 Return Value Structure

The `geomap_point()` method returns a dictionary with the following keys:

```python
{
    'success': bool,              # Whether geomapping succeeded
    'region': str or None,       # Region name
    'region_psgc': int or None,  # Region PSGC code
    'province': str or None,      # Province name
    'province_psgc': int or None, # Province PSGC code
    'municipality': str or None, # Municipality name
    'municipality_psgc': int or None, # Municipality PSGC code
    'barangay': str or None,     # Barangay name
    'barangay_psgc': int or None, # Barangay PSGC code
    'error': str or None,        # Error message if failed
    'flags': list               # Status flags (e.g., 'no_barangay_match')
}
```

## 🗂️ Required Shapefiles

The geomapper expects shapefiles in this directory structure:

```
path/to/shapefiles/data/2023/
├── Regions/
│   ├── PH_Adm1_Regions.shp.shp
│   ├── PH_Adm1_Regions.shp.shx
│   ├── PH_Adm1_Regions.shp.dbf
│   ├── PH_Adm1_Regions.shp.prj
│   └── PH_Adm1_Regions.shp.cpg
├── Provdists/
│   ├── PH_Adm2_ProvDists.shp.shp
│   ├── PH_Adm2_ProvDists.shp.shx
│   ├── PH_Adm2_ProvDists.shp.dbf
│   ├── PH_Adm2_ProvDists.shp.prj
│   └── PH_Adm2_ProvDists.shp.cpg
├── Municities/
│   ├── PH_Adm3_MuniCities.shp.shp
│   ├── PH_Adm3_MuniCities.shp.shx
│   ├── PH_Adm3_MuniCities.shp.dbf
│   ├── PH_Adm3_MuniCities.shp.prj
│   └── PH_Adm3_MuniCities.shp.cpg
└── BgySubMuns/
    ├── PH_Adm4_BgySubMuns.shp.shp
    ├── PH_Adm4_BgySubMuns.shp.shx
    ├── PH_Adm4_BgySubMuns.shp.dbf
    ├── PH_Adm4_BgySubMuns.shp.prj
    └── PH_Adm4_BgySubMuns.shp.cpg
```

Minimum required files per shapefile:
- `.shp.shp` - Main geometry file
- `.shp.shx` - Spatial index (required for performance)
- `.shp.dbf` - Attribute data

Optional but recommended:
- `.shp.prj` - Projection definition
- `.shp.cpg` - Encoding information

## ⚡ Performance Optimizations

1. **Barangay-First Lookup**: Single spatial query against barangay polygons instead of 4 hierarchical queries
2. **Coordinate Caching**: LRU cache for duplicate coordinates (~99% hit rate typical)
3. **Spatial Indexing**: R-tree indexes for fast point-in-polygon queries

**Benchmark**: ~200x speedup (2.5 queries/sec → 490 queries/sec)

## 🎯 Coordinate Extraction Priority

The `extract_coordinates()` function checks multiple priority levels:

1. Top-level `latitude`/`longitude` or `lat`/`lon`
2. Nested `data.latitude`/`data.longitude`
3. `location.coordinates` object
4. First component's coordinates

## 🔧 Configuration

### Cache Size

Adjust cache size based on your dataset:

```python
# Default: 10,000 entries
mapper = PSGCGeomapper("path/to/shapefiles", cache_size=10000)

# Larger cache for big datasets
mapper = PSGCGeomapper("path/to/shapefiles", cache_size=50000)
```

### Custom Coordinate Bounds

```python
from geomap_utils import validate_coordinates

# Philippines bounds (default)
bounds = {
    'lat': (4, 22),
    'lon': (116, 127)
}

is_valid, error = validate_coordinates(lat, lon, bounds=bounds)
```

## 📝 Examples

See the `examples/` directory for more detailed examples:

- `simple_usage.py` - Basic coordinate lookup
- `with_json_data.py` - Processing JSON structures
- `with_csv_data.py` - Processing CSV files
- `with_database_records.py` - Database record enrichment

## 🤝 Contributing

To adapt this for other data formats:

1. Use `extract_coordinates()` or create custom extraction logic
2. Call `mapper.geomap_point(lat, lon)` with your coordinates
3. Process the result as needed for your data format

The core `geomap_point()` function only needs latitude and longitude values and will return all PSGC information.

## 📄 License

MIT License - See LICENSE file for details.

## 🔗 References

- [Philippines PSGC Shapefiles](https://github.com/altcoder/philippines-psgc-shapefiles)
- [PSGC 4Q 2023 Data](https://psa.gov.ph/classification/psgc)
