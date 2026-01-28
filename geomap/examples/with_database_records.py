#!/usr/bin/env python3
"""
Example of geomapping database records (simulated).

This demonstrates a realistic use case where you query a database
and want to enrich records with PSGC information.
"""

import sys
from pathlib import Path
from typing import List, Dict, Any

# Add parent directory to path to import geomap module
sys.path.insert(0, str(Path(__file__).parent.parent))

from geomap_core import PSGCGeomapper
from geomap_utils import extract_lat_lon_from_record, validate_coordinates

# Initialize the geomapper
shapefile_dir = Path("../philippines-psgc-shapefiles/data/2023")
mapper = PSGCGeomapper(shapefile_dir)


def fetch_projects_from_database() -> List[Dict[str, Any]]:
    """
    Simulate fetching projects from a database.
    
    In production, this would be:
        cursor.execute("SELECT * FROM projects WHERE ...")
        return cursor.fetchall()
    """
    return [
        {
            "id": 1,
            "contract_id": "DPWH-2023-001",
            "title": "National Road Rehabilitation",
            "budget": 15000000.00,
            "lat": 14.5995,
            "lon": 120.9842
        },
        {
            "id": 2,
            "contract_id": "DPWH-2023-002",
            "title": "Bridge Construction Project",
            "budget": 25000000.00,
            "lat": 14.5833,
            "lon": 121.0167
        },
        {
            "id": 3,
            "contract_id": "DPWH-2023-003",
            "title": "Flood Control System",
            "budget": 30000000.00,
            "lat": 14.6091,
            "lon": 121.0223
        }
    ]


def enrich_with_psgc(project: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enrich a project record with PSGC geographic information.
    
    Args:
        project: Project dictionary from database
        
    Returns:
        Enriched project dictionary with PSGC fields added
    """
    # Extract coordinates
    lat, lon = extract_lat_lon_from_record(project, lat_fields=["lat"], lon_fields=["lon"])
    
    # Validate coordinates
    is_valid, error = validate_coordinates(lat, lon)
    if not is_valid:
        project["psgc_error"] = error
        project["psgc_region"] = None
        project["psgc_province"] = None
        project["psgc_municipality"] = None
        project["psgc_barangay"] = None
        return project
    
    # Perform geomapping
    result = mapper.geomap_point(lat, lon)
    
    # Add PSGC fields to project
    project["psgc_region"] = result["region"]
    project["psgc_region_code"] = result["region_psgc"]
    project["psgc_province"] = result["province"]
    project["psgc_province_code"] = result["province_psgc"]
    project["psgc_municipality"] = result["municipality"]
    project["psgc_municipality_code"] = result["municipality_psgc"]
    project["psgc_barangay"] = result["barangay"]
    project["psgc_barangay_code"] = result["barangay_psgc"]
    project["psgc_success"] = result["success"]
    project["psgc_error"] = result.get("error")
    
    return project


def batch_geomap_projects(projects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Enrich multiple project records with PSGC information.
    
    Args:
        projects: List of project dictionaries
        
    Returns:
        List of enriched project dictionaries
    """
    enriched = []
    for i, project in enumerate(projects, 1):
        enriched_project = enrich_with_psgc(project.copy())
        enriched.append(enriched_project)
        print(f"Processed {i}/{len(projects)}: {project['contract_id']}")
    
    return enriched


# Main execution
print("=" * 80)
print("PSGC GEOMAPPER - DATABASE RECORDS EXAMPLE")
print("=" * 80)

# Fetch projects (simulated)
print("\n📥 Fetching projects from database...")
projects = fetch_projects_from_database()
print(f"   Found {len(projects)} projects")

# Enrich with PSGC data
print("\n🗺️  Enriching projects with PSGC information...")
enriched_projects = batch_geomap_projects(projects)

# Display results
print("\n" + "=" * 80)
print("ENRICHED PROJECTS:")
print("=" * 80)

for project in enriched_projects:
    print(f"\n💼 Contract: {project['contract_id']}")
    print(f"   Title: {project['title']}")
    print(f"   Budget: ₱{project['budget']:,.2f}")
    print(f"   Location: ({project['lat']}, {project['lon']})")
    
    if project['psgc_success']:
        print(f"   📍 Location:")
        print(f"      Barangay:    {project['psgc_barangay']} ({project['psgc_barangay_code']})")
        print(f"      Municipality: {project['psgc_municipality']} ({project['psgc_municipality_code']})")
        print(f"      Province:    {project['psgc_province']} ({project['psgc_province_code']})")
        print(f"      Region:      {project['psgc_region']} ({project['psgc_region_code']})")
    else:
        print(f"   ❌ Error: {project['psgc_error']}")

# Show cache statistics
cache_stats = mapper.get_cache_stats()
print("\n" + "=" * 80)
print(f"Cache Performance:")
print(f"  Hits: {cache_stats['hits']}")
print(f"  Misses: {cache_stats['misses']}")
print(f"  Hit Rate: {cache_stats['hit_rate']}")
print("=" * 80)
