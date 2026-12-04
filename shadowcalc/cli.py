from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

from . import __version__
from .sun import find_times, shadow_ratio, sun_position


def _tz(name: str):
    if name.lower() in ("utc", "z"):
        return timezone.utc
    if name[0] in "+-":
        h, _, m = name[1:].partition(":")
        off = timedelta(hours=int(h), minutes=int(m or 0))
        return timezone(off if name[0] == "+" else -off)
    return ZoneInfo(name)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="shadowcalc", description="sun position and shadow maths for chronolocation")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sun", help="sun elevation/azimuth at a place and time")
    s.add_argument("lat", type=float)
    s.add_argument("lon", type=float)
    s.add_argument("time", help="ISO time, e.g. 2024-06-21T14:30")
    s.add_argument("--tz", default="UTC", help="timezone name or offset, e.g. Europe/Amsterdam or +02:00")

    f = sub.add_parser("when", help="find times of day that match a shadow from a photo")
    f.add_argument("lat", type=float)
    f.add_argument("lon", type=float)
    f.add_argument("date", help="e.g. 2024-06-21")
    f.add_argument("--ratio", type=float, help="shadow length / object height")
    f.add_argument("--dir", type=float, dest="az", help="shadow direction in degrees from north")
    f.add_argument("--tz", default="UTC")
    f.add_argument("--tol", type=float, default=0.1, help="ratio tolerance (fraction, default 0.1)")

    a = p.parse_args(argv)
    tz = _tz(a.tz)

    if a.cmd == "sun":
        t = datetime.fromisoformat(a.time)
        t = t.replace(tzinfo=tz) if t.tzinfo is None else t
        pos = sun_position(a.lat, a.lon, t)
        print(f"time        {t.isoformat()}")
        print(f"elevation   {pos.elevation:.2f}°" + ("" if pos.up else "  (below horizon)"))
        print(f"azimuth     {pos.azimuth:.2f}°  (shadows point to {(pos.azimuth + 180) % 360:.0f}°)")
        if pos.up:
            print(f"shadow      {shadow_ratio(pos.elevation):.2f}× object height")
        return 0

    if a.ratio is None and a.az is None:
        p.error("give --ratio and/or --dir")
    day = datetime.fromisoformat(a.date).replace(tzinfo=tz)
    hits = find_times(a.lat, a.lon, day, ratio=a.ratio, shadow_azimuth=a.az, tol_ratio=a.tol)
    if not hits:
        print("no matching times that day")
        return 1
    # group consecutive minutes into windows
    windows, cur = [], [hits[0]]
    for h in hits[1:]:
        if (h[0] - cur[-1][0]).total_seconds() <= 180:
            cur.append(h)
        else:
            windows.append(cur); cur = [h]
    windows.append(cur)
    for w in windows:
        mid = w[len(w) // 2][1]
        print(f"{w[0][0]:%H:%M} – {w[-1][0]:%H:%M}   sun {mid.elevation:.1f}° high, az {mid.azimuth:.0f}°, "
              f"shadow {shadow_ratio(mid.elevation):.2f}×")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
