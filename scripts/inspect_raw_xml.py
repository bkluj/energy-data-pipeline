"""
Processes a previously downloaded ENTSO-E Actual Total Load XML file and prints a summary.

Usage:
    uv run python scripts/inspect_raw_xml.py data/raw/entsoe/actual_load/PL/2026-11-15.xml
"""

import sys
from pathlib import Path

from energy_pipeline.entsoe.validation import EntsoeResponseError
from energy_pipeline.processing import process_raw_xml
from energy_pipeline.quality.checks import DataQualityError

if len(sys.argv) != 2:
    print("Usage: python scripts/inspect_raw_xml.py <path-to-xml>")
    sys.exit(2)

path = Path(sys.argv[1])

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
