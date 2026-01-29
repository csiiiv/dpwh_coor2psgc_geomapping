# Detailed Analysis: Nearest-Match Entries by Distance

## Overview

This report bins **nearest-match** entries (`match_method == 'nearest'`) by **nearest_distance_m** (distance in meters to the assigned barangay polygon) using **decade-style bins** (0–1 m, 1–10 m, 10–100 m, … up to >1M m). Counts are reported for:

- **Total** — all nearest entries (contract-level + component-level rows)
- **Contracts only** — rows where `isComponent == False` (contract-level)
- **Components only** — rows where `isComponent == True` (component-level)

**Source:** `data/nearest_match_entries.csv` (from `scripts/extract_nearest_and_no_psgc_to_csv.py`).
**Script:** `scripts/analyze_nearest_distance_bins.py`
**Outputs:** `docs/nearest_distance_bins.csv`, `docs/nearest_distance_bin_samples.csv`, `docs/nearest_distance_bin_samples.md`

---

## Bins (meters)

| Bin label   | Range (m)   | Description        |
|------------|-------------|--------------------|
| 0–1 m      | [0, 1)      | Sub-meter          |
| 1–10 m     | [1, 10)     | 1 to under 10      |
| 10–100 m   | [10, 100)   | 10 to under 100    |
| 100–1k m   | [100, 1e3)  | 100 m to under 1 km|
| 1k–10k m   | [1e3, 1e4)  | 1 km to under 10 km|
| 10k–100k m | [1e4, 1e5)  | 10 km to under 100 km|
| 100k–1M m  | [1e5, 1e6)  | 100 km to under 1,000 km|
| >1M m      | [1e6, ∞)    | 1,000 km and above |

---

## Entity counts

| Entity   | Count  | Description |
|----------|--------|-------------|
| **Total**   | 4,126 | All nearest-match rows |
| **Contracts** | 1,862 | Contract-level rows (`isComponent == False`) |
| **Components** | 2,264 | Component-level rows (`isComponent == True`) |

---

## Binned counts: Total, Contracts, Components

| Bin label   | Count (total) | Count (contracts) | Count (components) | % total | % contracts | % components |
|-------------|---------------|-------------------|--------------------|---------|-------------|----------------|
| 0–1 m       | 205           | 97                | 108                | 4.97    | 5.21        | 4.77           |
| 1–10 m      | 1,066         | 502               | 564                | 25.84   | 26.96       | 24.91          |
| 10–100 m    | 1,895         | 864               | 1,031              | 45.93   | 46.40       | 45.54          |
| 100–1k m    | 541           | 232               | 309                | 13.11   | 12.46       | 13.65          |
| 1k–10k m    | 251           | 100               | 151                | 6.08    | 5.37        | 6.67           |
| 10k–100k m  | 152           | 60                | 92                 | 3.68    | 3.22        | 4.06           |
| 100k–1M m   | 16            | 7                 | 9                  | 0.39    | 0.38        | 0.40           |
| >1M m       | 0             | 0                 | 0                  | 0.00    | 0.00        | 0.00           |

---

## Analysis: Total nearest entries

- **Total nearest rows:** 4,126.
- **Peak bin:** 10–100 m (1,895 rows, 45.9%) — most nearest matches are within 10–100 m of the polygon.
- **Short distance (0–100 m):** 205 + 1,066 + 1,895 = **3,166** (76.7%) — majority of nearest matches are within 100 m.
- **Medium (100 m–10 km):** 541 + 251 = **792** (19.2%).
- **Long (≥10 km):** 152 + 16 = **168** (4.1%); max in data ~281 km (100k–1M m bin).

---

## Analysis: Contracts only

- **Contract-level nearest rows:** 1,862.
- **Peak bin:** 10–100 m (864, 46.4%).
- **0–100 m:** 97 + 502 + 864 = **1,463** (78.6%).
- **100 m–10 km:** 232 + 100 = **332** (17.8%).
- **≥10 km:** 60 + 7 = **67** (3.6%).

Contract-level distribution is very similar to the total; slightly higher share in 0–100 m and slightly lower in 1k–10k m and 10k–100k m.

---

## Analysis: Components only

- **Component-level nearest rows:** 2,264.
- **Peak bin:** 10–100 m (1,031, 45.5%).
- **0–100 m:** 108 + 564 + 1,031 = **1,703** (75.2%).
- **100 m–10 km:** 309 + 151 = **460** (20.3%).
- **≥10 km:** 92 + 9 = **101** (4.5%).

Components have a slightly higher share in 100 m–10 km and 10k–100k m than contracts; otherwise the shape is similar.

---

## Samples per bin

Below are up to 3 sample rows per bin: **contractId**, **componentId**, **description**, **nearest PSGC location** (region, province, municipality, barangay), and **distance (m)** from the nearest shape. Full sample set: `nearest_distance_bin_samples.csv`.

### 0-1 m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 18OE0088 |  | ORGANIZATIONAL OUTCOME 1: ENSURE SAFE AND RELIABLE NATION... | National Capital Region (NCR), NCR, City of Manila, First District (Not a Province) | 0.0 |
| 18OE0088 | P00202392LZ-CW1 | Preventive Maintenance of Road: Asphalt Overlay - J Rizal... | National Capital Region (NCR), NCR, City of Manila, First District (Not a Province) | 0.0 |
| 18IB0071 |  | CONSTRUCTION OF FLOOD CONTROL, BRGY. SAN ISIDRO, SULAT, E... | Region VIII (Eastern Visayas), Eastern Samar, Sulat, San Isidro | 0.99 |

