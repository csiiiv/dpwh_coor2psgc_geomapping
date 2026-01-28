# Combined PSGC Geomapper

Unified geomapping package that merges two approaches:

- **Single-query optimization** from [geomap_core](../geomap/geomap_core.py): PSGC indexing, `@lru_cache`, barangay-first lookup, full admin names + codes, municipality fallback.
- **Batch optimization** from [geomap_r_tree](../geomap_r_tree/coord_to_psgc_rtree.py): R-tree spatial indexing, `gpd.sjoin`, pyogrio, `map_dataframe`.

Use **single mode** for APIs and low-volume lookups; use **batch mode** for large DataFrames and ETL (e.g. Parquet/CSV with 10K+ rows).

---

## Package layout (modular)

| Module | Purpose |
|--------|--------|
| **config.py** | Path resolution (single vs batch shapefile dirs) and options (`GeomapConfig`, `resolve_config`). |
| **single.py** | Single-point backend: builds and uses `geomap.geomap_core.PSGCGeomapper` (`get_single_mapper`, cache stats). |
| **batch.py** | Batch backend: builds and uses `geomap_r_tree.CoordToPSGCMapper` (`get_batch_mapper`, `geomap_dataframe`). |
| **combined_geomapper.py** | Unified facade: `CombinedPSGCGeomapper` with `geomap_point()`, `geomap_batch()`, lazy-loaded backends. |
| **examples/run_combined_example.py** | Example script: single-point + batch usage. |

Run from **project root** so `geomap` and `geomap_r_tree` are on the path:

```bash
python -m combined_geomap.examples.run_combined_example
```

Quick usage:

```python
from combined_geomap import CombinedPSGCGeomapper

mapper = CombinedPSGCGeomapper("philippines-psgc-shapefiles")
result = mapper.geomap_point(14.5995, 120.9842)
df = mapper.geomap_batch(df, lat_col="latitude", lon_col="longitude")
```

---

**Full concept doc:** [COMBINED_GEOMAP_CONCEPT.md](./COMBINED_GEOMAP_CONCEPT.md) — overview, dual modes, unified API, when to use which mode, configuration, performance, and usage examples.
