#!/usr/bin/env python3
"""
Analyze 'nearest' entries by binning nearest_distance_m into decade-style bins:
  0-1 m, 1-10 m, 10-100 m, 100-1k m, 1k-10k m, 10k-100k m, 100k-1M m, >1M m.

Reports:
- Total counts per bin (all nearest rows)
- Counts per bin for contracts only (isComponent == False)
- Counts per bin for components only (isComponent == True)

Outputs (in docs/):
- nearest_distance_bins.csv (bin, count_total, count_contracts, count_components, plus %)
- nearest_distance_bin_samples.csv (one row per sample: bin_label, contractId, componentId, description, nearest_psgc_location, nearest_distance_m)
- nearest_distance_bin_samples.md (markdown tables of samples per bin)

Usage (from repo root):
    python nearest_shape_analysis/scripts/analyze_nearest_distance_bins.py
    python nearest_shape_analysis/scripts/analyze_nearest_distance_bins.py --input nearest_shape_analysis/data/nearest_match_entries.csv --out-dir nearest_shape_analysis/docs
"""

import argparse
from pathlib import Path

import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_ANALYSIS_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = _ANALYSIS_DIR / "data" / "nearest_match_entries.csv"
DEFAULT_OUT_DIR = _ANALYSIS_DIR / "docs"
BINS_CSV = "nearest_distance_bins.csv"
SAMPLES_CSV = "nearest_distance_bin_samples.csv"
SAMPLES_MD = "nearest_distance_bin_samples.md"
SAMPLES_PER_BIN = 3

# Decade-style bins (meters): left-inclusive [a, b)
# 0-1, 1-10, 10-100, 100-1e3, 1e3-1e4, 1e4-1e5, 1e5-1e6, >1e6
BIN_EDGES = [0, 1, 10, 100, 1_000, 10_000, 100_000, 1_000_000, 1e12]
BIN_LABELS = [
    "0-1 m",
    "1-10 m",
    "10-100 m",
    "100-1k m",
    "1k-10k m",
    "10k-100k m",
    "100k-1M m",
    ">1M m",
]


def _nearest_psgc_location(row: pd.Series) -> str:
    """Build 'Region, Province, Municipality, Barangay' from psgc_* name columns."""
    parts = []
    for col in ("psgc_region", "psgc_province", "psgc_municipality", "psgc_barangay"):
        v = row.get(col)
        if pd.notna(v) and str(v).strip():
            parts.append(str(v).strip())
    return ", ".join(parts) if parts else ""


def _truncate(s: str, max_len: int = 80) -> str:
    """Truncate and escape for markdown table cell."""
    if not isinstance(s, str):
        s = str(s) if pd.notna(s) else ""
    s = s.replace("|", " ").replace("\n", " ").strip()
    return (s[: max_len - 3] + "...") if len(s) > max_len else s


