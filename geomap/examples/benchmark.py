#!/usr/bin/env python3
"""
Comprehensive benchmark script for PSGC Geomapper.

This script performs detailed performance analysis including:
- Initial load time
- Spatial query performance
- Cache effectiveness
- Memory usage estimates
- Scalability analysis
"""

import sys
import time
import random
from pathlib import Path
from typing import List, Tuple

# Add parent directory to path to import geomap module
sys.path.insert(0, str(Path(__file__).parent.parent))

from geomap_core import PSGCGeomapper


def generate_random_coordinates(count: int = 100) -> List[Tuple[float, float]]:
    """
    Generate random coordinates within Philippines bounds.
    
    Args:
        count: Number of random coordinates to generate
        
    Returns:
        List of (lat, lon) tuples
    """
    # Philippines bounds
    lat_min, lat_max = 4.0, 22.0
    lon_min, lon_max = 116.0, 127.0
    
    coords = []
    for _ in range(count):
        lat = random.uniform(lat_min, lat_max)
        lon = random.uniform(lon_min, lon_max)
        coords.append((lat, lon))
    
    return coords


def run_benchmark(mapper: PSGCGeomapper, 
                test_count: int = 100,
                repeat_count: int = 3) -> dict:
    """
    Run comprehensive benchmark tests.
    
    Args:
        mapper: PSGCGeomapper instance
        test_count: Number of unique coordinates to test
        repeat_count: Number of times to repeat each coordinate (for cache testing)
        
    Returns:
        Dictionary with benchmark results
    """
    results = {
        'initialization_time': 0,
        'cold_lookups': [],
        'warm_lookups': [],
        'cache_stats': {},
        'throughput': 0
    }
    
    print("\n🧪 BENCHMARK CONFIGURATION")
    print("=" * 80)
    print(f"   Unique coordinates:  {test_count}")
    print(f"   Repeats per coord:  {repeat_count}")
    print(f"   Total lookups:       {test_count * repeat_count}")
    
    # Step 1: Generate test coordinates
    print("\n🎲 Generating test coordinates...")
    test_coords = generate_random_coordinates(test_count)
    print(f"   Generated {len(test_coords)} random coordinates")
    
    # Step 2: Cold lookups (cache misses)
    print("\n❄️  Testing cold lookups (cache misses)...")
    cold_start = time.perf_counter()
    for i, (lat, lon) in enumerate(test_coords, 1):
        start = time.perf_counter()
        result = mapper.geomap_point(lat, lon)
        end = time.perf_counter()
        
        elapsed_ms = (end - start) * 1000
        results['cold_lookups'].append(elapsed_ms)
        
        if i % 20 == 0:
            print(f"   Processed {i}/{len(test_coords)}...")
    
    cold_end = time.perf_counter()
    cold_time = cold_end - cold_start
    print(f"   Completed in {cold_time:.3f}s")
    print(f"   Average: {sum(results['cold_lookups']) / len(results['cold_lookups']):.2f}ms/lookup")
    
    # Step 3: Warm lookups (cache hits - repeat same coordinates)
    print("\n☀️  Testing warm lookups (cache hits)...")
    warm_start = time.perf_counter()
    
    # Repeat coordinates multiple times to test cache
    for repeat in range(repeat_count - 1):
        for i, (lat, lon) in enumerate(test_coords, 1):
            start = time.perf_counter()
            result = mapper.geomap_point(lat, lon)
            end = time.perf_counter()
            
            elapsed_ms = (end - start) * 1000
            results['warm_lookups'].append(elapsed_ms)
            
            if repeat == 0 and i % 20 == 0:
                print(f"   Processed {i}/{len(test_coords)}...")
    
    warm_end = time.perf_counter()
    warm_time = warm_end - warm_start
    print(f"   Completed in {warm_time:.3f}s")
    print(f"   Average: {sum(results['warm_lookups']) / len(results['warm_lookups']):.2f}ms/lookup")
    
    # Step 4: Get cache statistics
    results['cache_stats'] = mapper.get_cache_stats()
    
    # Step 5: Calculate throughput
    total_lookups = len(results['cold_lookups']) + len(results['warm_lookups'])
    total_time = cold_time + warm_time
    results['throughput'] = total_lookups / total_time
    
    return results


