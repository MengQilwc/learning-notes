"""Filter merged.csv by hotel name, drop ads and duplicates."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def clean_merged( 
    folder: Path,
    source_name: str = "merged.csv",
    output_name: str = "merged_cleaned.csv",
) -> Path:
    """Remove duplicate hotels and rows containing '广告' in hotel name."""
    src = folder / source_name
    if not src.exists():
        raise FileNotFoundError(f"Source CSV not found: {src}")

    df = pd.read_csv(src)

    if "酒店名称" not in df.columns:
        raise KeyError("Column '酒店名称' not found in CSV.")

    # Drop rows whose hotel name contains the keyword “广告”
    mask_ads = df["酒店名称"].astype(str).str.contains("广告", na=False)
    df = df.loc[~mask_ads].copy()

    # Drop duplicate hotel names, keep the first occurrence
    df = df.drop_duplicates(subset=["酒店名称"], keep="first")

    out_path = folder / output_name
    df.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    try:
        result = clean_merged(base_dir)
        print(f"Cleaned CSV written to: {result}")
    except Exception as exc:
        print(f"Cleaning failed: {exc}")

