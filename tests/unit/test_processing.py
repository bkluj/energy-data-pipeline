from datetime import UTC, datetime

import pandas as pd
import pytest

from energy_pipeline.entsoe.parser import LoadRecord
from energy_pipeline.entsoe.validation import EntsoeResponseError
from energy_pipeline.processing import process_raw_xml, records_to_dataframe
from energy_pipeline.quality.checks import DataQualityError

NAMESPACE = "urn:iec62325.351:tc57wg16:451-6:generationloaddocument:3:0"
COLUMNS = ["interval_start_utc", "interval_end_utc", "load_mw"]


def utc(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 11, 15, hour, minute, tzinfo=UTC)


def make_document(points: str) -> bytes:
    return (
        f'<GL_MarketDocument xmlns="{NAMESPACE}"><TimeSeries><curveType>A01</curveType>'
        "<Period><timeInterval><start>2026-11-15T00:00Z</start>"
        "<end>2026-11-15T01:00Z</end></timeInterval>"
        f"<resolution>PT15M</resolution>{points}</Period>"
        "</TimeSeries></GL_MarketDocument>"
    ).encode()


def point(position: int, quantity: str) -> str:
    return (
        f"<Point><position>{position}</position><quantity>{quantity}</quantity></Point>"
    )


def test_records_to_dataframe_columns_types_and_values():
    """
    Checks column names, UTC dtypes, values and that input order is kept
    """
    records = [
        LoadRecord(utc(0, 15), utc(0, 30), 15100.5),
        LoadRecord(utc(0, 0), utc(0, 15), 15000.0),
    ]

    df = records_to_dataframe(records)

    assert list(df.columns) == COLUMNS
    assert str(df["interval_start_utc"].dt.tz) == "UTC"
    assert str(df["interval_end_utc"].dt.tz) == "UTC"
    assert df["load_mw"].dtype == "float64"
    assert df["interval_start_utc"].tolist() == [
        pd.Timestamp(utc(0, 15)),
        pd.Timestamp(utc(0, 0)),
    ]
    assert df["interval_end_utc"].tolist() == [
        pd.Timestamp(utc(0, 30)),
        pd.Timestamp(utc(0, 15)),
    ]
    assert df["load_mw"].tolist() == [15100.5, 15000.0]


def test_records_to_dataframe_empty_input():
    """
    Checks that an empty list gives an empty DataFrame with the expected schema
    """
    df = records_to_dataframe([])

    assert df.empty
    assert list(df.columns) == COLUMNS
    assert str(df["interval_start_utc"].dt.tz) == "UTC"
    assert df["load_mw"].dtype == "float64"


def test_process_raw_xml_returns_dataframe(tmp_path):
    """
    Checks the full local flow: file -> parse -> quality checks -> DataFrame
    """
    path = tmp_path / "2026-11-15.xml"
    path.write_bytes(make_document(point(1, "15000") + point(2, "15100.5")))

    df = process_raw_xml(path)

    assert list(df.columns) == COLUMNS
    assert len(df) == 2
    assert df["interval_start_utc"].iloc[1] == pd.Timestamp(utc(0, 15))
    assert df["load_mw"].tolist() == [15000.0, 15100.5]


def test_process_raw_xml_rejects_invalid_document(tmp_path):
    """
    Checks that a non-data ENTSO-E document is rejected by validation
    """
    path = tmp_path / "error.xml"
    path.write_bytes(b"<Acknowledgement_MarketDocument/>")

    with pytest.raises(EntsoeResponseError):
        process_raw_xml(path)


def test_process_raw_xml_rejects_failed_quality_check(tmp_path):
    """
    Checks that records failing a data quality check are not converted
    """
    path = tmp_path / "duplicate.xml"
    path.write_bytes(make_document(point(1, "15000") + point(1, "15000")))

    with pytest.raises(DataQualityError, match="Duplicate measurement interval"):
        process_raw_xml(path)


def test_process_raw_xml_missing_file(tmp_path):
    """
    Checks that a missing file raises FileNotFoundError
    """
    with pytest.raises(FileNotFoundError):
        process_raw_xml(tmp_path / "missing.xml")
