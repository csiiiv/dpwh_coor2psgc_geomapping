#!/usr/bin/env python3
"""
Extract two subsets from the PSGC-nearest parquet to CSV:

1. **Nearest entries**: match_method == 'nearest' — matched only by nearest polygon
   (not strictly "within" a barangay). Output: nearest_match_entries.csv

2. **No PSGC entries**: matched is not True — rows with no PSGC data (no coords or
   no polygon match). Output: no_psgc_entries.csv

Usage (from repo root):
    python nearest_shape_analysis/scripts/extract_nearest_and_no_psgc_to_csv.py
    python nearest_shape_analysis/scripts/extract_nearest_and_no_psgc_to_csv.py --input parquet/001_....parquet --out-dir nearest_shape_analysis/data
"""

import argparse
from pathlib import Path

import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_ANALYSIS_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = _REPO_ROOT / "parquet" / "001_projects_description_location_flattened_psgc_nearest.parquet"
DEFAULT_OUT_DIR = _ANALYSIS_DIR / "docs"
NEAREST_CSV = "nearest_match_entries.csv"
NO_PSGC_CSV = "no_psgc_entries.csv"


def _matched_is_true(series: pd.Series) -> pd.Series:
    """Boolean series: True where matched is considered True (including string 'True')."""
    if series is None or series.empty:
        return pd.Series(dtype=bool)
    return series.astype(str).str.lower().eq("true")


def run(
    input_path: Path,
    out_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load parquet, extract nearest and no-PSGC subsets, write CSVs.
    Returns (nearest_df, no_psgc_df).
    """
    df = pd.read_parquet(input_path)

    matched_true = _matched_is_true(df["matched"]) if "matched" in df.columns else pd.Series(False, index=df.index)
    match_method = df["match_method"] if "match_method" in df.columns else None

    # Nearest: match_method == 'nearest'
    if match_method is not None:
        nearest_mask = match_method.astype(str).str.lower().eq("nearest")
        nearest_df = df.loc[nearest_mask].copy()
    else:
        nearest_df = df.loc[[]].copy()

    # No PSGC: matched is not True (no PSGC data)
    no_psgc_mask = ~matched_true
    no_psgc_df = df.loc[no_psgc_mask].copy()

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    nearest_path = out_dir / NEAREST_CSV
    no_psgc_path = out_dir / NO_PSGC_CSV

    nearest_df.to_csv(nearest_path, index=False)
    no_psgc_df.to_csv(no_psgc_path, index=False)

    n_total = len(df)
    n_matched = matched_true.sum()
    print(f"Total rows: {n_total}")
    print(f"Matched (any): {n_matched}")
    print(f"Nearest-only (match_method=='nearest'): {len(nearest_df)} -> {nearest_path}")
    print(f"No PSGC (matched != True): {len(no_psgc_df)} -> {no_psgc_path}")

    return nearest_df, no_psgc_df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract nearest-match and no-PSGC entries to CSV."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input parquet path")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for CSVs")
    args = parser.parse_args()

    if not args.input.is_file():
        raise FileNotFoundError(f"Input not found: {args.input}")

    run(input_path=args.input, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
