"""
Combined PSGC Geomapper: single-point (geomap_core) + batch (geomap_r_tree).

Unified API:
- geomap_point(lat, lon) for single lookups (cache, full names, municipality fallback).
- geomap_batch(df, lat_col, lon_col) for bulk enrichment (R-tree, gpd.sjoin).

Usage:
    >>> from combined_geomap import CombinedPSGCGeomapper
    >>> mapper = CombinedPSGCGeomapper("philippines-psgc-shapefiles")
    >>> result = mapper.geomap_point(14.5995, 120.9842)
    >>> df = mapper.geomap_batch(df, lat_col="latitude", lon_col="longitude")
"""

from .combined_geomapper import CombinedPSGCGeomapper
from .config import GeomapConfig, resolve_config
from .single import get_single_mapper, get_cache_stats
from .batch import get_batch_mapper

__all__ = [
    "CombinedPSGCGeomapper",
    "GeomapConfig",
    "resolve_config",
    "get_single_mapper",
    "get_batch_mapper",
    "get_cache_stats",
]

__version__ = "1.0.0"
