"""Solar position using the NOAA general solar position equations (accurate to ~0.1 degree).

Everything is plain maths, no dependencies.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class SunPos:
    elevation: float  # degrees above the horizon (refraction corrected)
    azimuth: float    # degrees clockwise from true north

    @property
    def up(self) -> bool:
        return self.elevation > 0


def _julian_century(t: datetime) -> float:
    jd = t.timestamp() / 86400.0 + 2440587.5
    return (jd - 2451545.0) / 36525.0


def sun_position(lat: float, lon: float, when: datetime) -> SunPos:
    if when.tzinfo is None:
        raise ValueError("give a timezone-aware datetime (e.g. ...tzinfo=timezone.utc)")
    t = when.astimezone(timezone.utc)
    jc = _julian_century(t)

    geom_mean_long = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360
    geom_mean_anom = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    ecc = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    m = math.radians(geom_mean_anom)
    eq_ctr = (math.sin(m) * (1.914602 - jc * (0.004817 + 0.000014 * jc))
              + math.sin(2 * m) * (0.019993 - 0.000101 * jc) + math.sin(3 * m) * 0.000289)
    true_long = geom_mean_long + eq_ctr
    omega = 125.04 - 1934.136 * jc
    app_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    mean_obliq = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60
    obliq = mean_obliq + 0.00256 * math.cos(math.radians(omega))
    decl = math.degrees(math.asin(math.sin(math.radians(obliq)) * math.sin(math.radians(app_long))))

    y = math.tan(math.radians(obliq / 2)) ** 2
    l0 = math.radians(geom_mean_long)
    eq_time = 4 * math.degrees(y * math.sin(2 * l0) - 2 * ecc * math.sin(m) + 4 * ecc * y * math.sin(m) * math.cos(2 * l0)
                                - 0.5 * y * y * math.sin(4 * l0) - 1.25 * ecc * ecc * math.sin(2 * m))

    minutes = t.hour * 60 + t.minute + t.second / 60 + t.microsecond / 6e7
    true_solar = (minutes + eq_time + 4 * lon) % 1440
    hour_angle = true_solar / 4 - 180 if true_solar >= 0 else true_solar / 4 + 180

    la, dc, ha = map(math.radians, (lat, decl, hour_angle))
    cos_zen = max(-1.0, min(1.0, math.sin(la) * math.sin(dc) + math.cos(la) * math.cos(dc) * math.cos(ha)))
    zen = math.degrees(math.acos(cos_zen))
    elev = 90 - zen

    # atmospheric refraction
    if elev > 85:
        refr = 0.0
    elif elev > 5:
        te = math.tan(math.radians(elev))
        refr = 58.1 / te - 0.07 / te**3 + 0.000086 / te**5
    elif elev > -0.575:
        refr = 1735 + elev * (-518.2 + elev * (103.4 + elev * (-12.79 + elev * 0.711)))
    else:
        refr = -20.772 / math.tan(math.radians(elev))
    elev += refr / 3600

    sz = math.sin(math.radians(zen))
    if sz < 1e-9:
        az = 180.0
    else:
        c = (math.sin(la) * cos_zen - math.sin(dc)) / (math.cos(la) * sz)
        c = max(-1.0, min(1.0, c))
        az = math.degrees(math.acos(c))
        az = (az + 180) % 360 if hour_angle > 0 else (540 - az) % 360
    return SunPos(round(elev, 4), round(az, 4))


def shadow_ratio(elevation: float) -> float:
    """Shadow length divided by object height for a given sun elevation."""
    if elevation <= 0:
        return math.inf
    return 1 / math.tan(math.radians(elevation))


def find_times(lat: float, lon: float, day: datetime, ratio: float | None = None,
               shadow_azimuth: float | None = None, tol_ratio: float = 0.1, tol_az: float = 8.0,
               step_minutes: int = 2) -> list[tuple[datetime, SunPos]]:
    """Times on `day` (in its timezone) where the sun would cast the shadow you measured.

    ratio: shadow length / object height (measure it in the photo).
    shadow_azimuth: direction the shadow points, degrees from north (sun azimuth + 180).
    """
    if day.tzinfo is None:
        raise ValueError("give a timezone-aware datetime")
    start = day.replace(hour=0, minute=0, second=0, microsecond=0)
    hits = []
    for i in range(0, 24 * 60, step_minutes):
        t = start + timedelta(minutes=i)
        p = sun_position(lat, lon, t)
        if not p.up:
            continue
        if ratio is not None and abs(shadow_ratio(p.elevation) - ratio) > tol_ratio * max(ratio, 0.2):
            continue
        if shadow_azimuth is not None:
            d = abs(((p.azimuth + 180) % 360) - shadow_azimuth) % 360
            if min(d, 360 - d) > tol_az:
                continue
        hits.append((t, p))
    return hits
