"""
Configuration and path resolution for the combined PSGC geomapper.

Resolves a single base path into the directories expected by:
- geomap_core: shapefile_dir/Regions/, Provdists/, Municipalities/, BgySubMuns/
- geomap_r_tree: shapefile_dir/data/2023/BgySubMuns/
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class GeomapConfig:
    """
    Configuration for CombinedPSGCGeomapper.

    Path resolution:
    - If base path ends with 'data/2023', single_mode uses it and batch_mode uses base.parent.parent.
    - Otherwise single_mode uses base / "data" / "2023", batch_mode uses base.
    """

    shapefile_base: Path
    """User-provided base path (repo root or data/2023)."""

    single_mode_dir: Path = field(init=False)
    """Resolved path for geomap_core (must contain Regions/, Provdists/, Municipalities/, BgySubMuns/)."""

    batch_mode_dir: Path = field(init=False)
    """Resolved path for geomap_r_tree (must contain data/2023/BgySubMuns/ for default layout)."""

    cache_size: int = 10_000
    batch_threshold: int = 5_000
    # IMPORTANT: default to NO geometry simplification to preserve boundaries exactly.
    simplify_tolerance: float = 0.0
    drop_extra_cols: bool = True
    return_names_in_batch: bool = False

    def __post_init__(self) -> None:
        base = Path(self.shapefile_base).resolve()
        # Check if base is already .../data/2023
        if base.name == "2023" and (base.parent.name == "data"):
            self.single_mode_dir = base
            self.batch_mode_dir = base.parent.parent
        else:
            self.single_mode_dir = base / "data" / "2023"
            self.batch_mode_dir = base

    def validate_single_mode_paths(self) -> None:
        """Raise FileNotFoundError if single-mode shapefile subdirs are missing."""
        for subdir in ("Regions", "Provdists", "Municities", "BgySubMuns"):
            d = self.single_mode_dir / subdir
            if not d.is_dir():
                raise FileNotFoundError(
                    f"Single-mode shapefile dir not found: {d}. "
                    f"Expected structure: <base>/data/2023/{{Regions,Provdists,Municities,BgySubMuns}}"
                )

    def validate_batch_mode_path(self) -> None:
        """Raise FileNotFoundError if batch-mode barangay shapefile is missing."""
        barangay_shp = (
            self.batch_mode_dir
            / "data"
            / "2023"
            / "BgySubMuns"
            / "PH_Adm4_BgySubMuns.shp.shp"
        )
        if not barangay_shp.is_file():
            raise FileNotFoundError(
                f"Batch-mode shapefile not found: {barangay_shp}. "
                "Expected structure: <base>/data/2023/BgySubMuns/PH_Adm4_BgySubMuns.shp.shp"
            )


def resolve_config(
    shapefile_dir: str | Path,
    cache_size: int = 10_000,
    batch_threshold: int = 5_000,
    simplify_tolerance: float = 0.0,
    drop_extra_cols: bool = True,
    return_names_in_batch: bool = False,
) -> GeomapConfig:
    """Build GeomapConfig from a base path and options."""
    return GeomapConfig(
        shapefile_base=Path(shapefile_dir),
        cache_size=cache_size,
        batch_threshold=batch_threshold,
        simplify_tolerance=simplify_tolerance,
        drop_extra_cols=drop_extra_cols,
        return_names_in_batch=return_names_in_batch,
    )
