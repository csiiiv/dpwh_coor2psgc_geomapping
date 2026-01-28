#!/usr/bin/env python3
"""
Example: Using CoordToPSGCMapper for Bulk Coordinate Processing

This example demonstrates the use of the R-tree optimized CoordToPSGCMapper
for high-performance bulk coordinate to PSGC mapping.

Key Features:
- R-tree spatial indexing for O(log n) lookups
- Bulk processing with gpd.sjoin for thousands+ coordinates
- PSGC hierarchy extraction via string slicing
- Memory-efficient with optional geometry simplification
"""

import logging
import sys
from pathlib import Path

import pandas as pd

from coord_to_psgc_rtree import CoordToPSGCMapper


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_single_coordinates():
    """Example: Map individual coordinates to PSGC codes."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Single Coordinate Mapping")
    print("="*60)
    
    # Initialize mapper
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    mapper = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    # Test coordinates (Manila, Cebu, Davao areas)
    test_coords = [
        (14.5995, 120.9842, "Manila (Ermita)"),
        (14.6091, 121.0216, "San Juan"),
        (10.3157, 123.8854, "Cebu City"),
        (7.0731, 125.6128, "Davao City"),
        (16.4167, 121.5500, "Banaue (Ifugao)")
    ]
    
    print("\nMapping coordinates to PSGC codes...")
    for lat, lon, location in test_coords:
        result = mapper.map_coordinate(lat, lon)
        print(f"\n{location}: ({lat}, {lon})")
        if result['matched']:
            print(f"  Barangay: {result['barangay']}")
            print(f"  PSGC: {result['barangay_psgc']}")
            print(f"  Municipality PSGC: {result['municipality_psgc']}")
            print(f"  Province PSGC: {result['province_psgc']}")
            print(f"  Region PSGC: {result['region_psgc']}")
        else:
            print(f"  ERROR: {result.get('error', 'Not found')}")


def example_bulk_processing():
    """Example: Bulk process coordinates from a DataFrame."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Bulk DataFrame Processing")
    print("="*60)
    
    # Initialize mapper
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    mapper = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    # Create sample DataFrame (e.g., from DPWH project data)
    df = pd.DataFrame({
        'project_id': ['P001', 'P002', 'P003', 'P004', 'P005'],
        'project_name': [
            'Manila Bridge Project',
            'Cebu Road Project',
            'Davao Port Project',
            'Banaue Rice Terraces',
            'Quezon City Hospital'
        ],
        'lat': [14.5995, 10.3157, 7.0731, 16.4167, 14.6500],
        'lon': [120.9842, 123.8854, 125.6128, 121.5500, 121.0000]
    })
    
    print("\nInput projects:")
    print(df[['project_id', 'project_name', 'lat', 'lon']])
    
    # Map coordinates to PSGC codes
    results_df = mapper.map_dataframe(df, lat_col='lat', lon_col='lon')
    
    print("\nResults:")
    print(results_df[['project_id', 'project_name', 'barangay', 'barangay_psgc', 'matched']])
    
    # Show unmatched records
    unmatched = results_df[~results_df['matched']]
    if not unmatched.empty:
        print("\nUnmatched records:")
        print(unmatched[['project_id', 'project_name', 'lat', 'lon']])
    
    # Extract PSGC hierarchy for matched records
    matched_df = results_df[results_df['matched']].copy()
    psgc_df = mapper.extract_psgc_metadata(matched_df, psgc_col='barangay_psgc')
    
    print("\nPSGC Hierarchy for matched projects:")
    print(psgc_df[[
        'project_id', 'project_name',
        'region_code', 'province_code', 'municipality_code', 'barangay_code'
    ]])


def example_performance_comparison():
    """Example: Compare performance with/without optimizations."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Performance Comparison")
    print("="*60)
    
    import time
    
    # Create test data (1000 coordinates)
    npoints = 1000
    test_df = pd.DataFrame({
        'lat': [14.5 + (i * 0.001) for i in range(npoints)],
        'lon': [120.9 + (i * 0.001) for i in range(npoints)]
    })
    
    # Test with optimizations enabled
    print(f"\nProcessing {npoints} coordinates with optimizations...")
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    
    mapper_optimized = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    start_time = time.time()
    results_optimized = mapper_optimized.map_dataframe(test_df, lat_col='lat', lon_col='lon')
    elapsed_optimized = time.time() - start_time
    
    print(f"  Optimized: {elapsed_optimized:.2f} seconds")
    print(f"  Matched: {results_optimized['matched'].sum()}/{npoints}")
    print(f"  Throughput: {npoints/elapsed_optimized:.0f} coords/sec")


def example_dpwh_projects():
    """Example: Process DPWH project data."""
    print("\n" + "="*60)
    print("EXAMPLE 4: Processing DPWH Project Data")
    print("="*60)
    
    # Initialize mapper
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    mapper = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    # Sample DPWH project data structure
    df = pd.DataFrame({
        'project_title': [
            'Construction of Multi-Purpose Building',
            'Rehabilitation of National Road',
            'Installation of Flood Control System'
        ],
        'latitude': [14.5995, 10.3157, 7.0731],
        'longitude': [120.9842, 123.8854, 125.6128],
        'project_cost': [50000000, 35000000, 75000000]
    })
    
    print("\nDPWH Projects:")
    print(df[['project_title', 'latitude', 'longitude', 'project_cost']])
    
    # Map coordinates
    results_df = mapper.map_dataframe(df, lat_col='latitude', lon_col='longitude')
    
    print("\nProjects with PSGC Information:")
    print(results_df[[
        'project_title', 'barangay', 'barangay_psgc', 
        'project_cost', 'matched'
    ]])
    
    # Extract PSGC hierarchy
    matched_df = results_df[results_df['matched']].copy()
    psgc_df = mapper.extract_psgc_metadata(matched_df, psgc_col='barangay_psgc')
    
    print("\nPSGC Hierarchy:")
    print(psgc_df[[
        'project_title', 'region_code', 'province_code', 
        'municipality_code', 'barangay_code'
    ]])


def example_statistics():
    """Example: Display mapper statistics."""
    print("\n" + "="*60)
    print("EXAMPLE 5: Mapper Statistics")
    print("="*60)
    
    shapefile_dir = Path(__file__).parent.parent / "philippines-psgc-shapefiles"
    mapper = CoordToPSGCMapper(
        shapefile_dir=str(shapefile_dir),
        simplify_tolerance=0.0001,
        drop_extra_cols=True
    )
    
    stats = mapper.get_statistics()
    print("\nMapper Statistics:")
    print(f"  Total Barangays: {stats['total_barangays']:,}")
    print(f"  Coordinate System: {stats['crs']}")
    print(f"  Simplification Tolerance: {stats['simplify_tolerance']}")
    print(f"  Columns Kept: {', '.join(stats['columns'])}")


def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("COORDINATE TO PSGC MAPPER - R-TREE OPTIMIZED")
    print("="*60)
    
    try:
        # Example 1: Single coordinates
        example_single_coordinates()
        
        # Example 2: Bulk processing
        example_bulk_processing()
        
        # Example 3: Performance comparison
        example_performance_comparison()
        
        # Example 4: DPWH projects
        example_dpwh_projects()
        
        # Example 5: Statistics
        example_statistics()
        
        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60 + "\n")
        
    except Exception as e:
        logger.error(f"Error running examples: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