def run(
    input_path: Path,
    out_dir: Path,
    dist_col: str = "nearest_distance_m",
    is_component_col: str = "isComponent",
    samples_per_bin: int = SAMPLES_PER_BIN,
) -> pd.DataFrame:
    """
    Load nearest CSV, bin by distance, compute total/contract/component counts per bin.
    Writes bins CSV, samples CSV, and samples markdown. Returns summary DataFrame.
    """
    df = pd.read_csv(input_path)
    if dist_col not in df.columns:
        raise ValueError(f"Missing column: {dist_col}")

    dist = pd.to_numeric(df[dist_col], errors="coerce")
    df = df.copy()
    df["_bin_idx"] = pd.cut(
        dist,
        bins=BIN_EDGES,
        labels=range(len(BIN_LABELS)),
        include_lowest=True,
        right=False,
    )

    contracts = df[df[is_component_col].astype(str).str.lower().eq("false")] if is_component_col in df.columns else pd.DataFrame()
    components = df[df[is_component_col].astype(str).str.lower().eq("true")] if is_component_col in df.columns else pd.DataFrame()

    def counts_by_bin(dataset: pd.DataFrame) -> pd.Series:
        if dataset.empty or "_bin_idx" not in dataset.columns:
            return pd.Series(index=range(len(BIN_LABELS)), data=0)
        return dataset["_bin_idx"].value_counts().reindex(range(len(BIN_LABELS)), fill_value=0).astype(int)

    total_counts = counts_by_bin(df)
    contract_counts = counts_by_bin(contracts) if not contracts.empty else pd.Series(0, index=range(len(BIN_LABELS)))
    component_counts = counts_by_bin(components) if not components.empty else pd.Series(0, index=range(len(BIN_LABELS)))

    n_total = len(df)
    n_contracts = len(contracts)
    n_components = len(components)

    summary = pd.DataFrame({
        "bin_label": BIN_LABELS,
        "bin_min_m": BIN_EDGES[:-1],
        "bin_max_m": [float("inf") if e == float("inf") else e for e in BIN_EDGES[1:]],
        "count_total": total_counts.values,
        "count_contracts": contract_counts.values if hasattr(contract_counts, "values") else contract_counts,
        "count_components": component_counts.values if hasattr(component_counts, "values") else component_counts,
    })
    summary["pct_total"] = (summary["count_total"] / n_total * 100).round(2) if n_total else 0
    summary["pct_contracts"] = (summary["count_contracts"] / n_contracts * 100).round(2) if n_contracts else 0
    summary["pct_components"] = (summary["count_components"] / n_components * 100).round(2) if n_components else 0

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / BINS_CSV
    summary.to_csv(out_path, index=False)

    # Build nearest PSGC location string and sample rows per bin
    df["_nearest_psgc_location"] = df.apply(_nearest_psgc_location, axis=1)
    def bin_idx_to_label(i):
        if pd.isna(i):
            return ""
        try:
            return BIN_LABELS[int(i)]
        except (ValueError, TypeError):
            return ""

    df["_bin_label"] = df["_bin_idx"].apply(bin_idx_to_label)

    sample_rows = []
    for idx in range(len(BIN_LABELS)):
        bin_label = BIN_LABELS[idx]
        subset = df[df["_bin_idx"] == idx].head(samples_per_bin)
        for _, row in subset.iterrows():
            sample_rows.append({
                "bin_label": bin_label,
                "contractId": row.get("contractId") if pd.notna(row.get("contractId")) else "",
                "componentId": row.get("componentId") if pd.notna(row.get("componentId")) else "",
                "description": _truncate(str(row.get("description", "")), 100),
                "nearest_psgc_location": row["_nearest_psgc_location"],
                "nearest_distance_m": round(float(row[dist_col]), 2),
            })

    samples_df = pd.DataFrame(sample_rows)
    samples_csv_path = out_dir / SAMPLES_CSV
    samples_df.to_csv(samples_csv_path, index=False)
    print(f"Samples written to: {samples_csv_path}")

    # Markdown: one table per bin
    md_lines = ["## Samples per bin\n"]
    for bin_label in BIN_LABELS:
        bin_samples = samples_df[samples_df["bin_label"] == bin_label]
        if bin_samples.empty:
            md_lines.append(f"### {bin_label}\n\n*No entries in this bin.*\n\n")
            continue
        md_lines.append(f"### {bin_label}\n\n")
        md_lines.append("| contractId | componentId | description | nearest PSGC location | distance (m) |\n")
        md_lines.append("|------------|-------------|-------------|------------------------|---------------|\n")
        for _, r in bin_samples.iterrows():
            md_lines.append(
                f"| {r['contractId']} | {r['componentId']} | {_truncate(r['description'], 60)} | {r['nearest_psgc_location']} | {r['nearest_distance_m']} |\n"
            )
        md_lines.append("\n")

    samples_md_path = out_dir / SAMPLES_MD
    with open(samples_md_path, "w") as f:
        f.writelines(md_lines)
    print(f"Samples markdown written to: {samples_md_path}")

    print(f"Nearest entries: {n_total} total ({n_contracts} contracts, {n_components} components)")
    print(f"Binned counts written to: {out_path}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Bin nearest-distance and analyze contracts vs components.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Nearest entries CSV")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory")
    parser.add_argument("--samples-per-bin", type=int, default=SAMPLES_PER_BIN, help="Max sample rows per bin")
    args = parser.parse_args()

    if not args.input.is_file():
        raise FileNotFoundError(f"Input not found: {args.input}")

    summary = run(
        input_path=args.input,
        out_dir=args.out_dir,
        samples_per_bin=args.samples_per_bin,
    )
    print("\nBin summary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
