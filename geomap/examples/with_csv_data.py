#!/usr/bin/env python3
"""
Example of geomapping data from CSV files.

This demonstrates using geomap_utils to extract coordinates from
database records or CSV data.
"""

import sys
import csv
from pathlib import Path

# Add parent directory to path to import geomap module
sys.path.insert(0, str(Path(__file__).parent.parent))

from geomap_core import PSGCGeomapper
from geomap_utils import extract_lat_lon_from_record, validate_coordinates

# Initialize the geomapper
shapefile_dir = Path("../philippines-psgc-shapefiles/data/2023")
mapper = PSGCGeomapper(shapefile_dir)

print("=" * 80)
print("PSGC GEOMAPPER - CSV DATA EXAMPLE")
print("=" * 80)

# Example CSV data (in practice, read from file)
csv_data = [
    {
        "project_id": "P001",
        "name": "Manila Bay Bridge",
        "latitude": 14.5995,
        "longitude": 120.9842
    },
    {
        "project_id": "P002",
        "name": "Makati Highway",
        "lat": 14.5833,
        "lng": 121.0167  # Note: non-standard column name
    },
    {
        "project_id": "P003",
        "name": "Quezon City School",
        "lat": 14.6091,
        "lon": 121.0223
    },
    {
        "project_id": "P004",
        "name": "Cebu Port",
        "lat": None,  # Missing coordinates
        "lon": None
    },
    {
        "project_id": "P005",
        "name": "Invalid Coord",
        "lat": "invalid",  # Invalid coordinates
        "lon": "also_invalid"
    }
]

print("\n📊 Processing project records:")
print("-" * 80)

for record in csv_data:
    project_id = record.get("project_id")
    name = record.get("name")
    
    # Extract coordinates with custom field names
    lat, lon = extract_lat_lon_from_record(
        record, 
        lat_fields=["latitude", "lat"],
        lon_fields=["longitude", "lon", "lng"]
    )
    
    if lat is None or lon is None:
        print(f"\n⚠️  {project_id} ({name})")
        print(f"   No coordinates found")
        continue
    
    # Validate coordinates
    is_valid, error = validate_coordinates(lat, lon)
    if not is_valid:
        print(f"\n❌ {project_id} ({name})")
        print(f"   Invalid coordinates: {error}")
        continue
    
    # Perform geomapping
    result = mapper.geomap_point(lat, lon)
    
    print(f"\n✅ {project_id} ({name})")
    print(f"   Coordinates: ({lat}, {lon})")
    
    if result['success']:
        print(f"   Location: {result['barangay']}, {result['municipality']}, {result['province']}")
        print(f"   PSGC Codes:")
        print(f"      Barangay:    {result['barangay_psgc']}")
        print(f"      Municipality: {result['municipality_psgc']}")
        print(f"      Province:    {result['province_psgc']}")
        print(f"      Region:      {result['region_psgc']}")
    else:
        print(f"   ❌ Geomapping failed: {result['error']}")

print("\n" + "=" * 80)
