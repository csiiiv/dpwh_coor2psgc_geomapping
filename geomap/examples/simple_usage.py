#!/usr/bin/env python3
"""
Simple example of using PSGC Geomapper for basic coordinate lookup.

This demonstrates the simplest use case: pass lat/lon and get PSGC info.
Also includes timing metrics to measure and analyze performance.
"""

import sys
import time
from pathlib import Path
from typing import List, Tuple

# Add parent directory to path to import geomap module
sys.path.insert(0, str(Path(__file__).parent.parent))

from geomap_core import PSGCGeomapper

# Initialize geomapper
shapefile_dir = Path("../philippines-psgc-shapefiles/data/2023")
mapper = PSGCGeomapper(shapefile_dir)

# Example coordinates (various locations in Philippines)
test_coords: List[Tuple[float, float]] = [
    (14.5995, 120.9842),  # Manila
    (14.6091, 121.0223),  # Quezon City
    (14.5833, 121.0167),  # Makati
    (14.5547, 121.0244),  # Pasig
    (10.3157, 123.8854),  # Cebu City
    (7.1907, 125.4553),   # Davao City
]

# Add duplicate coordinates to test cache effectiveness
test_coords.extend([
    (14.5995, 120.9842),  # Duplicate: Manila (cache hit)
    (14.5833, 121.0167),  # Duplicate: Makati (cache hit)
])

print("=" * 80)
print("PSGC GEOMAPPER - SIMPLE USAGE WITH TIMING METRICS")
print("=" * 80)
print(f"\nProcessing {len(test_coords)} coordinates (including {len(test_coords) - 6} duplicates for cache testing)...\n")

# Timing metrics
lookup_times: List[float] = []
total_start = time.perf_counter()

for i, (lat, lon) in enumerate(test_coords, 1):
    # Measure individual lookup time
    lookup_start = time.perf_counter()
    result = mapper.geomap_point(lat, lon)
    lookup_end = time.perf_counter()
    
    lookup_time = (lookup_end - lookup_start) * 1000  # Convert to milliseconds
    lookup_times.append(lookup_time)
    
    # Check if this was a cache hit or miss
    cache_type = "HIT  " if i > 6 else "MISS "
    
    print(f"\n[{i:2d}] 📍 Coordinate: ({lat}, {lon}) - {cache_type} - {lookup_time:.2f}ms")
    
    if result['success']:
        region_val = result['region'] if result['region'] else 'N/A'
        province_val = result['province'] if result['province'] else 'N/A'
        municipality_val = result['municipality'] if result['municipality'] else 'N/A'
        barangay_val = result['barangay'] if result['barangay'] else 'N/A'
        region_psgc_val = result['region_psgc'] if result['region_psgc'] else 'N/A'
        province_psgc_val = result['province_psgc'] if result['province_psgc'] else 'N/A'
        municipality_psgc_val = result['municipality_psgc'] if result['municipality_psgc'] else 'N/A'
        barangay_psgc_val = result['barangay_psgc'] if result['barangay_psgc'] else 'N/A'
        
        print(f"       Region:      {region_val:<20} (PSGC: {region_psgc_val})")
        print(f"       Province:    {province_val:<20} (PSGC: {province_psgc_val})")
        print(f"       Municipality: {municipality_val:<20} (PSGC: {municipality_psgc_val})")
        print(f"       Barangay:    {barangay_val:<20} (PSGC: {barangay_psgc_val})")
    else:
        print(f"       ❌ Error: {result['error']}")

total_end = time.perf_counter()
total_time = total_end - total_start

# Calculate statistics
avg_lookup_time = sum(lookup_times) / len(lookup_times)
min_lookup_time = min(lookup_times)
max_lookup_time = max(lookup_times)
median_lookup_time = sorted(lookup_times)[len(lookup_times) // 2]

# Separate cache hit and miss times
cache_miss_times = lookup_times[:6]  # First 6 are cache misses
cache_hit_times = lookup_times[6:]   # Rest are cache hits

# Show cache statistics
cache_stats = mapper.get_cache_stats()

print("\n" + "=" * 80)
print("⏱️  TIMING METRICS")
print("=" * 80)
print(f"\n📊 Overall Performance:")
print(f"   Total coordinates:    {len(test_coords)}")
print(f"   Total time:          {total_time:.3f}s")
print(f"   Average per lookup:   {avg_lookup_time:.2f}ms")
print(f"   Min lookup time:     {min_lookup_time:.2f}ms")
print(f"   Max lookup time:     {max_lookup_time:.2f}ms")
print(f"   Median lookup time:   {median_lookup_time:.2f}ms")

print(f"\n💾 Cache Performance:")
print(f"   Cache hits:         {cache_stats['hits']}")
print(f"   Cache misses:       {cache_stats['misses']}")
print(f"   Hit rate:           {cache_stats['hit_rate']}")

if cache_hit_times:
    print(f"\n   Cache Miss Times (first {len(cache_miss_times)} lookups):")
    print(f"      Average: {sum(cache_miss_times) / len(cache_miss_times):.2f}ms")
    print(f"      Total:   {sum(cache_miss_times):.2f}ms")
    
    print(f"   Cache Hit Times (last {len(cache_hit_times)} lookups):")
    print(f"      Average: {sum(cache_hit_times) / len(cache_hit_times):.2f}ms")
    print(f"      Total:   {sum(cache_hit_times):.2f}ms")
    
    # Calculate speedup
    miss_avg = sum(cache_miss_times) / len(cache_miss_times)
    hit_avg = sum(cache_hit_times) / len(cache_hit_times)
    speedup = miss_avg / hit_avg if hit_avg > 0 else 0
    
    print(f"\n   🚀 Cache Speedup: {speedup:.1f}x faster")

# Calculate throughput
throughput = len(test_coords) / total_time
print(f"\n📈 Throughput: {throughput:.1f} lookups/second")

print("\n" + "=" * 80)
print("💡 PERFORMANCE INSIGHTS")
print("=" * 80)
print("""
Performance Optimization Notes:
1. First lookup requires spatial query (slower)
2. Subsequent lookups use cache (much faster)
3. Cache speedup typically 100-1000x
4. For production, increase cache_size if working with many unique locations

Improvement Opportunities:
- Increase cache_size parameter for larger datasets
- Batch process coordinates when possible
- Pre-warm cache with known locations
- Consider using spatial indexes for range queries
""")

print("=" * 80)
