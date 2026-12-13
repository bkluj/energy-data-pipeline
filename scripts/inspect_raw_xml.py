"""
Processes a previously downloaded ENTSO-E Actual Total Load XML file and prints a summary.
Optionally saves the processed DataFrame as a Parquet file.

Usage:
    uv run python scripts/inspect_raw_xml.py data/raw/entsoe/actual_load/PL/2026-11-15.xml
    uv run python scripts/inspect_raw_xml.py data/raw/entsoe/actual_load/PL/2026-11-15.xml \\
        --output data/processed/entsoe/actual_load/PL/2026-11-15.parquet
"""

import argparse
import sys
from pathlib import Path

from energy_pipeline.entsoe.validation import EntsoeResponseError
from energy_pipeline.processing import process_raw_xml
from energy_pipeline.quality.checks import DataQualityError
from energy_pipeline.storage import save_parquet

parser = argparse.ArgumentParser(
    description="Process a raw ENTSO-E Actual Total Load XML file."
)
parser.add_argument("xml_path", type=Path, help="path to a saved raw XML file")
parser.add_argument(
    "--output",
    type=Path,
    help="save the processed data to this Parquet file (never overwrites)",
)
args = parser.parse_args()

path = args.xml_path

try:
    df = process_raw_xml(path)
except FileNotFoundError:
    print(f"File not found: {path}")
    sys.exit(1)
except EntsoeResponseError as err:
    print(f"Invalid ENTSO-E document: {err}")
    sys.exit(1)
except DataQualityError as err:
    print(f"Data quality check failed: {err}")
    sys.exit(1)

print(f"File: {path}")
print(f"Records: {len(df)}")
print(f"First interval start (UTC): {df['interval_start_utc'].min()}")
print(f"Last interval end (UTC): {df['interval_end_utc'].max()}")
print(
    f"Load [MW]: min {df['load_mw'].min():.1f}, "
    f"mean {df['load_mw'].mean():.1f}, max {df['load_mw'].max():.1f}"
)
print()
print(df.head(10).to_string(index=False))

if args.output is not None:
    print()
    try:
        save_parquet(df, args.output)
    except FileExistsError:
        print(f"Output file already exists, not overwriting: {args.output}")
        sys.exit(1)
    print(f"Saved Parquet to: {args.output}")
