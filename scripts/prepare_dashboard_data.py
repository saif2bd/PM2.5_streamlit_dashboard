"""Copy the dashboard data bundle from the parent PM2.5 project into ./data.

The script only READS from the parent project and only WRITES inside this
dashboard folder. It never moves, renames or edits a project file.

Usage (from the dashboard folder):
    python scripts/prepare_dashboard_data.py                 # parent folder is the project
    python scripts/prepare_dashboard_data.py --project-root PATH

Pilot outputs (working/pilot/...) are deliberately NOT copied: they come from a
PILOT_ONLY dry run of the imputation experiment and are not full results.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

DASH_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = DASH_DIR / "data"

# (relative source inside the project, copied filename, role)
BUNDLE: list[tuple[str, str, str]] = [
    ("working/dashboard_data/sites.parquet", "sites.parquet", "Site metadata and per-site summaries (92 cohort sites)"),
    ("working/dashboard_data/site_daily.parquet", "site_daily.parquet", "Daily PM2.5 per site on the full 2021-2024 site-day grid"),
    ("working/dashboard_data/area_month.parquet", "area_month.parquet", "Monthly metro panel mean with 95% CI and contributing sites"),
    ("working/dashboard_data/missingness.parquet", "missingness.parquet", "Site-day availability and natural-gap run length"),
    ("working/dashboard_data/neighbour_pairs.parquet", "neighbour_pairs.parquet", "Site-to-site distance and daily correlation (pairs within 500 km)"),
    ("working/dashboard_data/exclusions.csv", "exclusions.csv", "Rows and sites removed at each preprocessing step"),
    ("working/dashboard_data/kpis.json", "kpis.json", "Headline values written by the notebook (used as cross-checks)"),
    ("working/tables/data_dictionary.csv", "data_dictionary.csv", "Variable descriptions, dtypes, measurement levels and roles"),
    ("working/tables/duplicate_classes.csv", "duplicate_classes.csv", "Classification of same-site same-date duplicate rows"),
    ("working/tables/eda_descriptives.csv", "eda_descriptives.csv", "Notebook descriptive statistics (used to cross-check dashboard statistics)"),
    ("working/tables/eda_natural_gaps.csv", "eda_natural_gaps.csv", "Natural gap runs per site (used to cross-check gap computation)"),
    ("working/tables/eda_simultaneous_gaps.csv", "eda_simultaneous_gaps.csv", "Share of missing site-days that coincide within a metro"),
    ("working/tables/eda_freq_method.csv", "eda_freq_method.csv", "Frequency of method codes among analysed site-days"),
    ("working/tables/eda_freq_event.csv", "eda_freq_event.csv", "Frequency of exceptional-event types among analysed site-days"),
    ("working/tables/eda_freq_series_kind.csv", "eda_freq_series_kind.csv", "Frequency of T640 series kinds among analysed site-days"),
    ("working/tables/cohort_metros.csv", "cohort_metros.csv", "Selected metropolitan areas and their eligible location counts"),
    ("outputs/phase1/phase1_profile.json", "raw_profile.json", "Raw file profile: row and column counts per EPA yearly file"),
    ("data/raw/MANIFEST.csv", "source_manifest.csv", "Download URLs and SHA-256 of the raw EPA / Census files"),
]

DATE_COLS = ("date", "month", "start")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def describe(path: Path) -> tuple[object, object, str]:
    """Return (rows, cols, date range) for a tabular file; blanks otherwise."""
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    elif path.suffix == ".csv":
        df = pd.read_csv(path)
    else:
        return "", "", ""
    rng = ""
    for col in DATE_COLS:
        if col in df.columns:
            d = pd.to_datetime(df[col].astype(str), errors="coerce", format="mixed")
            if d.notna().any():
                rng = f"{d.min():%Y-%m-%d} to {d.max():%Y-%m-%d}"
                break
    return len(df), df.shape[1], rng


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project-root", type=Path, default=DASH_DIR.parent,
                    help="PM2.5 project folder (default: the parent of this dashboard folder)")
    args = ap.parse_args()
    root = args.project_root.resolve()

    missing = [src for src, _, _ in BUNDLE if not (root / src).is_file()]
    if missing:
        print("ERROR: required source files are missing (nothing was copied):", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for src, dst, role in BUNDLE:
        s, d = root / src, DATA_DIR / dst
        shutil.copy2(s, d)  # copy, never move
        digest = sha256(d)
        if digest != sha256(s):
            print(f"ERROR: checksum mismatch after copying {src}", file=sys.stderr)
            return 1
        n_rows, n_cols, rng = describe(d)
        rows.append({"source": src, "copied_as": dst, "sha256": digest, "bytes": d.stat().st_size,
                     "rows": n_rows, "columns": n_cols, "date_range": rng, "role": role})
        print(f"copied {src:55s} -> data/{dst:28s} rows={n_rows!s:>7} cols={n_cols!s:>3} {rng}")

    pd.DataFrame(rows).to_csv(DATA_DIR / "MANIFEST.csv", index=False)
    print(f"\nWrote data/MANIFEST.csv ({len(rows)} files). Pilot outputs were not copied by design.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
