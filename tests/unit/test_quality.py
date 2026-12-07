from datetime import UTC, datetime

import pytest

from energy_pipeline.entsoe.parser import LoadRecord
from energy_pipeline.quality.checks import DataQualityError, validate_load_records


def utc(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 11, 15, hour, minute, tzinfo=UTC)


def test_valid_records_pass_and_input_is_unchanged():
    """
    Checks that valid records pass and the input list is not modified
    """
    records = [
        LoadRecord(utc(0, 15), utc(0, 30), 15100.5),
        LoadRecord(utc(0, 0), utc(0, 15), 0.0),
    ]
    original = list(records)

    validate_load_records(records)

    assert records == original


def test_empty_input_raises():
    """
    Checks that an empty dataset is rejected
    """
    with pytest.raises(DataQualityError, match="Dataset contains no records"):
        validate_load_records([])


def test_negative_load_raises():
    """
    Checks that a negative load value is rejected
    """
    records = [LoadRecord(utc(0), utc(1), -5.0)]

    with pytest.raises(DataQualityError, match="Negative load value detected: -5.0"):
        validate_load_records(records)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_load_raises(value):
    """
    Checks that NaN and Infinity are rejected
    """
    records = [LoadRecord(utc(0), utc(1), value)]

    with pytest.raises(DataQualityError, match="Non-finite load value detected"):
        validate_load_records(records)


@pytest.mark.parametrize(
    ("start", "end"),
    [(utc(1), utc(1)), (utc(2), utc(1))],
)
def test_invalid_interval_raises(start, end):
    """
    Checks that intervals where start is not before end are rejected
    """
    records = [LoadRecord(start, end, 100.0)]

    with pytest.raises(DataQualityError, match="Invalid measurement interval"):
        validate_load_records(records)


def test_duplicate_interval_raises():
    """
    Checks that the same interval appearing twice is rejected
    """
    records = [
        LoadRecord(utc(0), utc(1), 100.0),
        LoadRecord(utc(1), utc(2), 200.0),
        LoadRecord(utc(0), utc(1), 150.0),
    ]

    with pytest.raises(DataQualityError, match="Duplicate measurement interval"):
        validate_load_records(records)
