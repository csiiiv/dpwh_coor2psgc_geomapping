#!/usr/bin/env python3
"""
Example of geomapping JSON data from various sources.

This demonstrates using geomap_utils.extract_coordinates() to handle
different JSON data structures commonly found in APIs and databases.
"""

import sys
import json
from pathlib import Path

# Add parent directory to path to import geomap module
sys.path.insert(0, str(Path(__file__).parent.parent))

from geomap_core import PSGCGeomapper
from geomap_utils import extract_coordinates, extract_component_coordinates

# Initialize the geomapper
shapefile_dir = Path("../philippines-psgc-shapefiles/data/2023")
mapper = PSGCGeomapper(shapefile_dir)

print("=" * 80)
print("PSGC GEOMAPPER - JSON DATA EXAMPLES")
print("=" * 80)

# Example 1: Simple flat structure with top-level coordinates
example1 = {
    "id": "PROJECT-001",
    "name": "Sample Infrastructure Project",
    "latitude": 14.5995,
    "longitude": 120.9842
}

print("\n📋 Example 1: Flat structure")
print(json.dumps(example1, indent=2))
lat, lon = extract_coordinates(example1)
result = mapper.geomap_point(lat, lon)
print(f"→ Located in: {result['barangay']}, {result['municipality']}, {result['province']}\n")

# Example 2: Nested data structure
example2 = {
    "project_id": "PROJECT-002",
    "project_name": "Bridge Construction",
    "data": {
        "location": {
            "name": "Project Site",
            "coordinates": {
                "latitude": 14.6091,
                "longitude": 121.0223
            }
        }
    }
}

print("\n📋 Example 2: Nested structure with location object")
print(json.dumps(example2, indent=2))
lat, lon = extract_coordinates(example2)
result = mapper.geomap_point(lat, lon)
print(f"→ Located in: {result['barangay']}, {result['municipality']}, {result['province']}\n")

# Example 3: API-style with components array
example3 = {
    "id": "PROJECT-003",
    "name": "Multi-site Infrastructure",
    "components": [
        {
            "componentId": "COMP-001",
            "name": "Site A",
            "coordinates": {
                "latitude": 14.5833,
                "longitude": 121.0167
            }
        },
        {
            "componentId": "COMP-002",
            "name": "Site B",
            "coordinates": {
                "latitude": 14.5547,
                "longitude": 121.0244
            }
        }
    ]
}

print("\n📋 Example 3: Multi-component project")
print(json.dumps(example3, indent=2))

# Process main project coordinates
lat, lon = extract_coordinates(example3)
if lat and lon:
    result = mapper.geomap_point(lat, lon)
    print(f"\n📍 Main project location: {result['barangay']}, {result['municipality']}")

# Process component-level coordinates
component_coords = extract_component_coordinates(example3)
if component_coords:
    print(f"\n📦 Component locations:")
    for cc in component_coords:
        result = mapper.geomap_point(cc['lat'], cc['lon'])
        print(f"   {cc['component_id']}: {result['barangay']}, {result['municipality']}")

# Example 4: DPWH API style with top-level coordinates array
example4 = {
    "id": "PROJECT-004",
    "name": "DPWH Contract Project",
    "coordinates": [
        {"componentId": "P1", "latitude": 14.5995, "longitude": 120.9842},
        {"componentId": "P2", "latitude": 14.6091, "longitude": 121.0223}
    ]
}

print("\n📋 Example 4: DPWH API-style coordinates array")
print(json.dumps(example4, indent=2))

component_coords = extract_component_coordinates(example4)
if component_coords:
    print(f"\n📦 Component locations:")
    for cc in component_coords:
        result = mapper.geomap_point(cc['lat'], cc['lon'])
        print(f"   {cc['component_id']}: {result['barangay']}, {result['municipality']}")

print("\n" + "=" * 80)
