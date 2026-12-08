from pathlib import Path

import pandas as pd

from energy_pipeline.entsoe.parser import LoadRecord, parse_actual_load
from energy_pipeline.quality.checks import validate_load_records


def records_to_dataframe(records: list[LoadRecord]) -> pd.DataFrame:
    """
    Converts LoadRecords into a DataFrame with one row per record, in input order.

    Columns: interval_start_utc and interval_end_utc (timezone-aware UTC datetimes)
    and load_mw (float). An empty list gives an empty DataFrame with the same columns.
    """
    return pd.DataFrame(
        {
            "interval_start_utc": pd.to_datetime(
                [record.interval_start_utc for record in records], utc=True
            ),
            "interval_end_utc": pd.to_datetime(
                [record.interval_end_utc for record in records], utc=True
            ),
            "load_mw": pd.Series(
                [record.load_mw for record in records], dtype="float64"
            ),
        }
    )


def process_raw_xml(path: Path) -> pd.DataFrame:
    """
    Reads a saved ENTSO-E Actual Total Load XML file, parses it, runs the data
    quality checks and returns the records as a DataFrame.

    Raises FileNotFoundError, EntsoeResponseError or DataQualityError.
    """
    records = parse_actual_load(path.read_bytes())
    validate_load_records(records)
    return records_to_dataframe(records)
