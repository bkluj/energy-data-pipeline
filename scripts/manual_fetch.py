import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from energy_pipeline.entsoe.client import fetch_actual_load
from energy_pipeline.entsoe.validation import (
    EntsoeResponseError,
    validate_actual_load_response,
)
from energy_pipeline.storage import build_raw_path, save_raw_xml

# path to .env
env_path = Path(__file__).resolve().parent.parent / ".env"
# loading .env
load_dotenv(env_path)

api_key = os.getenv("ENTSOE_API_KEY")

if not api_key:
    raise ValueError("ENTSOE_API_KEY is missing")

start = datetime(2026, 11, 15, tzinfo=timezone.utc)
end = datetime(2026, 11, 16, tzinfo=timezone.utc)
bidding_zone = '10YPL-AREA-----S'
country = 'PL'

result = fetch_actual_load(
    start=start,
    end=end,
    bidding_zone=bidding_zone,
    api_key=api_key
)

print(f"Response type: {type(result)}")
print(f"Response size: {len(result)} bytes")
print(result[:300].decode("utf-8", errors="replace"))

try:
    validate_actual_load_response(result)
except EntsoeResponseError as err:
    print(f"Invalid ENTSO-E response, not saving: {err}")
    sys.exit(1)

raw_dir = Path(__file__).resolve().parent.parent / "data" / "raw"
raw_path = build_raw_path(base_dir=raw_dir, country=country, day=start.date())

try:
    save_raw_xml(content=result, path=raw_path)
    print(f"Saved raw XML to: {raw_path}")
except FileExistsError:
    print(f"File already exists, not overwriting: {raw_path}")
