from datetime import UTC, date, datetime

import pandas as pd
import pytest

from energy_pipeline.entsoe.parser import LoadRecord
from energy_pipeline.processing import records_to_dataframe
from energy_pipeline.storage import build_raw_path, save_parquet, save_raw_xml

SAMPLE_XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<GL_MarketDocument>\xc5\x81\xc3\xb3d\xc5\xba</GL_MarketDocument>\n'


def test_save_raw_xml_preserves_bytes(tmp_path):
    """
    Checks that the saved file contains exactly the original bytes
    """
    path = tmp_path / "response.xml"

    saved_path = save_raw_xml(SAMPLE_XML, path)

    assert saved_path == path
    assert path.read_bytes() == SAMPLE_XML


def test_save_raw_xml_creates_missing_directories(tmp_path):
    """
    Checks that missing parent directories are created automatically
    """
    path = build_raw_path(tmp_path, "PL", date(2026, 11, 15))

    save_raw_xml(SAMPLE_XML, path)

    assert path == tmp_path / "entsoe" / "actual_load" / "PL" / "2026-11-15.xml"
    assert path.is_file()


def test_save_raw_xml_does_not_overwrite_existing_file(tmp_path):
    """
    Checks that an existing file is not overwritten
    """
    path = tmp_path / "response.xml"
    path.write_bytes(b"original")

    with pytest.raises(FileExistsError):
        save_raw_xml(SAMPLE_XML, path)

    assert path.read_bytes() == b"original"


def make_load_dataframe() -> pd.DataFrame:
    return records_to_dataframe(
        [
            LoadRecord(
                datetime(2026, 11, 15, 0, 0, tzinfo=UTC),
                datetime(2026, 11, 15, 0, 15, tzinfo=UTC),
                15000.0,
            ),
            LoadRecord(
                datetime(2026, 11, 15, 0, 15, tzinfo=UTC),
                datetime(2026, 11, 15, 0, 30, tzinfo=UTC),
                15100.123,
            ),
        ]
    )


def test_save_parquet_round_trip_preserves_data(tmp_path):
    """
    Checks that reading the saved file gives back the same DataFrame
    and that the input DataFrame is not modified
    """
    df = make_load_dataframe()
    original = df.copy()
    path = tmp_path / "2026-11-15.parquet"

    saved_path = save_parquet(df, path)
    result = pd.read_parquet(saved_path)

    assert saved_path == path
    pd.testing.assert_frame_equal(result, original)
    pd.testing.assert_frame_equal(df, original)


def test_save_parquet_preserves_utc_timestamps(tmp_path):
    """
    Checks that interval columns are read back as timezone-aware UTC datetimes
    """
    path = tmp_path / "2026-11-15.parquet"
    save_parquet(make_load_dataframe(), path)

    result = pd.read_parquet(path)

    assert str(result["interval_start_utc"].dt.tz) == "UTC"
    assert str(result["interval_end_utc"].dt.tz) == "UTC"
    assert result["interval_start_utc"].iloc[1] == pd.Timestamp(
        "2026-11-15 00:15", tz="UTC"
    )
    assert result["load_mw"].dtype == "float64"
    assert result["load_mw"].tolist() == [15000.0, 15100.123]


def test_save_parquet_creates_missing_directories(tmp_path):
    """
    Checks that missing parent directories are created automatically
    """
    path = (
        tmp_path / "processed" / "entsoe" / "actual_load" / "PL" / "2026-11-15.parquet"
    )

    save_parquet(make_load_dataframe(), path)

    assert path.is_file()


def test_save_parquet_empty_dataframe_keeps_schema(tmp_path):
    """
    Checks that an empty DataFrame keeps its columns, UTC timezone and float type,
    which come from the Parquet schema rather than from the values.
    (Timestamp precision may widen from seconds to milliseconds, because
    Parquet has no seconds unit.)
    """
    df = records_to_dataframe([])
    path = tmp_path / "empty.parquet"

    save_parquet(df, path)
    result = pd.read_parquet(path)

    assert result.empty
    assert list(result.columns) == list(df.columns)
    assert str(result["interval_start_utc"].dt.tz) == "UTC"
    assert str(result["interval_end_utc"].dt.tz) == "UTC"
    assert result["load_mw"].dtype == "float64"
