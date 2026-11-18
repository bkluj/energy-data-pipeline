from datetime import datetime, timezone
import pytest
from energy_pipeline.entsoe.client import build_actual_load_params
from zoneinfo import ZoneInfo

def test_build_actual_load_params_valid_dates():
    """
        Tests building parameters
    """
    start = datetime(2022, 10, 10, 1, 12, tzinfo = timezone.utc)
    end = datetime(2026, 11, 18, 4, 20, tzinfo = timezone.utc)

    res = build_actual_load_params(start=start, end=end, bidding_zone='10YPL-AREA-----S')

    assert res['periodStart'] == '202210100112'
    assert res['periodEnd'] == '202611180420'

def test_build_actual_load_params_invalid_dates():
    """
    Tests raising error when invalid dates occure
    """
    start = datetime(2026, 10, 10, 1, 12, tzinfo=timezone.utc)
    end = datetime(2022, 11, 18, 4, 20, tzinfo=timezone.utc)

    with pytest.raises(ValueError):
        build_actual_load_params(
            start=start,
            end=end,
            bidding_zone='10YPL-AREA-----S')

def test_build_actual_load_params_missing_timezone():
    """
    Checks if the error is raised when no timezone is specified
    """
    start = datetime(2026, 10, 10, 1, 12)
    end = datetime(2026, 11, 18, 4, 20, tzinfo=timezone.utc)

    with pytest.raises(ValueError):
        build_actual_load_params(
            start=start,
            end=end,
            bidding_zone='10YPL-AREA-----S')

def test_build_actual_load_params_timezone_conversion():
    """
    Asserts correction of the timezone conversion
    """
    start = datetime(2026, 11, 18, 10, 30, tzinfo=ZoneInfo("Europe/Warsaw"))
    end = datetime(2026, 11, 18, 12, 30, tzinfo=ZoneInfo("Europe/Warsaw"))

    res = build_actual_load_params(start=start, end=end, bidding_zone='10YPL-AREA-----S')

    assert res["periodStart"] == "202611180930"
    assert res["periodEnd"] == "202611181130"