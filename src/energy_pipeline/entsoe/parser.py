import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from energy_pipeline.entsoe.validation import (
    EntsoeResponseError,
    validate_actual_load_response,
)

RESOLUTIONS = {
    "PT15M": timedelta(minutes=15),
    "PT30M": timedelta(minutes=30),
    "PT60M": timedelta(minutes=60),
}

# A01 = one Point per interval. A03 omits Points that repeat the previous value,
# which this parser does not expand, so only A01 is accepted.
# MVP assumption: a TimeSeries without curveType is treated as A01.
SUPPORTED_CURVE_TYPE = "A01"


@dataclass(frozen=True)
class LoadRecord:
    interval_start_utc: datetime
    interval_end_utc: datetime
    load_mw: float


def parse_actual_load(content: bytes) -> list[LoadRecord]:
    """
    Parses an ENTSO-E Actual Total Load GL_MarketDocument into a list of LoadRecords.
    Records are returned in document order, without merging or filling gaps.
    Raises EntsoeResponseError if the document or any measurement is invalid.
    """
    validate_actual_load_response(content)
    root = ET.fromstring(content)           # z xml w stringu robi strukture obiektu ElementTree

    time_series_list = root.findall("{*}TimeSeries") # zwraca listę wszystkich dzieci TimeSeries z obiektu,
    if not time_series_list:
        raise EntsoeResponseError("Document contains no TimeSeries")

    records: list[LoadRecord] = []
    for time_series in time_series_list:
        curve_type = time_series.findtext("{*}curveType", default=SUPPORTED_CURVE_TYPE) # findtext znajduje pierwszy pasujący element i zwraca jego tekst
        if curve_type != SUPPORTED_CURVE_TYPE:
            raise EntsoeResponseError(f"Unsupported curveType: {curve_type}")

        periods = time_series.findall("{*}Period")
        if not periods:
            raise EntsoeResponseError("TimeSeries contains no Period")

        for period in periods:
            records.extend(_parse_period(period))

    return records


def _parse_period(period: ET.Element) -> list[LoadRecord]:
    period_start = _parse_utc_datetime(
        _required_text(period, "{*}timeInterval/{*}start")
    )
    period_end = _parse_utc_datetime(_required_text(period, "{*}timeInterval/{*}end"))
    if period_start >= period_end:
        raise EntsoeResponseError(
            f"Period start {period_start} is not before end {period_end}"
        )

    resolution_text = _required_text(period, "{*}resolution")
    step = RESOLUTIONS.get(resolution_text)
    if step is None:
        raise EntsoeResponseError(f"Unsupported resolution: {resolution_text}")

    points = period.findall("{*}Point")
    if not points:
        raise EntsoeResponseError("Period contains no Point")

    records = []
    for point in points:
        position, quantity = _parse_point(point)
        interval_start = period_start + (position - 1) * step
        interval_end = interval_start + step
        if interval_end > period_end:
            raise EntsoeResponseError(
                f"Point position {position} ends at {interval_end}, after period end {period_end}"
            )
        records.append(LoadRecord(interval_start, interval_end, quantity))

    return records


def _parse_point(point: ET.Element) -> tuple[int, float]:
    position_text = _required_text(point, "{*}position")
    quantity_text = _required_text(point, "{*}quantity")

    try:
        position = int(position_text)
    except ValueError as err:
        raise EntsoeResponseError(f"Invalid position: {position_text!r}") from err
    if position < 1:
        raise EntsoeResponseError(
            f"Position must be a positive integer, got {position}"
        )

    try:
        quantity = float(quantity_text)
    except ValueError as err:
        raise EntsoeResponseError(f"Invalid quantity: {quantity_text!r}") from err

    return position, quantity


def _required_text(element: ET.Element, path: str) -> str:
    text = element.findtext(path)
    if text is None or not text.strip():
        raise EntsoeResponseError(f"Missing required field: {path.replace('{*}', '')}")
    return text.strip()


def _parse_utc_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as err:
        raise EntsoeResponseError(f"Invalid datetime: {value!r}") from err
    if parsed.tzinfo is None:
        raise EntsoeResponseError(f"Datetime has no timezone: {value!r}")
    return parsed.astimezone(UTC)
