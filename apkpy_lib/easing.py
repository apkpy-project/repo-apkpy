"""Easing curves, worked out the same way on the phone and in the Previewer.

A curve turns the linear progress of an animation (0 at the start, 1 at the
end) into how far the thing has moved. The phone does not use Android's
PathInterpolator for these: `ApkpyEase.java` (core/features/motion.py) is
written from the table below and solves each curve with the same steps as
:func:`value`, so a test can run both and compare them number by number. A
curve that read the same on paper but was solved two ways would drift by a
pixel here and there, and timing is the one thing a screenshot never shows.

Names:

* ``linear``
* Material 3: ``standard``, ``decelerate``, ``accelerate``, ``emphasized``,
  ``emphasized_decelerate``, ``emphasized_accelerate``
* ``legacy`` -- the curve ApkPy has used since 1.3 (fast_out_slow_in)
* CSS keywords: ``ease``, ``ease-in``, ``ease-out``, ``ease-in-out``
* ``overshoot`` -- goes a little past the end and comes back
* ``bounce`` -- lands and bounces, like a ball
* ``spring`` -- a soft spring that settles by the end
* ``cubic-bezier(x1, y1, x2, y2)``, as in CSS
"""

import math
import re

__all__ = ["CURVES", "DEFAULT", "names", "parse", "value", "spec"]

# Each curve is (kind, numbers):
#   "linear", ()
#   "path", (x1, y1, x2, y2, x3, y3, ...): cubic segments from (0, 0), each
#           starting where the one before ended and the last ending at (1, 1)
#   "bounce", ()
#   "spring", (damping ratio,)
CURVES = {
    "linear": ("linear", ()),
    "standard": ("path", (0.2, 0.0, 0.0, 1.0, 1.0, 1.0)),
    "decelerate": ("path", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0)),
    "accelerate": ("path", (0.3, 0.0, 1.0, 1.0, 1.0, 1.0)),
    # Material's emphasized easing is a path of two curves, not one bezier.
    "emphasized": ("path", (0.05, 0.0, 0.133333, 0.06, 0.166666, 0.4,
                            0.208333, 0.82, 0.25, 1.0, 1.0, 1.0)),
    "emphasized_decelerate": ("path", (0.05, 0.7, 0.1, 1.0, 1.0, 1.0)),
    "emphasized_accelerate": ("path", (0.3, 0.0, 0.8, 0.15, 1.0, 1.0)),
    "legacy": ("path", (0.4, 0.0, 0.2, 1.0, 1.0, 1.0)),
    "ease": ("path", (0.25, 0.1, 0.25, 1.0, 1.0, 1.0)),
    "ease-in": ("path", (0.42, 0.0, 1.0, 1.0, 1.0, 1.0)),
    "ease-out": ("path", (0.0, 0.0, 0.58, 1.0, 1.0, 1.0)),
    "ease-in-out": ("path", (0.42, 0.0, 0.58, 1.0, 1.0, 1.0)),
    "overshoot": ("path", (0.34, 1.56, 0.64, 1.0, 1.0, 1.0)),
    "bounce": ("bounce", ()),
    "spring": ("spring", (0.5,)),
}

DEFAULT = "standard"

_ALIASES = {
    "ease_in": "ease-in", "ease_out": "ease-out", "ease_in_out": "ease-in-out",
    "emphasized-decelerate": "emphasized_decelerate",
    "emphasized-accelerate": "emphasized_accelerate",
}

_CUBIC = re.compile(
    r'^cubic-bezier\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)$')


def names():
    return sorted(CURVES)


def parse(text, default=None):
    """A curve's spec, (kind, numbers), from a name or `cubic-bezier(...)`.

    Answers `default` for anything else (None by default), so the caller
    decides whether an unknown word is an error or a fallback.
    """
    if text is None:
        return default
    raw = str(text).strip().lower()
    if not raw:
        return default
    raw = _ALIASES.get(raw, raw)
    if raw in CURVES:
        return CURVES[raw]
    match = _CUBIC.match(raw)
    if match:
        x1, y1, x2, y2 = (float(group) for group in match.groups())
        if 0.0 <= x1 <= 1.0 and 0.0 <= x2 <= 1.0:
            return ("path", (x1, y1, x2, y2, 1.0, 1.0))
    return default