def print_benchmark_results(results: dict):
    """
    Print formatted benchmark results.
    
    Args:
        results: Dictionary containing benchmark data
    """
    print("\n" + "=" * 80)
    print("📊 BENCHMARK RESULTS")
    print("=" * 80)
    
    # Cold lookup statistics
    if results['cold_lookups']:
        cold_times = results['cold_lookups']
        print(f"\n❄️  Cold Lookups (Cache Misses):")
        print(f"   Count:       {len(cold_times)}")
        print(f"   Average:     {sum(cold_times) / len(cold_times):.2f}ms")
        print(f"   Min:         {min(cold_times):.2f}ms")
        print(f"   Max:         {max(cold_times):.2f}ms")
        print(f"   Median:      {sorted(cold_times)[len(cold_times) // 2]:.2f}ms")
        print(f"   P95:         {sorted(cold_times)[int(len(cold_times) * 0.95)]:.2f}ms")
    
    # Warm lookup statistics
    if results['warm_lookups']:
        warm_times = results['warm_lookups']
        print(f"\n☀️  Warm Lookups (Cache Hits):")
        print(f"   Count:       {len(warm_times)}")
        print(f"   Average:     {sum(warm_times) / len(warm_times):.2f}ms")
        print(f"   Min:         {min(warm_times):.2f}ms")
        print(f"   Max:         {max(warm_times):.2f}ms")
        print(f"   Median:      {sorted(warm_times)[len(warm_times) // 2]:.2f}ms")
        print(f"   P95:         {sorted(warm_times)[int(len(warm_times) * 0.95)]:.2f}ms")
    
    # Cache statistics
    cache_stats = results['cache_stats']
    print(f"\n💾 Cache Performance:")
    print(f"   Hits:        {cache_stats['hits']}")
    print(f"   Misses:      {cache_stats['misses']}")
    print(f"   Hit Rate:    {cache_stats['hit_rate']}")
    
    # Speedup calculation
    if results['cold_lookups'] and results['warm_lookups']:
        cold_avg = sum(results['cold_lookups']) / len(results['cold_lookups'])
        warm_avg = sum(results['warm_lookups']) / len(results['warm_lookups'])
        speedup = cold_avg / warm_avg if warm_avg > 0 else 0
        print(f"\n🚀 Cache Speedup:")
        print(f"   {speedup:.1f}x faster with cache")
    
    # Throughput
    print(f"\n📈 Throughput:")
    print(f"   {results['throughput']:.1f} lookups/second")


def print_performance_insights(results: dict):
    """
    Print performance optimization insights.
    
    Args:
        results: Dictionary containing benchmark data
    """
    print("\n" + "=" * 80)
    print("💡 PERFORMANCE INSIGHTS")
    print("=" * 80)
    
    cache_stats = results['cache_stats']
    
    print("""
Key Metrics:
- Cold lookup time: First query for a coordinate (requires spatial index lookup)
- Warm lookup time: Cached query (retrieved from memory)
- Cache speedup: How much faster cached queries are
- Hit rate: Percentage of queries served from cache

Optimization Recommendations:
""")
    
    # Analyze hit rate
    hit_rate_float = float(cache_stats['hit_rate'].rstrip('%'))
    if hit_rate_float > 90:
        print("✅ Excellent cache hit rate (>90%)")
        print("   Current cache size is well-suited for your workload")
    elif hit_rate_float > 70:
        print("⚠️  Good cache hit rate (70-90%)")
        print("   Consider increasing cache_size if memory allows")
    else:
        print("❌ Low cache hit rate (<70%)")
        print("   Recommendation: Increase cache_size parameter")
        print("   Current cache may be too small for your dataset")
    
    # Analyze throughput
    throughput = results['throughput']
    print(f"\n📊 Throughput Analysis:")
    if throughput > 400:
        print(f"✅ Excellent: {throughput:.1f} lookups/sec")
        print("   Very high performance, suitable for production workloads")
    elif throughput > 200:
        print(f"✅ Good: {throughput:.1f} lookups/sec")
        print("   High performance, suitable for most applications")
    elif throughput > 100:
        print(f"⚠️  Moderate: {throughput:.1f} lookups/sec")
        print("   Acceptable for batch processing, may need optimization for real-time")
    else:
        print(f"❌ Low: {throughput:.1f} lookups/sec")
        print("   Consider: Faster storage, spatial index tuning, or caching")
    
    print("""
Scalability Considerations:
1. For large datasets (>100K coordinates), increase cache_size to 50K+
2. For real-time applications, target >500 lookups/second
3. For batch processing, throughput of 100-200 lookups/sec is acceptable
4. Monitor cache hit rate - it's the most impactful metric

Memory vs Performance Trade-off:
- Larger cache = higher hit rate but more memory usage
- Estimated: 1 cache entry ≈ 1KB
- Default (10K entries) ≈ 10MB RAM
- Large (50K entries) ≈ 50MB RAM
""")

    print("=" * 80)


def main():
    """Main benchmark execution."""
    print("\n" + "=" * 80)
    print("🧪 PSGC GEOMAPPER BENCHMARK")
    print("=" * 80)
    
    # Initialize geomapper
    shapefile_dir = Path("../philippines-psgc-shapefiles/data/2023")
    print(f"\n📁 Loading shapefiles from: {shapefile_dir}")
    
    init_start = time.perf_counter()
    mapper = PSGCGeomapper(shapefile_dir)
    init_end = time.perf_counter()
    
    init_time = init_end - init_start
    print(f"✅ Initialized in {init_time:.3f}s")
    
    # Run benchmark
    results = run_benchmark(
        mapper,
        test_count=100,
        repeat_count=3
    )
    
    # Print results
    print_benchmark_results(results)
    print_performance_insights(results)
    
    print("\n✨ Benchmark Complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
