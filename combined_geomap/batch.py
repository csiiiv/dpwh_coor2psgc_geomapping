"""
Batch geomapping using geomap_r_tree.

Uses R-tree and gpd.sjoin for high-throughput DataFrame enrichment.
Used by CombinedPSGCGeomapper for large datasets (e.g. Parquet, CSV).
"""

import logging
from typing import TYPE_CHECKING, Any, Optional

import pandas as pd

if TYPE_CHECKING:
    from .config import GeomapConfig

logger = logging.getLogger(__name__)


def get_batch_mapper(config: "GeomapConfig"):
    """
    Build and return a CoordToPSGCMapper instance for batch lookups.

    Uses geomap_r_tree.coord_to_psgc_rtree.CoordToPSGCMapper with the
    resolved batch_mode_dir. Validates that the barangay shapefile exists.

    Args:
        config: GeomapConfig with shapefile_base, simplify_tolerance, drop_extra_cols.

    Returns:
        CoordToPSGCMapper instance (map_dataframe(df, lat_col, lon_col) -> enriched DataFrame).

    Raises:
        FileNotFoundError: If batch-mode barangay shapefile is missing.
    """
    from geomap_r_tree.coord_to_psgc_rtree import CoordToPSGCMapper

    config.validate_batch_mode_path()
    batch_dir = str(config.batch_mode_dir)
    mapper = CoordToPSGCMapper(
        shapefile_dir=batch_dir,
        simplify_tolerance=config.simplify_tolerance,
        drop_extra_cols=config.drop_extra_cols,
    )
    logger.info("Batch mapper initialized (geomap_r_tree)")
    return mapper


def geomap_dataframe(
    mapper: Any,
    df: pd.DataFrame,
    lat_col: str,
    lon_col: str,
    how: str = "left",
    return_psgc_metadata: bool = True,
) -> pd.DataFrame:
    """
    Enrich a DataFrame with PSGC columns via spatial join.

    Args:
        mapper: CoordToPSGCMapper instance (from get_batch_mapper).
        df: Input DataFrame with latitude and longitude columns.
        lat_col: Name of latitude column.
        lon_col: Name of longitude column.
        how: Join type: 'left' (keep all rows) or 'inner' (matched only).
        return_psgc_metadata: Passed to mapper.map_dataframe (legacy flag).

    Returns:
        DataFrame with original columns plus: barangay, barangay_psgc,
        municipality_psgc, province_psgc, region_psgc, matched.
    """
    return mapper.map_dataframe(
        df,
        lat_col=lat_col,
        lon_col=lon_col,
        how=how,
        return_psgc_metadata=return_psgc_metadata,
    )
