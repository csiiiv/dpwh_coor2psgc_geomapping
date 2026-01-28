#!/usr/bin/env python3
"""
PSGC Geomapping Module

A modular library for performing spatial lookups against Philippine PSGC shapefiles.

Core Components:
    - PSGCGeomapper: Main class for geomapping coordinates (barangay-first approach)
    - CoordToPSGCMapper: R-tree optimized mapper for bulk coordinate processing
    - CoordinateCache: LRU cache for coordinate lookups
    - extract_coordinates: Extract lat/lon from various data structures
    - extract_component_coordinates: Extract per-component coordinates
    - validate_coordinates: Validate coordinate values
    - extract_lat_lon_from_record: Extract coordinates from database records

Quick Start:
    >>> from geomap import PSGCGeomapper
    >>> mapper = PSGCGeomapper("path/to/shapefiles")
    >>> result = mapper.geomap_point(14.5995, 120.9842)
    >>> print(result['barangay'])  # e.g., 'Ermita'
    
Bulk Processing with R-tree:
    >>> from geomap import CoordToPSGCMapper
    >>> mapper = CoordToPSGCMapper("path/to/shapefiles")
    >>> df = pd.DataFrame({'lat': [14.5995, 14.6000], 'lon': [120.9842, 120.9850]})
    >>> results = mapper.map_dataframe(df, lat_col='lat', lon_col='lon')
"""

from .geomap_core import PSGCGeomapper, CoordinateCache
from .geomap_utils import (
    extract_coordinates,
    extract_component_coordinates,
    extract_lat_lon_from_record,
    validate_coordinates,
    normalize_coordinate,
)
try:
    from geomap_r_tree.coord_to_psgc_rtree import CoordToPSGCMapper
except ImportError:
    CoordToPSGCMapper = None  # type: ignore[misc, assignment]

__all__ = [
    "PSGCGeomapper",
    "CoordToPSGCMapper",
    "CoordinateCache",
    "extract_coordinates",
    "extract_component_coordinates",
    "extract_lat_lon_from_record",
    "validate_coordinates",
    "normalize_coordinate",
]

__version__ = '1.1.0'
__author__ = 'DPWH Geomap Team'
