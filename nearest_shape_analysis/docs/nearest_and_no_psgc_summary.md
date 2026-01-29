# Nearest-Match and No-PSGC Entries Summary

## Overview

This report summarizes two subsets extracted from `001_projects_description_location_flattened_psgc_nearest.parquet` (in `parquet/`):

1. **Nearest entries** — Rows where `match_method == 'nearest'`: the point was **not** inside any barangay polygon but was assigned PSGC from the **nearest** polygon (fallback match). These have coordinates and PSGC data; the match is approximate.
2. **No PSGC entries** — Rows where `matched` is not True: no PSGC data (typically no latitude/longitude, so no geomap was run, or no polygon match). These have no `psgc_code`, `region_psgc`, etc.

## Script

- **Script:** `scripts/extract_nearest_and_no_psgc_to_csv.py`
- **Input:** `../parquet/001_projects_description_location_flattened_psgc_nearest.parquet`
- **Outputs:**
  - `data/nearest_match_entries.csv` — match_method == 'nearest'
  - `data/no_psgc_entries.csv` — matched != True (no PSGC)

Run from repo root:

```bash
python nearest_shape_analysis/scripts/extract_nearest_and_no_psgc_to_csv.py
```

Optional: `--input`, `--out-dir`.

## Results Summary

| Metric | Value |
|--------|--------|
| **Total rows in parquet** | 528,486 |
| **Matched (any)** | 463,941 |
| **Nearest-only** (`match_method == 'nearest'`) | **4,126** |
| **No PSGC** (`matched != True`) | **64,545** |

- **Nearest:** 4,126 rows have coordinates and got a fallback "nearest" barangay match (not strictly inside a polygon). For a **detailed analysis by distance bins** (decade bins 0–1 m … >1M m) and separate counts for contracts vs components, see [nearest_distance_analysis.md](nearest_distance_analysis.md) and `nearest_distance_bins.csv`.
- **No PSGC:** 64,545 rows have no PSGC data; most have no latitude/longitude, so they were never geomapped.

## Sample: Nearest-match entries

These have coordinates and PSGC from the nearest polygon. `nearest_distance_m` is the distance (meters) to that polygon.

| contractId | componentId | description | latitude | longitude | match_method | nearest_distance_m | psgc_code | psgc_barangay |
|-----------|-------------|-------------|----------|-----------|--------------|--------------------|-----------|---------------|
| 21GG0127 | — | CONSTRUCTION OF SEA WALL/STORM SURGE PROTECTION WITH EMBANKMENT/ ROAD CONCRETING, BANATE, ILOILO | 10.9992 | 122.8159 | nearest | 79.76 | 603006028 | Zona Sur |
| 21GG0127 | P00521611VS-CW1 | Construction of Flood Mitigation Structure - ... Banate, Iloilo | 10.9992 | 122.8159 | nearest | 79.76 | 603006028 | Zona Sur |
| 21GG0031 | — | CONSTRUCTION OF MULTI - PURPOSE BUILDING (GYMNASIUM), CABATUAN, ILOILO | 10.2984 | 122.7447 | nearest | 10635.57 | 604511014 | Gargato |
| 21GG0091 | — | CONSTRUCTION OF MULTI - PURPOSE BUILDING OF BRGY. BULARAN, BANATE, ILOILO | 11.0019 | 122.8255 | nearest | 8.83 | 603006008 | Bularan |

Note: Some nearest distances are large (e.g. ~10.6 km); those may be worth manual review or tightening the max-distance threshold in the enrichment pipeline.

## Sample: No-PSGC entries

These have no PSGC data. Typically latitude and longitude are missing, so no geomap was applied.

| contractId | componentId | description | region | province |
|-----------|-------------|-------------|--------|----------|
| 17II0110 | — | CONSTRUCTION OF ONE STOREY - THREE CLASSROOM SCHOOL BUILDING AT CATUBIG CS, CATUBIG, NORTHERN SAMAR | Region VIII | Northern Samar 2nd DEO |
| 17II0110 | P00173646VS-CW1 | Construction of Classrooms - Construction of 1STY3CL, Catubig CS, Catubig, Northern Samar | Region VIII | NORTHERN SAMAR |
| 17II0107 | — | CONSTRUCTION OF ONE STOREY - TWO CLASSROOM SCHOOL BUILDING AT BAYOG ES, LAOANG, NORTHERN SAMAR | Region VIII | Northern Samar 2nd DEO |
| 16FC0073 | — | CONSTRUCTION OF ONE(1)STOREY TWO(2)CLASSROOM SCHOOL BUILDING ,DANCALAN ELEMENTARY SCHOOL, PARACALE,C | Region V | Camarines Norte DEO |

To get PSGC for these, coordinates would need to be added (e.g. from project location text or external geocoding) and the enrichment pipeline re-run.

## Conclusion

- **4,126** rows are "nearest" matches (fallback); consider reviewing rows with high `nearest_distance_m`.
- **64,545** rows have no PSGC, mostly due to missing coordinates; adding lat/lon and re-running enrichment would fill PSGC where possible.

The extraction script writes `nearest_match_entries.csv` and `no_psgc_entries.csv` in this folder. Re-run after upstream parquet updates to refresh the extracts.
