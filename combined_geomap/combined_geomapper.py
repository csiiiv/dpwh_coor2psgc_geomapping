"""
Unified PSGC geomapper: single-point (geomap_core) + batch (geomap_r_tree).

Exposes geomap_point(lat, lon) and geomap_batch(df, lat_col, lon_col) with
lazy-loaded backends and a single configuration (path resolution, cache size, batch threshold).
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

import pandas as pd

from .batch import get_batch_mapper, geomap_dataframe as batch_geomap_dataframe
from .config import GeomapConfig, resolve_config
from .single import get_single_mapper, geomap_point as single_geomap_point, get_cache_stats

logger = logging.getLogger(__name__)


class CombinedPSGCGeomapper:
    """
    Unified geomapper with single-point and batch modes.

    Single mode uses geomap_core (full names, municipality fallback, LRU cache).
    Batch mode uses geomap_r_tree (R-tree, gpd.sjoin). Mappers are created
    lazily on first use.
    """

    def __init__(
        self,
        shapefile_dir: Union[str, Path],
        cache_size: int = 10_000,
        batch_threshold: int = 5_000,
        # IMPORTANT: default to NO geometry simplification to preserve boundaries exactly.
        simplify_tolerance: float = 0.0,
        drop_extra_cols: bool = True,
        return_names_in_batch: bool = False,
        config: Optional[GeomapConfig] = None,
    ):
        """
        Initialize the combined geomapper.

        Args:
            shapefile_dir: Base path to PSGC shapefiles (repo root or .../data/2023).
            cache_size: LRU cache size for single-point lookups.
            batch_threshold: Minimum number of rows to recommend batch mode (informational).
            simplify_tolerance: Geometry simplification for batch mapper (degrees).
            drop_extra_cols: Whether batch mapper drops non-essential columns.
            return_names_in_batch: If True, batch results can include region/province/municipality
                names (requires single mapper; not yet implemented).
            config: Optional pre-built GeomapConfig; if provided, shapefile_dir and other
                options are ignored except where overridden.
        """
        if config is not None:
            self._config = config
        else:
            self._config = resolve_config(
                shapefile_dir=shapefile_dir,
                cache_size=cache_size,
                batch_threshold=batch_threshold,
                simplify_tolerance=simplify_tolerance,
                drop_extra_cols=drop_extra_cols,
                return_names_in_batch=return_names_in_batch,
            )
        self._single_mapper: Any = None
        self._batch_mapper: Any = None

    @property
    def config(self) -> GeomapConfig:
        return self._config

    def _ensure_single_mapper(self) -> None:
        if self._single_mapper is None:
            self._single_mapper = get_single_mapper(self._config)

    def _ensure_batch_mapper(self) -> None:
        if self._batch_mapper is None:
            self._batch_mapper = get_batch_mapper(self._config)

    def geomap_point(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Single-point geomap: (lat, lon) -> full PSGC result dict.

        Uses geomap_core (barangay-first, cache, municipality fallback, full names).

        Args:
            lat: Latitude.
            lon: Longitude.

        Returns:
            Dict with success, region, region_psgc, province, province_psgc,
            municipality, municipality_psgc, barangay, barangay_psgc, error, flags.
        """
        self._ensure_single_mapper()
        return single_geomap_point(self._single_mapper, lat, lon)

    def geomap_batch(
        self,
        df: pd.DataFrame,
        lat_col: str,
        lon_col: str,
        how: str = "left",
        return_psgc_metadata: bool = True,
    ) -> pd.DataFrame:
        """
        Batch geomap: add PSGC columns to a DataFrame via spatial join.

        Uses geomap_r_tree (R-tree, gpd.sjoin). Best for 10K+ rows.

        Args:
            df: Input DataFrame with latitude and longitude columns.
            lat_col: Name of latitude column.
            lon_col: Name of longitude column.
            how: Join type: 'left' (keep all rows) or 'inner' (matched only).
            return_psgc_metadata: Passed to underlying mapper.

        Returns:
            DataFrame with original columns plus: barangay, barangay_psgc,
            municipality_psgc, province_psgc, region_psgc, matched.
        """
        self._ensure_batch_mapper()
        return batch_geomap_dataframe(
            self._batch_mapper,
            df,
            lat_col=lat_col,
            lon_col=lon_col,
            how=how,
            return_psgc_metadata=return_psgc_metadata,
        )

    def get_cache_stats(self) -> Dict[str, Any]:
        """Return cache statistics for single-point lookups (if single mapper has been used)."""
        if self._single_mapper is None:
            return {}
        return get_cache_stats(self._single_mapper)

    def map_coordinate(self, lat: float, lon: float) -> Dict[str, Any]:
        """Alias for geomap_point(lat, lon)."""
        return self.geomap_point(lat, lon)

    def map_dataframe(
        self,
        df: pd.DataFrame,
        lat_col: str,
        lon_col: str,
        how: str = "left",
        return_psgc_metadata: bool = True,
    ) -> pd.DataFrame:
        """Alias for geomap_batch(...)."""
        return self.geomap_batch(
            df, lat_col=lat_col, lon_col=lon_col, how=how, return_psgc_metadata=return_psgc_metadata
        )
