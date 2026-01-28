#!/usr/bin/env python3
"""
PSGC R-tree Geomapping Module

A standalone, independent module for high-performance coordinate to PSGC mapping
using R-tree spatial indexing. This module is designed for bulk processing
of coordinates with optimal performance.

Key Features:
- R-tree spatial indexing for O(log n) Point-in-Polygon lookups
- Bulk processing with gpd.sjoin for thousands+ coordinates
- Memory-efficient with optional geometry simplification
- pyogrio engine for 5x faster shapefile reading
- PSGC hierarchy extraction via string slicing

Performance Optimizations:
- Reduces Point-in-Polygon tests from O(n) to O(log n) using R-tree
- Geometry simplification reduces vertex count for faster PiP math
- Column dropping reduces memory footprint
- pyogrio engine for faster IO

Based on: docs/geopandas_r_tree.md

Usage:
    >>> from geomap_r_tree import CoordToPSGCMapper
    >>> mapper = CoordToPSGCMapper("path/to/shapefiles")
    >>> 
    >>> # Single coordinate
    >>> result = mapper.map_coordinate(lat=14.5995, lon=120.9842)
    >>> print(result['barangay'])  # e.g., 'Barangay 307'
    >>> 
    >>> # Bulk processing
    >>> df = pd.DataFrame({'lat': [14.5995, 14.6000], 'lon': [120.9842, 120.9850]})
    >>> results = mapper.map_dataframe(df, lat_col='lat', lon_col='lon')
"""

from .coord_to_psgc_rtree import CoordToPSGCMapper

__all__ = [
    'CoordToPSGCMapper'
]

__version__ = '1.0.0'
__author__ = 'DPWH Geomap Team'
