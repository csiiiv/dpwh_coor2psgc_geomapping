# Out-of-Bounds Entries Summary

## Overview

This report summarizes the extraction of entries from `001_projects_description_location_flattened_psgc_nearest.parquet` (in `parquet/`) whose coordinates fall **outside Philippines bounds**, as defined in the geomap pipeline.

## Bounds Used

| Axis   | Min  | Max  | Unit |
|--------|------|------|------|
| Latitude  | 4°N  | 22°N | degrees |
| Longitude | 116°E | 127°E | degrees |

Same as `geomap_core` / `geomap_utils`: Philippines approximate extent.

## Script

- **Script:** `scripts/extract_out_of_bounds_to_csv.py`
- **Input:** `../parquet/001_projects_description_location_flattened_psgc_nearest.parquet`
- **Output:** `data/out_of_bounds_entries.csv`

Run from repo root:

```bash
python nearest_shape_analysis/scripts/extract_out_of_bounds_to_csv.py
```

Optional: `--input`, `--output`, `--lat-col`, `--lon-col`.

## Results Summary

| Metric | Value |
|--------|--------|
| **Total rows in parquet** | 528,486 |
| **Rows with latitude & longitude** | 463,941 |
| **Rows outside Philippines bounds** | **0** |

All rows that have coordinates fall within the Philippines bounds (4°N–22°N, 116°E–127°E). No entries were written as "out of bounds."

## Output CSV

- **File:** `nearest_shape_analysis/out_of_bounds_entries.csv`
- **Content:** Header row only (no data rows), since there are no out-of-bounds entries.

Columns in the CSV (same as parquet subset):

`isComponent`, `contractId`, `componentId`, `description`, `region`, `province`, `infraType`, `typeOfWork`, `latitude`, `longitude`, `psgc_code`, `psgc_region`, `psgc_province`, `psgc_municipality`, `psgc_barangay`, `region_psgc`, `province_psgc`, `municipality_psgc`, `barangay_psgc`, `matched`, `match_method`, `nearest_distance_m`

## Samples

There are **no out-of-bounds entries**, so there are no sample rows to show.

When the script does find out-of-bounds rows, they will appear in the CSV with the same columns as above; typical columns of interest for auditing are:

- `latitude`, `longitude` – coordinates that failed the bounds check  
- `contractId`, `componentId`, `description` – project identifiers and text  
- `region`, `province` – source region/province if present  
- `matched`, `match_method` – PSGC match status from the enrichment pipeline  

## Conclusion

The source parquet has **0** entries with coordinates outside Philippines bounds. The extraction script ran successfully and produced an empty (header-only) CSV; re-running after future data updates will append any new out-of-bounds rows to the same CSV structure.
