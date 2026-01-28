"""
Single-point geomapping using geomap_core.

Provides full PSGC names + codes, municipality fallback, and LRU cache.
Used by CombinedPSGCGeomapper for low-volume and interactive lookups.
"""

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict

if TYPE_CHECKING:
    from .config import GeomapConfig

logger = logging.getLogger(__name__)


def get_single_mapper(config: "GeomapConfig"):
    """
    Build and return a PSGCGeomapper instance for single-point lookups.

    Uses geomap.geomap_core.PSGCGeomapper with the resolved single_mode_dir.
    Validates that required shapefile subdirs exist before creating the mapper.

    Args:
        config: GeomapConfig with shapefile_base and cache_size.

    Returns:
        PSGCGeomapper instance (geomap_point(lat, lon) -> full result dict).

    Raises:
        FileNotFoundError: If single-mode shapefile directories are missing.
    """
    from geomap.geomap_core import PSGCGeomapper

    config.validate_single_mode_paths()
    single_dir = str(config.single_mode_dir)
    mapper = PSGCGeomapper(shapefile_dir=single_dir, cache_size=config.cache_size)
    logger.info("Single-point mapper initialized (geomap_core)")
    return mapper


def geomap_point(mapper: Any, lat: float, lon: float) -> Dict[str, Any]:
    """
    Perform a single-point geomap lookup.

    Args:
        mapper: PSGCGeomapper instance (from get_single_mapper).
        lat: Latitude.
        lon: Longitude.

    Returns:
        Dict with success, region, region_psgc, province, province_psgc,
        municipality, municipality_psgc, barangay, barangay_psgc, error, flags.
    """
    return mapper.geomap_point(lat, lon)


def get_cache_stats(mapper: Any) -> Dict[str, Any]:
    """Return cache statistics from the single-point mapper if available."""
    if hasattr(mapper, "get_cache_stats"):
        return mapper.get_cache_stats()
    return {}
