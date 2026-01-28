"""
Build PSGC code -> name lookups from shapefiles for enriching batch results.

Used to add psgc_region, psgc_province, psgc_municipality names when
batch mapper returns only codes (barangay name comes from batch result).
"""

import logging
from pathlib import Path
from typing import Dict, Optional

import geopandas as gpd

logger = logging.getLogger(__name__)


def build_psgc_name_lookups(
    shapefile_dir: Path,
    use_pyogrio: bool = True,
) -> tuple[Dict[int, str], Dict[int, str], Dict[int, str]]:
    """
    Build region_psgc -> name, province_psgc -> name, municipality_psgc -> name.

    Args:
        shapefile_dir: Path to data/2023 (contains Regions/, Provdists/, Municipalities/).
        use_pyogrio: Use pyogrio engine for faster read when available.

    Returns:
        (psgc_to_region, psgc_to_province, psgc_to_municipality)
    """
    base = Path(shapefile_dir)
    engine = "pyogrio" if use_pyogrio else None
    psgc_to_region: Dict[int, str] = {}
    psgc_to_province: Dict[int, str] = {}
    psgc_to_municipality: Dict[int, str] = {}

    # Regions
    region_shp = base / "Regions" / "PH_Adm1_Regions.shp.shp"
    if region_shp.is_file():
        gdf = gpd.read_file(region_shp, engine=engine, columns=["adm1_psgc", "adm1_en"])
        for _, row in gdf.iterrows():
            try:
                code = int(row["adm1_psgc"])
                name = row.get("adm1_en") or ""
                if name:
                    psgc_to_region[code] = str(name)
            except (TypeError, ValueError):
                pass
        logger.info("Loaded %d region names", len(psgc_to_region))
    else:
        logger.warning("Region shapefile not found: %s", region_shp)

    # Provinces
    prov_shp = base / "Provdists" / "PH_Adm2_ProvDists.shp.shp"
    if prov_shp.is_file():
        gdf = gpd.read_file(prov_shp, engine=engine, columns=["adm2_psgc", "adm2_en"])
        for _, row in gdf.iterrows():
            try:
                code = int(row["adm2_psgc"])
                name = row.get("adm2_en") or ""
                if name:
                    psgc_to_province[code] = str(name)
            except (TypeError, ValueError):
                pass
        logger.info("Loaded %d province names", len(psgc_to_province))
    else:
        logger.warning("Province shapefile not found: %s", prov_shp)

    # Municipalities
    muni_shp = base / "Municities" / "PH_Adm3_MuniCities.shp.shp"
    if muni_shp.is_file():
        gdf = gpd.read_file(muni_shp, engine=engine, columns=["adm3_psgc", "adm3_en"])
        for _, row in gdf.iterrows():
            try:
                code = int(row["adm3_psgc"])
                name = row.get("adm3_en") or ""
                if name:
                    psgc_to_municipality[code] = str(name)
            except (TypeError, ValueError):
                pass
        logger.info("Loaded %d municipality names", len(psgc_to_municipality))
    else:
        logger.warning("Municipality shapefile not found: %s", muni_shp)

    return psgc_to_region, psgc_to_province, psgc_to_municipality
