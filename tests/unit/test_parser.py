from datetime import UTC, datetime

import pytest

from energy_pipeline.entsoe.parser import LoadRecord, parse_actual_load
from energy_pipeline.entsoe.validation import EntsoeResponseError

NAMESPACE = "urn:iec62325.351:tc57wg16:451-6:generationloaddocument:3:0"


def make_period(
    start: str, end: str, resolution: str, points: list[tuple[str, str]]
) -> str:
    point_xml = "".join(
        f"<Point><position>{position}</position><quantity>{quantity}</quantity></Point>"
        for position, quantity in points
    )
    return (
        f"<Period><timeInterval><start>{start}</start><end>{end}</end></timeInterval>"
        f"<resolution>{resolution}</resolution>{point_xml}</Period>"
    )


def make_document(*time_series_periods: str, curve_type: str = "A01") -> bytes:
    time_series = "".join(
        f"<TimeSeries><curveType>{curve_type}</curveType>{period}</TimeSeries>"
        for period in time_series_periods
    )
    return f'<GL_MarketDocument xmlns="{NAMESPACE}">{time_series}</GL_MarketDocument>'.encode()


def utc(hour: int, minute: int = 0, day: int = 15) -> datetime:
    return datetime(2026, 11, day, hour, minute, tzinfo=UTC)


def test_parses_pt15m_series():
    """
    Checks timestamps, interval ends and values for a 15-minute series
    """
    period = make_period(
        "2026-11-15T00:00Z",
        "2026-11-15T01:00Z",
        "PT15M",
        [("1", "15000"), ("2", "15100.5"), ("3", "15200")],
    )

    records = parse_actual_load(make_document(period))

    assert records == [
        LoadRecord(utc(0, 0), utc(0, 15), 15000.0),
        LoadRecord(utc(0, 15), utc(0, 30), 15100.5),
        LoadRecord(utc(0, 30), utc(0, 45), 15200.0),
    ]
    assert records[0].interval_start_utc.tzinfo == UTC


def test_parses_pt60m_series():
    """
    Checks that 60-minute points are spaced one hour apart
    """
    period = make_period(
        "2026-11-15T00:00Z",
        "2026-11-15T03:00Z",
        "PT60M",
        [("1", "100"), ("3", "300")],
    )

    records = parse_actual_load(make_document(period))

    assert records == [
        LoadRecord(utc(0), utc(1), 100.0),
        LoadRecord(utc(2), utc(3), 300.0),
    ]


def test_parses_multiple_time_series_and_periods():
    """
    Checks that every Period is parsed and records are not merged
    """
    first = make_period(
        "2026-11-14T23:00Z", "2026-11-15T00:00Z", "PT60M", [("1", "100")]
    )
    second = make_period(
        "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT60M", [("1", "200")]
    )

    records = parse_actual_load(make_document(first, second))

    assert records == [
        LoadRecord(utc(23, day=14), utc(0), 100.0),
        LoadRecord(utc(0), utc(1), 200.0),
    ]


@pytest.mark.parametrize(
    ("document", "message"),
    [
        (make_document(), "no TimeSeries"),
        (
            make_document(
                make_period(
                    "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT15M", [("0", "1")]
                )
            ),
            "positive integer",
        ),
        (
            make_document(
                make_period(
                    "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT15M", [("1", "abc")]
                )
            ),
            "Invalid quantity",
        ),
        (
            make_document(
                make_period(
                    "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT15M", [("1", "")]
                )
            ),
            "Missing required field: quantity",
        ),
        (
            make_document(
                make_period(
                    "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT15M", [("5", "1")]
                )
            ),
            "after period end",
        ),
        (b"<GL_MarketDocument>", "not valid XML"),
    ],
)
def test_invalid_data_raises(document, message):
    """
    Checks that missing or malformed data is rejected instead of skipped
    """
    with pytest.raises(EntsoeResponseError, match=message):
        parse_actual_load(document)


def test_unsupported_resolution_raises():
    """
    Checks that an unknown resolution is rejected
    """
    period = make_period("2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT5M", [("1", "1")])

    with pytest.raises(EntsoeResponseError, match="Unsupported resolution: PT5M"):
        parse_actual_load(make_document(period))


def test_unsupported_curve_type_raises():
    """
    Checks that curveType A03 (compressed points) is rejected
    """
    period = make_period(
        "2026-11-15T00:00Z", "2026-11-15T01:00Z", "PT15M", [("1", "1")]
    )

    with pytest.raises(EntsoeResponseError, match="Unsupported curveType: A03"):
        parse_actual_load(make_document(period, curve_type="A03"))