### 1-10 m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 21GG0091 |  | CONSTRUCTION OF MULTI - PURPOSE BUILDING OF BRGY. BULARAN... | Region VI (Western Visayas), Iloilo, Banate, Bularan | 8.83 |
| 21GG0091 | P00548299VS-CW1 | Construction of Multi Purpose Building - Construction of ... | Region VI (Western Visayas), Iloilo, Banate, Bularan | 8.83 |
| 21HA0113 |  | CONSTRUCTION OF A 20 BY 30 METERS-SEAWALL EMBANKMENT, BAR... | Region VII (Central Visayas), Bohol, Tubigon, Pangapasan | 3.21 |

### 10-100 m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 21GG0127 |  | CONSTRUCTION OF SEA WALL/STORM SURGE PROTECTION WITH EMBA... | Region VI (Western Visayas), Iloilo, Banate, Zona Sur | 79.76 |
| 21GG0127 | P00521611VS-CW1 | Construction of Flood Mitigation Structure - Construction... | Region VI (Western Visayas), Iloilo, Banate, Zona Sur | 79.76 |
| 21IL0132 |  | NETWORK DEVELOPMENT - CONSTRUCTION OF BY-PASS AND DIVERSI... | Region VIII (Eastern Visayas), Southern Leyte, City of Maasin, Mantahan | 63.59 |

### 100-1k m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 21IE0099 |  | CONSTRUCTION OF LEVEL 2 WATER SYSTEM, BRGY. CABUNGAHAN, V... | Region VIII (Eastern Visayas), Leyte, Villaba, Tagbubunga | 106.42 |
| 21IE0099 | P00551111VS-CW1 | Construction of Water Supply Systems - Construction of Le... | Region VIII (Eastern Visayas), Leyte, Villaba, Tagbubunga | 106.42 |
| 21IE0051 |  | CONSTRUCTION OF MULTI-PURPOSE BUILDING (PHASE 2), BARANGA... | Region VIII (Eastern Visayas), Leyte, Villaba, Tagbubunga | 105.28 |

### 1k-10k m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 21NH0077 |  | CONSTRUCTION OF ECO MARINE FACILITY, ARANGASA IS., CAGWAI... | Region XIII (Caraga), Surigao del Sur, Cagwait, Aras-Asan | 1240.35 |
| 21NH0077 | P00550341MN-CW1 | Construction of Multi Purpose Building - Construction of ... | Region XIII (Caraga), Surigao del Sur, Cagwait, Aras-Asan | 1240.35 |
| 21AA0063 |  | REHABILITATION/IMPROVEMENT OF UTOL-LIPSOC-DADAOR ROAD KM5... | Region I (Ilocos Region), Ilocos Norte, Bangui, Taguiporo | 3099.6 |

### 10k-100k m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 21GG0031 |  | CONSTRUCTION OF MULTI - PURPOSE BUILDING (GYMNASIUM), CAB... | Region VI (Western Visayas), Negros Occidental, Hinigaran, Gargato | 10635.57 |
| 21GG0031 | P00548272VS-CW1 | Construction of Multi Purpose Building - Construction of ... | Region VI (Western Visayas), Negros Occidental, Hinigaran, Gargato | 10635.57 |
| 25ME0123 |  | CONSTRUCTION OF MAASIM FLOOD MITIGATION STRUCTURE AT BRGY... | Region XII (SOCCSKSARGEN), Sultan Kudarat, Palimbang, Kanipaan | 42996.06 |

### 100k-1M m

| contractId | componentId | description | nearest PSGC location | distance (m) |
|------------|-------------|-------------|------------------------|---------------|
| 25EE0069 |  | CONSTRUCTION OF MULTI-PURPOSE BUILDING (MEDICAL PERSONNEL... | MIMAROPA Region, City of Puerto Princesa, Bahile | 128940.83 |
| 25EE0069 | P00953548LZ-CW1 | Construction of Multi Purpose Building - Construction of ... | MIMAROPA Region, City of Puerto Princesa, Bahile | 128940.83 |
| 22FC0015 |  | CONSTRUCTION OF MALE BARRACKS, CAMP BUSIG-ON, BRGY. TULAY... | MIMAROPA Region, Occidental Mindoro, Lubang, Cabra | 281021.72 |

### >1M m

*No entries in this bin.*

---

## Takeaways

1. **Most nearest matches are close:** ~77% of all nearest entries (and ~79% of contracts, ~75% of components) are within 100 m of the assigned polygon.
2. **Decade bins:** Counts decrease as distance increases; 10–100 m is the single largest bin in all three series.
3. **Long-distance tail:** 168 rows (4.1%) are ≥10 km from the nearest polygon; 16 are in 100k–1M m (max ~281 km). These are strong candidates for manual review or stricter max-distance rules.
4. **Contracts vs components:** Proportions by bin are similar; components have a bit more weight in 100 m–10 km and 10k–100k m.

---

## How to regenerate

From repo root:

```bash
# 1. Extract nearest (and no-PSGC) entries from parquet
python nearest_shape_analysis/extract_nearest_and_no_psgc_to_csv.py

# 2. Bin nearest_distance_m, compute counts, and write per-bin samples
python nearest_shape_analysis/analyze_nearest_distance_bins.py
```

Optional: `--input`, `--out-dir`, `--samples-per-bin` (default 3) for the bin script.

**Outputs (in this folder):**

- `nearest_distance_bins.csv` — columns: `bin_label`, `bin_min_m`, `bin_max_m`, `count_total`, `count_contracts`, `count_components`, `pct_total`, `pct_contracts`, `pct_components`.
- `nearest_distance_bin_samples.csv` — one row per sample: `bin_label`, `contractId`, `componentId`, `description`, `nearest_psgc_location`, `nearest_distance_m`.
- `nearest_distance_bin_samples.md` — markdown tables of samples per bin (also embedded in this document above).
