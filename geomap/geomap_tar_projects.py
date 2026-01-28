#!/usr/bin/env python3
"""
Geomapping script for DPWH project data using PSGC shapefiles.

OPTIMIZED (December 2025): Uses barangay-first spatial lookup for ~200x speedup.
- Single spatial query against barangay polygons
- Parent PSGC codes derived from barangay columns (no hierarchical queries)
- Coordinate caching for duplicate lookups (~99% cache hit rate)

This script processes JSON files from a tar archive and enriches them with
PSGC geographic information.

Repository: https://github.com/altcoder/philippines-psgc-shapefiles
Shapefiles: 4Q 2023 PSGC data
"""

import json
import logging
import tarfile
import argparse
from pathlib import Path
from typing import Dict, Any, Optional

from geomap_core import PSGCGeomapper
from geomap_utils import extract_coordinates, extract_component_coordinates

# Allow importing consolidated path helpers.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _paths import builder_root, default_tar_path, repo_root

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Paths
BUILDER_DIR = builder_root()
REPO_DIR = repo_root()
PSGC_REPO_DIR = REPO_DIR / "philippines-psgc-shapefiles"
SHAPEFILE_DIR = PSGC_REPO_DIR / "data" / "2023"

# Input/output directories (default, can be overridden by args)
DEFAULT_TAR_FILE = default_tar_path()
OUTPUT_DIR = BUILDER_DIR / "outputs" / "enrichment" / "geomapped_shapes"


def _parse_contract_ids(contract_ids: Optional[list], contracts_file: Optional[str]) -> Optional[set]:
    """Parse contract IDs from command line args or file.
    
    Args:
        contract_ids: List of contract IDs from CLI args
        contracts_file: Path to file containing contract IDs (newline-delimited)
        
    Returns:
        Set of contract IDs, or None if none provided
    """
    ids = set()
    for raw in contract_ids or []:
        s = str(raw).strip()
        if s:
            ids.add(s)
    if contracts_file:
        p = Path(contracts_file)
        if not p.exists():
            raise FileNotFoundError(f"contracts file not found: {p}")
        for line in p.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith('#'):
                ids.add(s)
    return ids or None


