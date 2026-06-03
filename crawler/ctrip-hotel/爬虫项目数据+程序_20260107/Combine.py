"""Merge all CSV files in the target folder into a single CSV."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def read_csv_with_fallback(path: Path) -> pd.DataFrame:
    """Read CSV with utf-8 first, fall back to gbk for legacy files."""
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="gbk")


def merge_csvs(folder: Path, output_name: str = "merged.csv") -> Path:
    """Merge all CSV files in folder into one file."""
    csv_files = [
        p for p in sorted(folder.glob("*.csv")) if p.name != output_name
    ]
    if not csv_files:
        raise FileNotFoundError("No CSV files found to merge.")

    frames = []
    for csv_path in csv_files:
        df = read_csv_with_fallback(csv_path)
        df["source_file"] = csv_path.name
        frames.append(df)

    merged = pd.concat(frames, ignore_index=True, sort=False)
    output_path = folder / output_name
    merged.to_csv(output_path, index=False)
    return output_path


if __name__ == "__main__":
    # Read CSVs from the subfolder "汇总csv" under the current directory
    base_dir = Path(__file__).resolve().parent / "汇总csv"
    try:
        output = merge_csvs(base_dir)
        print(f"Merged CSV written to: {output}")
    except Exception as exc:
        print(f"Merge failed: {exc}")

