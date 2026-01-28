#!/usr/bin/env python3
"""
Coordinate to PSGC Mapper using R-tree Spatial Indexing

This module provides optimized reverse geocoding for Philippine coordinates
using GeoPandas R-tree spatial indexing for high-performance bulk processing.

Performance optimizations:
- R-tree spatial indexing reduces Point-in-Polygon tests from O(n) to O(log n)
- pyogrio engine for 5x faster shapefile reading
- Bulk processing with gpd.sjoin for batch coordinate mapping
- PSGC hierarchy extraction via string slicing

Based on implementation guide: docs/geopandas_r_tree.md

Usage:
    # Single coordinate
    mapper = CoordToPSGCMapper(shapefile_dir="path/to/shapefiles")
    result = mapper.map_coordinate(lat=14.5995, lon=120.9842)
    print(result)  # {'barangay': 'Ermita', 'region_psgc': 130000000, ...}
    
    # Bulk processing
    df = pd.DataFrame({'lat': [14.5995, 14.6000], 'lon': [120.9842, 120.9850]})
    results_df = mapper.map_dataframe(df, lat_col='lat', lon_col='lon')
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Union

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point


logger = logging.getLogger(__name__)


class CoordToPSGCMapper:
    """
    High-performance coordinate to PSGC mapper using R-tree spatial indexing.
    
    This class loads PSGC barangay shapefiles and provides fast bulk point-in-polygon
    queries using R-tree spatial indexing for O(log n) lookup performance.
    """
    
    def __init__(
        self,
        shapefile_dir: str,
        simplify_tolerance: float = 0.0001,
        drop_extra_cols: bool = True
    ):
        """
        Initialize the coordinate to PSGC mapper.
        
        Args:
            shapefile_dir: Path to directory containing PSGC shapefiles
            simplify_tolerance: Tolerance for geometry simplification to improve performance
                              (default: 0.0001 degrees ≈ 11 meters at the equator)
            drop_extra_cols: Drop unnecessary columns to reduce memory footprint
        """
        self.shapefile_dir = Path(shapefile_dir)
        self.simplify_tolerance = simplify_tolerance
        self.drop_extra_cols = drop_extra_cols
        
        # Load and optimize shapefiles
        logger.info(f"Loading PSGC shapefiles from {self.shapefile_dir}")
        self._load_and_optimize_shapefiles()
        logger.info("✓ Coordinate to PSGC Mapper initialized successfully")
    
    def _load_and_optimize_shapefiles(self) -> None:
        """
        Load barangay shapefile with performance optimizations:
        - Use pyogrio engine for fast IO (5x faster)
        - Convert to WGS84 (EPSG:4326)
        - Simplify geometry to reduce vertex count
        - Build R-tree spatial index
        - Drop unnecessary columns
        """
        # Path to barangay shapefile
        barangay_shp = (
            self.shapefile_dir / "data" / "2023" / "BgySubMuns" / 
            "PH_Adm4_BgySubMuns.shp.shp"
        )
        
        if not barangay_shp.exists():
            raise FileNotFoundError(f"Barangay shapefile not found: {barangay_shp}")
        
        # OPTIMIZATION: Use pyogrio engine for 5x faster file reading
        logger.info("Loading barangay shapefile with pyogrio engine...")
        self.gdf_barangay = gpd.read_file(barangay_shp, engine="pyogrio")
        logger.info(f"Loaded {len(self.gdf_barangay)} barangays")
        
        # OPTIMIZATION: Convert to WGS84 (EPSG:4326) for lat/lon compatibility
        if self.gdf_barangay.crs != "EPSG:4326":
            logger.info(f"Converting from {self.gdf_barangay.crs} to EPSG:4326...")
            self.gdf_barangay = self.gdf_barangay.to_crs("EPSG:4326")
        
        # OPTIMIZATION: Simplify geometry to reduce vertex count for faster PiP math
        if self.simplify_tolerance > 0:
            logger.info(f"Simplifying geometry with tolerance {self.simplify_tolerance}...")
            self.gdf_barangay['geometry'] = self.gdf_barangay['geometry'].simplify(
                self.simplify_tolerance, preserve_topology=True
            )
        
        # OPTIMIZATION: Keep only essential columns to reduce memory footprint
        if self.drop_extra_cols:
            essential_cols = ['adm1_psgc', 'adm2_psgc', 'adm3_psgc', 'adm4_psgc', 
                            'adm4_en', 'geometry']
            existing_cols = [col for col in essential_cols if col in self.gdf_barangay.columns]
            self.gdf_barangay = self.gdf_barangay[existing_cols].copy()
            logger.info(f"Kept {len(existing_cols)} essential columns")
        
        # Build R-tree spatial index (automatic on sindex access)
        logger.info("Building R-tree spatial index...")
        _ = self.gdf_barangay.sindex  # Trigger index construction
        logger.info("✓ R-tree spatial index ready")
    
    def map_coordinate(
        self, 
        lat: float, 
        lon: float,
        return_psgc_metadata: bool = True
    ) -> Dict[str, Union[str, int, None]]:
        """
        Map a single coordinate to PSGC administrative divisions.
        
        Args:
            lat: Latitude coordinate
            lon: Longitude coordinate
            return_psgc_metadata: Whether to extract PSGC hierarchy from barangay code
        
        Returns:
            Dict with PSGC information:
                - barangay: Barangay name (from adm4_en)
                - barangay_psgc: Barangay PSGC code (from adm4_psgc)
                - municipality_psgc: Municipality PSGC code (from adm3_psgc)
                - province_psgc: Province PSGC code (from adm2_psgc)
                - region_psgc: Region PSGC code (from adm1_psgc)
                - matched: bool - Whether coordinate matched a barangay polygon
        """
        # Create point geometry (lon, lat order for shapely)
        point = Point(lon, lat)
        
        # OPTIMIZATION: Use R-tree spatial index to find candidate polygons
        # Only perform expensive PiP test on candidates
        possible_matches_idx = list(self.gdf_barangay.sindex.intersection(point.bounds))
        if not possible_matches_idx:
            return {
                'barangay': None,
                'barangay_psgc': None,
                'municipality_psgc': None,
                'province_psgc': None,
                'region_psgc': None,
                'matched': False
            }
        
        # Perform precise Point-in-Polygon test on candidates
        candidates = self.gdf_barangay.iloc[possible_matches_idx]
        matches = candidates[candidates.contains(point)]
        
        if matches.empty:
            return {
                'barangay': None,
                'barangay_psgc': None,
                'municipality_psgc': None,
                'province_psgc': None,
                'region_psgc': None,
                'matched': False
            }
        
        # Return first match (should be unique for valid coordinates)
        row = matches.iloc[0]
        return {
            'barangay': row.get('adm4_en'),
            'barangay_psgc': int(row.get('adm4_psgc')) if row.get('adm4_psgc') else None,
            'municipality_psgc': int(row.get('adm3_psgc')) if row.get('adm3_psgc') else None,
            'province_psgc': int(row.get('adm2_psgc')) if row.get('adm2_psgc') else None,
            'region_psgc': int(row.get('adm1_psgc')) if row.get('adm1_psgc') else None,
            'matched': True
        }
    
    def map_dataframe(
        self,
        df: pd.DataFrame,
        lat_col: str,
        lon_col: str,
        how: str = "left",
        return_psgc_metadata: bool = True
    ) -> pd.DataFrame:
        """
        Bulk map coordinates in a DataFrame to PSGC codes using spatial join.
        
        This is the most efficient method for processing thousands+ coordinates.
        Uses gpd.sjoin with R-tree index for O(log n) per coordinate lookup.
        
        Args:
            df: Input DataFrame with coordinate columns
            lat_col: Name of latitude column
            lon_col: Name of longitude column
            how: Type of join - 'left' keeps all input rows, 'inner' only matched
            return_psgc_metadata: Whether to extract PSGC hierarchy from barangay code
        
        Returns:
            DataFrame with PSGC columns added:
                - barangay: Barangay name
                - barangay_psgc: Barangay PSGC code
                - municipality_psgc: Municipality PSGC code
                - province_psgc: Province PSGC code
                - region_psgc: Region PSGC code
                - matched: bool - Whether coordinate matched a barangay polygon
        
        Example:
            df = pd.DataFrame({
                'lat': [14.5995, 14.6000],
                'lon': [120.9842, 120.9850]
            })
            results = mapper.map_dataframe(df, lat_col='lat', lon_col='lon')
        """
        logger.info(f"Mapping {len(df)} coordinates to PSGC codes...")
        
        # Create GeoDataFrame from input coordinates
        geometry = [Point(xy) for xy in zip(df[lon_col], df[lat_col])]
        points_gdf = gpd.GeoDataFrame(
            df.copy(),
            geometry=geometry,
            crs="EPSG:4326"
        )
        
        # OPTIMIZATION: Use spatial join with R-tree index
        # Predicate 'within' is slightly faster than 'intersects' for point data
        logger.info("Performing spatial join with R-tree index...")
        joined_gdf = gpd.sjoin(
            points_gdf,
            self.gdf_barangay,
            how=how,
            predicate="within"
        )
        
        # Extract PSGC information
        result_df = joined_gdf.copy()
        
        # Rename columns for clarity
        if 'index_right' in result_df.columns:
            result_df = result_df.drop(columns=['index_right'])
        
        # Rename PSGC columns
        column_mapping = {
            'adm4_en': 'barangay',
            'adm4_psgc': 'barangay_psgc',
            'adm3_psgc': 'municipality_psgc',
            'adm2_psgc': 'province_psgc',
            'adm1_psgc': 'region_psgc'
        }
        result_df = result_df.rename(columns=column_mapping)
        
        # Add matched flag
        result_df['matched'] = result_df['barangay'].notna()
        
        logger.info(f"✓ Mapped {result_df['matched'].sum()}/{len(df)} coordinates successfully")
        
        return result_df
    
    def extract_psgc_metadata(
        self,
        df: pd.DataFrame,
        psgc_col: str = 'barangay_psgc'
    ) -> pd.DataFrame:
        """
        Extract PSGC hierarchy information from barangay PSGC codes.
        
        PSGC code structure (10-digit format):
        - Positions 0-1: Region code
        - Positions 2-4: Province code
        - Positions 5-6: Municipality code
        - Positions 7-9: Barangay code
        
        Args:
            df: DataFrame containing PSGC codes
            psgc_col: Name of column containing PSGC codes
        
        Returns:
            DataFrame with PSGC hierarchy columns added:
                - region_code: First 2 digits
                - province_code: Digits 3-5
                - municipality_code: Digits 6-7
                - barangay_code: Digits 8-10
        """
        df = df.copy()
        
        # Convert to string for slicing
        psgc_str = df[psgc_col].astype(str)
        
        # Extract hierarchy via string slicing
        df['region_code'] = psgc_str.str[:2]
        df['province_code'] = psgc_str.str[2:5]
        df['municipality_code'] = psgc_str.str[5:7]
        df['barangay_code'] = psgc_str.str[7:]
        
        return df
    
    def get_statistics(self) -> Dict[str, any]:
        """
        Get statistics about the loaded shapefile and index.
        
        Returns:
            Dict with statistics:
                - total_barangays: Total number of barangays loaded
                - crs: Coordinate reference system
                - simplify_tolerance: Geometry simplification tolerance used
                - columns: List of columns kept
        """
        return {
            'total_barangays': len(self.gdf_barangay),
            'crs': str(self.gdf_barangay.crs),
            'simplify_tolerance': self.simplify_tolerance,
            'columns': self.gdf_barangay.columns.tolist()
        }


def main():
    """Example usage and testing."""
    import sys
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Initialize mapper
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    
    if not shapefile_dir.exists():
        logger.error(f"Shapefile directory not found: {shapefile_dir}")
        sys.exit(1)
    
    mapper = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    # Print statistics
    stats = mapper.get_statistics()
    print("\n=== Mapper Statistics ===")
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # Test single coordinate (Manila area)
    print("\n=== Single Coordinate Test ===")
    test_coords = [
        (14.5995, 120.9842),  # Ermita, Manila
        (14.6091, 121.0216),  # San Juan
        (10.3157, 123.8854),  # Cebu City
    ]
    
    for lat, lon in test_coords:
        result = mapper.map_coordinate(lat, lon)
        print(f"\nCoordinate: ({lat}, {lon})")
        print(f"  Barangay: {result['barangay']}")
        print(f"  PSGC Code: {result['barangay_psgc']}")
        print(f"  Region PSGC: {result['region_psgc']}")
        print(f"  Matched: {result['matched']}")
    
    # Test bulk processing
    print("\n\n=== Bulk Processing Test ===")
    test_df = pd.DataFrame({
        'lat': [14.5995, 14.6091, 10.3157],
        'lon': [120.9842, 121.0216, 123.8854],
        'name': ['Ermita', 'San Juan', 'Cebu City']
    })
    
    results_df = mapper.map_dataframe(test_df, lat_col='lat', lon_col='lon')
    
    print("\nResults:")
    print(results_df[['name', 'barangay', 'barangay_psgc', 'matched']])
    
    # Extract PSGC metadata
    print("\n\n=== PSGC Hierarchy Extraction ===")
    psgc_df = mapper.extract_psgc_metadata(results_df[results_df['matched']].copy())
    print(psgc_df[['name', 'region_code', 'province_code', 'municipality_code', 'barangay_code']])


if __name__ == "__main__":
    main()
