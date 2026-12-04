from datetime import datetime, timezone, timedelta

import pytest

from shadowcalc import find_times, shadow_ratio, sun_position
from shadowcalc.cli import main

UTC = timezone.utc


def test_equinox_noon_equator_is_overhead():
    # around the march equinox the sun is nearly overhead at the equator at solar noon
    p = sun_position(0.0, 0.0, datetime(2024, 3, 20, 12, 7, tzinfo=UTC))
    assert p.elevation > 89


def test_known_value_amsterdam_summer():
    # solstice noon in Amsterdam: 90 - 52.37 + 23.44 = 61.07° elevation, sun due south
    p = sun_position(52.37, 4.90, datetime(2024, 6, 21, 11, 40, tzinfo=UTC))
    assert p.elevation == pytest.approx(61.07, abs=0.2)
    assert p.azimuth == pytest.approx(180, abs=3)


def test_night_is_below_horizon():
    assert not sun_position(52.37, 4.90, datetime(2024, 12, 21, 0, 0, tzinfo=UTC)).up


def test_morning_sun_in_the_east():
    p = sun_position(52.37, 4.90, datetime(2024, 6, 21, 5, 0, tzinfo=UTC))
    assert 45 < p.azimuth < 100


def test_shadow_ratio():
    assert shadow_ratio(45) == pytest.approx(1.0)
    assert shadow_ratio(-1) == float("inf")


def test_find_times_round_trip():
    t = datetime(2024, 8, 10, 15, 0, tzinfo=UTC)
    p = sun_position(40.0, -3.7, t)
    hits = find_times(40.0, -3.7, t, ratio=shadow_ratio(p.elevation), shadow_azimuth=(p.azimuth + 180) % 360)
    assert any(abs((h - t).total_seconds()) <= 120 for h, _ in hits)


def test_naive_datetime_rejected():
    with pytest.raises(ValueError):
        sun_position(0, 0, datetime(2024, 1, 1))


def test_cli_sun(capsys):
    assert main(["sun", "52.37", "4.90", "2024-06-21T13:40", "--tz", "+02:00"]) == 0
    assert "elevation" in capsys.readouterr().out