def process_json_file(mapper: PSGCGeomapper, data: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single JSON file and add PSGC information.
    
    Args:
        mapper: PSGCGeomapper instance for geomapping
        data: JSON data dictionary to enrich
        
    Returns:
        Updated data dictionary with geomapped_shapes fields added
    """
    # Extract coordinates
    lat, lon = extract_coordinates(data)
    component_coords = extract_component_coordinates(data)
    
    # Perform geomapping
    if lat is not None and lon is not None:
        result = mapper.geomap_point(lat, lon)
    else:
        result = {
            "success": False,
            "error": "No coordinates found in project data",
            "flags": ["no_coordinates"]
        }
    
    # Attach result to data
    if "data" in data:
        data["data"]["geomapped_shapes"] = result
    else:
        data["geomapped_shapes"] = result
    
    # Component-level geomapping
    component_results = []
    if isinstance(component_coords, list) and component_coords:
        for cc in component_coords:
            comp_id = cc.get("component_id")
            clat = cc.get("lat")
            clon = cc.get("lon")
            if clat is None or clon is None:
                component_results.append(
                    {
                        "component_id": comp_id,
                        "latitude": clat,
                        "longitude": clon,
                        "coordinate_source": cc.get("source"),
                        "geomapped_shapes": {
                            "success": False,
                            "error": "No coordinates for component",
                            "flags": ["no_coordinates"]
                        },
                    }
                )
                continue
            
            cres = mapper.geomap_point(clat, clon)
            component_results.append(
                {
                    "component_id": comp_id,
                    "latitude": float(clat),
                    "longitude": float(clon),
                    "coordinate_source": cc.get("source"),
                    "geomapped_shapes": cres,
                }
            )
    
    if component_results:
        if "data" in data:
            data["data"]["geomapped_shapes_components"] = component_results
        else:
            data["geomapped_shapes_components"] = component_results
    
    return data


def process_json_from_tar(mapper: PSGCGeomapper, 
                        tar_file: Path, 
                        output_dir: Path, 
                        contract_ids: Optional[set] = None,
                        skip_existing: bool = True) -> Dict[str, Any]:
    """Process JSON files from tar archive.
    
    Args:
        mapper: PSGCGeomapper instance for geomapping
        tar_file: Path to tar archive containing JSON files
        output_dir: Output directory for enriched files
        contract_ids: Optional set of contract IDs to filter by
        skip_existing: If True, skip files that already exist in output_dir
        
    Returns:
        Dictionary containing processing metrics
    """
    # Metrics collection
    metrics = {
        'total_files': 0,
        'success_count': 0,
        'error_count': 0,
        'has_coordinates': 0,
        'no_coordinates': 0,
        'coords_in_bounds': 0,
        'coords_out_bounds': 0,
        'geomapped_success': 0,
        'geomapped_failed': 0,
        'match_levels': {
            'region_only': 0,
            'province_only': 0,
            'municipality_only': 0,
            'barangay': 0,
            'no_match': 0
        },
        'region_distribution': {},
        'province_distribution': {},
        'sample_coords': [],
        # Component-level metrics
        'component_total': 0,
        'component_with_coordinates': 0,
        'component_no_coordinates': 0,
        'component_geomapped_success': 0,
        'component_geomapped_failed': 0,
        'skipped_existing': 0,
        'filtered_out': 0
    }
    
    logger.info(f"Opening tar file: {tar_file}")
    with tarfile.open(tar_file, 'r') as tar:
        members = [m for m in tar.getmembers() if m.name.endswith('.json')]
        if contract_ids:
            before = len(members)
            members = [m for m in members if Path(m.name).stem in contract_ids]
            metrics['filtered_out'] = before - len(members)
        logger.info(f"Found {len(members)} JSON files in tar archive")
        
        for i, member in enumerate(members, 1):
            try:
                # Write output - preserve directory structure from tar
                output_path = output_dir / member.name
                if skip_existing and output_path.exists():
                    metrics['skipped_existing'] += 1
                    continue

                # Extract and read JSON file
                f = tar.extractfile(member)
                if f is None:
                    continue
                    
                data = json.load(f)
                f.close()
                
                # Extract coordinates for metrics
                lat, lon = extract_coordinates(data)
                component_coords = extract_component_coordinates(data)
                
                # Track metrics
                metrics['total_files'] += 1
                
                if lat is not None and lon is not None:
                    metrics['has_coordinates'] += 1
                    
                    # Sample first 5 coordinates for debugging
                    if len(metrics['sample_coords']) < 5:
                        metrics['sample_coords'].append({
                            'file': member.name,
                            'lat': float(lat),
                            'lon': float(lon)
                        })
                    
                    # Perform geomapping
                    result = mapper.geomap_point(lat, lon)
                    
                    # Track results
                    if 'outside_ph_bounds' in result.get('flags', []):
                        metrics['coords_out_bounds'] += 1
                    else:
                        metrics['coords_in_bounds'] += 1
                    
                    if result['success']:
                        metrics['geomapped_success'] += 1
                        
                        # Track match level
                        if result['barangay']:
                            metrics['match_levels']['barangay'] += 1
                        elif result['municipality']:
                            metrics['match_levels']['municipality_only'] += 1
                        elif result['province']:
                            metrics['match_levels']['province_only'] += 1
                        elif result['region']:
                            metrics['match_levels']['region_only'] += 1
                        
                        # Track distribution
                        if result['region']:
                            region_name = result['region']
                            metrics['region_distribution'][region_name] = metrics['region_distribution'].get(region_name, 0) + 1
                        if result['province']:
                            province_name = result['province']
                            metrics['province_distribution'][province_name] = metrics['province_distribution'].get(province_name, 0) + 1
                    else:
                        metrics['geomapped_failed'] += 1
                        metrics['match_levels']['no_match'] += 1
                else:
                    metrics['no_coordinates'] += 1

                # Component-level geomapping metrics
                if isinstance(component_coords, list) and component_coords:
                    for cc in component_coords:
                        metrics['component_total'] += 1
                        clat = cc.get("lat")
                        clon = cc.get("lon")
                        if clat is None or clon is None:
                            metrics['component_no_coordinates'] += 1
                            continue
                        
                        metrics['component_with_coordinates'] += 1
                        cres = mapper.geomap_point(clat, clon)
                        if cres.get("success"):
                            metrics['component_geomapped_success'] += 1
                        else:
                            metrics['component_geomapped_failed'] += 1
                
                # Process the file
                data = process_json_file(mapper, data)
                
                # Write output - preserve the directory structure from tar
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "w", encoding="utf-8") as out_f:
                    json.dump(data, out_f, indent=2, ensure_ascii=False)
                
                metrics['success_count'] += 1
                if i % 100 == 0:
                    logger.info(f"Processed {i}/{len(members)} files...")
                    
            except Exception as e:
                logger.error(f"Error processing {member.name}: {e}")
                metrics['error_count'] += 1
    
    return metrics


def print_metrics(metrics: Dict[str, Any], output_dir: Path) -> None:
    """Print comprehensive processing metrics.
    
    Args:
        metrics: Dictionary containing processing metrics
        output_dir: Output directory path for display
    """
    print("\n" + "="*80)
    print("PSGC SHAPEFILE GEOMAPPING METRICS")
    print("="*80)
    print(f"\n📊 OVERALL PROCESSING:")
    print(f"  Total Files:           {metrics['total_files']}")
    print(f"  Successfully Processed: {metrics['success_count']}")
    print(f"  Errors:                {metrics['error_count']}")
    if metrics['skipped_existing'] > 0:
        print(f"  Skipped (existing):    {metrics['skipped_existing']}")
    if metrics['filtered_out'] > 0:
        print(f"  Filtered out:          {metrics['filtered_out']}")
    
    print(f"\n🌐 COORDINATE AVAILABILITY:")
    if metrics['total_files'] > 0:
        print(f"  With Coordinates:      {metrics['has_coordinates']} ({metrics['has_coordinates']/metrics['total_files']*100:.1f}%)")
        print(f"  Without Coordinates:   {metrics['no_coordinates']} ({metrics['no_coordinates']/metrics['total_files']*100:.1f}%)")
    else:
        print(f"  With Coordinates:      {metrics['has_coordinates']}")
        print(f"  Without Coordinates:   {metrics['no_coordinates']}")
    
    if metrics['has_coordinates'] > 0:
        print(f"\n✅ COORDINATE VALIDITY:")
        print(f"  Within PH Bounds:      {metrics['coords_in_bounds']} ({metrics['coords_in_bounds']/metrics['has_coordinates']*100:.1f}%)")
        print(f"  Outside PH Bounds:     {metrics['coords_out_bounds']} ({metrics['coords_out_bounds']/metrics['has_coordinates']*100:.1f}%)")
        
        print(f"\n🎯 GEOMAPPING SUCCESS:")
        print(f"  Successfully Geomapped: {metrics['geomapped_success']} ({metrics['geomapped_success']/metrics['has_coordinates']*100:.1f}%)")
        print(f"  Failed to Geomap:      {metrics['geomapped_failed']} ({metrics['geomapped_failed']/metrics['has_coordinates']*100:.1f}%)")
        
        print(f"\n📍 MATCH LEVEL DISTRIBUTION:")
        for level, count in sorted(metrics['match_levels'].items(), key=lambda x: x[1], reverse=True):
            if count > 0:
                print(f"  {level.replace('_', ' ').title()}: {count} ({count/metrics['has_coordinates']*100:.1f}%)")
        
        if metrics['region_distribution']:
            print(f"\n🗺️  TOP REGIONS BY PROJECT COUNT:")
            for region, count in sorted(metrics['region_distribution'].items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {region}: {count}")
        
        if metrics['province_distribution']:
            print(f"\n🏞️  TOP PROVINCES BY PROJECT COUNT:")
            for province, count in sorted(metrics['province_distribution'].items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {province}: {count}")
        
        if metrics['sample_coords']:
            print(f"\n🔍 SAMPLE COORDINATES (for debugging):")
            for sample in metrics['sample_coords']:
                print(f"  {sample['file']}: lat={sample['lat']}, lon={sample['lon']}")
    
    if metrics['component_total'] > 0:
        print(f"\n📦 COMPONENT-LEVEL METRICS:")
        print(f"  Total Components:      {metrics['component_total']}")
        print(f"  With Coordinates:      {metrics['component_with_coordinates']} ({metrics['component_with_coordinates']/metrics['component_total']*100:.1f}%)")
        print(f"  No Coordinates:       {metrics['component_no_coordinates']} ({metrics['component_no_coordinates']/metrics['component_total']*100:.1f}%)")
        print(f"  Successfully Geomapped: {metrics['component_geomapped_success']} ({metrics['component_geomapped_success']/max(metrics['component_with_coordinates'],1)*100:.1f}%)")
        print(f"  Failed to Geomap:      {metrics['component_geomapped_failed']} ({metrics['component_geomapped_failed']/max(metrics['component_with_coordinates'],1)*100:.1f}%)")
    
    print("\n" + "="*80)
    logger.info(f"Output saved to: {output_dir}")


def main():
    """Main processing function."""
    parser = argparse.ArgumentParser(
        description="Geomap DPWH projects from tar archive using PSGC shapefiles."
    )
    parser.add_argument(
        "--tar_file", "--tar", "--tar-file",
        type=str,
        default=str(DEFAULT_TAR_FILE),
        help="Path to tar file containing JSON files",
    )
    parser.add_argument(
        "--shapefile_dir",
        type=str,
        default=str(SHAPEFILE_DIR),
        help="Directory containing PSGC shapefiles",
    )
    parser.add_argument(
        "--output_dir", "--output-dir",
        type=str,
        default=str(OUTPUT_DIR),
        help="Output directory for enriched files",
    )
    parser.add_argument(
        "--contract_id", "--contract-id",
        action="append",
        default=None,
        help="Only process these contractId(s). Repeatable.",
    )
    parser.add_argument(
        "--contracts_file", "--contracts-file",
        default=None,
        help="Optional path to a newline-delimited list of contractIds (supports # comments).",
    )
    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Do not skip output files that already exist",
    )
    parser.add_argument(
        "--cache-size",
        type=int,
        default=10000,
        help="Maximum cache entries for coordinate lookups (default: 10000)",
    )
    args = parser.parse_args()
    
    tar_file = Path(args.tar_file)
    shapefile_dir = Path(args.shapefile_dir)
    output_dir = Path(args.output_dir)
    contract_ids = _parse_contract_ids(args.contract_id, args.contracts_file)
    skip_existing = not args.no_skip_existing
    
    if not tar_file.exists():
        logger.error(f"Tar file not found: {tar_file}")
        return
    
    # Initialize PSGC geomapper
    logger.info(f"Initializing PSGC Geomapper from: {shapefile_dir}")
    mapper = PSGCGeomapper(shapefile_dir, cache_size=args.cache_size)
    
    # Process tar file
    metrics = process_json_from_tar(
        mapper,
        tar_file,
        output_dir,
        contract_ids=contract_ids,
        skip_existing=skip_existing,
    )
    
    # Print cache stats
    cache_stats = mapper.get_cache_stats()
    print(f"\n📈 COORDINATE CACHE STATS:")
    print(f"  Cache Hits:    {cache_stats['hits']}")
    print(f"  Cache Misses:  {cache_stats['misses']}")
    print(f"  Hit Rate:      {cache_stats['hit_rate']}")
    
    # Print metrics
    print_metrics(metrics, output_dir)


if __name__ == "__main__":
    main()
