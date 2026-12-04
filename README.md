# shadowcalc

Work out **when** a photo was taken from the shadows in it.

If you know roughly where a photo is and you can measure a shadow (length vs. the object casting it, and which way it points), the sun can only have been in that spot at a few moments of the day. shadowcalc finds them.

```
$ shadowcalc when 52.3731 4.8926 2024-06-21 --ratio 1.1 --dir 73 --tz Europe/Amsterdam
16:44 – 17:22   sun 42.2° high, az 253°, shadow 1.10×
```

```
$ shadowcalc sun 52.3731 4.8926 2024-06-21T13:40 --tz Europe/Amsterdam
time        2024-06-21T13:40:00+02:00
elevation   61.07°
azimuth     178.89°  (shadows point to 359°)
shadow      0.55× object height
```

## how

- Sun position uses the NOAA solar position equations (≈0.1° accurate), with atmospheric refraction.
- `when` steps through the day every 2 minutes and keeps the times where both the shadow length ratio and the shadow direction match within tolerance, then groups them into windows.
- Pure Python, **no dependencies**.

## measuring from a photo

1. Pick a vertical object with a visible shadow on flat ground (pole, person, wall edge).
2. `ratio` = shadow length ÷ object height. Use the same units; perspective matters, so measure on objects close together.
3. `dir` = compass direction the shadow points to. Get it from the map: line up the street in the photo with satellite imagery.
4. Run it for the candidate date(s). Two windows (morning and afternoon) usually collapse to one once you add the direction.

## install

```bash
pip install git+https://github.com/alonized/shadowcalc
```

## python

```python
from datetime import datetime
from zoneinfo import ZoneInfo
from shadowcalc import sun_position, find_times

p = sun_position(48.8584, 2.2945, datetime(2024, 7, 14, 18, 0, tzinfo=ZoneInfo("Europe/Paris")))
print(p.elevation, p.azimuth)
```

## limits

Shadow measurements from photos are rough. Treat the output as a window to check against other clues (weather history, traffic, opening hours), not a timestamp.

MIT
