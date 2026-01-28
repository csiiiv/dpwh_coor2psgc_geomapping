#!/usr/bin/env python3
"""Test script to verify imports work correctly."""

import sys
from pathlib import Path

print("Python path:")
for p in sys.path[:3]:
    print(f"  {p}")

print("\nCurrent directory:", Path.cwd())
print("Script location:", Path(__file__).parent)
print("Parent directory:", Path(__file__).parent.parent)

# Try importing from parent directory
sys.path.insert(0, str(Path(__file__).parent))

print("\nAttempting imports...")
try:
    from geomap_core import PSGCGeomapper, CoordinateCache
    print("✓ Successfully imported PSGCGeomapper, CoordinateCache")
except ImportError as e:
    print(f"✗ Failed to import geomap_core: {e}")

try:
    from geomap_utils import extract_coordinates, extract_component_coordinates
    print("✓ Successfully imported extract_coordinates, extract_component_coordinates")
except ImportError as e:
    print(f"✗ Failed to import geomap_utils: {e}")

print("\nAll imports successful!" if all else "\nSome imports failed!")
