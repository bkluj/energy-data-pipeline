import math
from datetime import datetime

from energy_pipeline.entsoe.parser import LoadRecord


class DataQualityError(Exception):
    """Raised when parsed records fail a data quality check."""


def validate_load_records(records: list[LoadRecord]) -> None:
    """
    Validates Actual Total Load records and raises DataQualityError on the first failure.

    Expects records from one homogeneous Actual Total Load series for a single
    bidding zone. LoadRecord has no zone or TimeSeries identifier, so duplicates
    are detected by (interval_start_utc, interval_end_utc) only. Records from
    different zones or independent series must not be combined before calling this.
    A response containing multiple TimeSeries is not assumed to be one logical
    series: overlapping intervals between them are reported as duplicates.

    The input is only read: records are not modified, sorted, removed or filled.
    """
    if not records:
        raise DataQualityError("Dataset contains no records")

    seen_intervals: set[tuple[datetime, datetime]] = set()
    for record in records:
        start = record.interval_start_utc
        end = record.interval_end_utc

        if not math.isfinite(record.load_mw):
            raise DataQualityError(
                f"Non-finite load value detected: {record.load_mw} at {start}"
            )
        if record.load_mw < 0:
            raise DataQualityError(
                f"Negative load value detected: {record.load_mw} at {start}"
            )
        if start >= end:
            raise DataQualityError(
                f"Invalid measurement interval: start {start} is not before end {end}"
            )

        interval = (start, end)
        if interval in seen_intervals:
            raise DataQualityError(
                f"Duplicate measurement interval detected: {start} - {end}"
            )
        seen_intervals.add(interval)