def spec(curve):
    """(kind, numbers) for a name, a `cubic-bezier(...)` or a spec already."""
    if isinstance(curve, tuple) and len(curve) == 2 and isinstance(curve[0], str):
        return curve
    found = parse(curve)
    if found is None:
        raise ValueError(
            "unknown curve %r; expected one of %s, or cubic-bezier(x1, y1, x2, y2)"
            % (curve, ", ".join(names())))
    return found


# --- Solving ----------------------------------------------------------------
# The same steps, in the same order, as ApkpyEase.java: Newton from t = x for
# up to 8 steps, then halving the interval if Newton has not landed. Change
# one and the other must change with it (tests/features/test_motion_curves.py
# compares the two).

def _cubic(t, a, b, c, d):
    u = 1.0 - t
    return u * u * u * a + 3.0 * u * u * t * b + 3.0 * u * t * t * c + t * t * t * d


def _cubic_slope(t, a, b, c, d):
    u = 1.0 - t
    return 3.0 * u * u * (b - a) + 6.0 * u * t * (c - b) + 3.0 * t * t * (d - c)


def _solve(x, x0, x1, x2, x3):
    """t in [0, 1] where the segment's x is `x`."""
    span = x3 - x0
    t = (x - x0) / span if span > 0 else 0.0
    for _ in range(8):
        error = _cubic(t, x0, x1, x2, x3) - x
        if abs(error) < 1e-9:
            return t
        slope = _cubic_slope(t, x0, x1, x2, x3)
        if abs(slope) < 1e-9:
            break
        t -= error / slope
        if t < 0.0 or t > 1.0:
            break
    low, high = 0.0, 1.0
    t = 0.5
    for _ in range(60):
        t = (low + high) / 2.0
        if _cubic(t, x0, x1, x2, x3) < x:
            low = t
        else:
            high = t
    return t


def _path(x, numbers):
    x0, y0 = 0.0, 0.0
    for start in range(0, len(numbers), 6):
        x1, y1, x2, y2, x3, y3 = numbers[start:start + 6]
        if x <= x3 or start + 6 >= len(numbers):
            t = _solve(x, x0, x1, x2, x3)
            return _cubic(t, y0, y1, y2, y3)
        x0, y0 = x3, y3
    return 1.0


def _bounce(x):
    n, d = 7.5625, 2.75
    if x < 1.0 / d:
        return n * x * x
    if x < 2.0 / d:
        x -= 1.5 / d
        return n * x * x + 0.75
    if x < 2.5 / d:
        x -= 2.25 / d
        return n * x * x + 0.9375
    x -= 2.625 / d
    return n * x * x + 0.984375


def _spring(x, zeta):
    # An underdamped spring whose swing has shrunk to a thousandth by the end,
    # so the duration is the whole movement, as with every other curve.
    omega = math.log(1000.0) / zeta
    damped = omega * math.sqrt(1.0 - zeta * zeta)
    envelope = math.exp(-zeta * omega * x)
    return 1.0 - envelope * (math.cos(damped * x)
                             + (zeta * omega / damped) * math.sin(damped * x))


def value(curve, progress):
    """How far along, for a linear `progress` in [0, 1].

    0 and 1 are answered exactly. In between, overshoot, bounce and spring can
    go past 1 for a moment, which is what they are for.
    """
    kind, numbers = spec(curve)
    x = float(progress)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if kind == "linear":
        return x
    if kind == "path":
        return _path(x, numbers)
    if kind == "bounce":
        return _bounce(x)
    if kind == "spring":
        return _spring(x, numbers[0])
    raise ValueError("unknown curve kind %r" % (kind,))
