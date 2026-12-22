"""@keyframes and the animation properties: what the Previewer and the phone share.

    @keyframes rise {
        from { opacity: 0; transform: translateY(24px) scale(0.96); }
        60%  { opacity: 1; }
        to   { transform: none; }
    }
    hero_title {
        animation: rise 500ms emphasized-decelerate 100ms;
    }

A keyframe animation plays when the component appears. Each property moves
through the stops that name it -- at 0% and 100% a property no stop names is
where the component has it -- and the curve applies to each stretch between
two stops, as in CSS. What moves: opacity, transform (translate, translateX,
translateY, scale, rotate), background-color and color; margin-top and
margin-left in a stop, as ApkPy wrote them before 1.16, move it the same way
as translateY and translateX.

`values_at(...)` is the one place the numbers are worked out; the Previewer's
Track calls it, and ApkpyMotion.keyframes() in Java repeats it step by step
(tests/features/test_motion_keyframes.py runs both).
"""

import math
import re

from . import easing, motion

# Where a property is when nothing moves it.
RESTING = {"opacity": 1.0, "x": 0.0, "y": 0.0, "scale": 1.0, "rotate": 0.0}
NUMBERS = ("opacity", "x", "y", "scale", "rotate")
COLOURS = ("background", "color")

DIRECTIONS = ("normal", "reverse", "alternate", "alternate-reverse")
FILLS = ("none", "forwards", "backwards", "both")
DEFAULT_MS = 600            # the duration ApkPy has always given a keyframe animation

_NUMBER = r"[+-]?(?:\d+\.?\d*|\.\d+)"
_TRANSFORM = re.compile(r"(translateX|translateY|translate|scale|rotate)\(([^)]*)\)", re.I)


def _length(text):
    match = re.match(r"^\s*(" + _NUMBER + r")\s*(px|dp)?\s*$", str(text))
    return float(match.group(1)) if match else None


def _angle(text):
    match = re.match(r"^\s*(" + _NUMBER + r")\s*(deg|turn|rad)?\s*$", str(text))
    if not match:
        return None
    amount = float(match.group(1))
    unit = (match.group(2) or "deg").lower()
    if unit == "turn":
        return amount * 360.0
    if unit == "rad":
        return math.degrees(amount)
    return amount


def transform_values(text):
    """`translate(10px, -4px) scale(1.1) rotate(8deg)` -> {x, y, scale, rotate}.

    `none` is everything at rest. Answers None for anything it cannot read.
    """
    raw = str(text or "").strip()
    if raw.lower() == "none":
        return {"x": 0.0, "y": 0.0, "scale": 1.0, "rotate": 0.0}
    found = {}
    rest = _TRANSFORM.sub("", raw).strip()
    if rest:
        return None
    for name, body in _TRANSFORM.findall(raw):
        parts = [part.strip() for part in body.split(",") if part.strip()]
        name = name.lower()
        if name == "translate" and parts:
            x = _length(parts[0])
            y = _length(parts[1]) if len(parts) > 1 else 0.0
            if x is None or y is None:
                return None
            found["x"], found["y"] = x, y
        elif name == "translatex" and len(parts) == 1 and _length(parts[0]) is not None:
            found["x"] = _length(parts[0])
        elif name == "translatey" and len(parts) == 1 and _length(parts[0]) is not None:
            found["y"] = _length(parts[0])
        elif name == "scale" and len(parts) in (1, 2):
            try:
                found["scale"] = float(parts[0])
            except ValueError:
                return None
        elif name == "rotate" and len(parts) == 1 and _angle(parts[0]) is not None:
            found["rotate"] = _angle(parts[0])
        else:
            return None
    return found


def _stop_offsets(stage):
    """'from', 'to', '50%', '0%, 100%' -> [0.0, ...]; None if not a stop."""
    offsets = []
    for part in str(stage).split(","):
        part = part.strip().lower()
        if part == "from":
            offsets.append(0.0)
        elif part == "to":
            offsets.append(1.0)
        else:
            match = re.match(r"^(" + _NUMBER + r")%$", part)
            if not match:
                return None
            offsets.append(max(0.0, min(1.0, float(match.group(1)) / 100.0)))
    return offsets


def stop_values(props, colour_of=None):
    """One stop's declarations -> {property: number or '#RRGGBB'}."""
    values = {}
    for key, raw in props.items():
        key = key.strip().lower()
        text = str(raw).strip()
        if key == "opacity":
            try:
                values["opacity"] = max(0.0, min(1.0, float(text)))
            except ValueError:
                pass
        elif key == "transform":
            moved = transform_values(text)
            if moved:
                values.update(moved)
        elif key == "scale":
            try:
                values["scale"] = float(text)
            except ValueError:
                pass
        elif key in ("margin-top", "translate-y"):
            if _length(text) is not None:
                values["y"] = _length(text)
        elif key in ("margin-left", "translate-x"):
            if _length(text) is not None:
                values["x"] = _length(text)
        elif key in ("background-color", "background") and colour_of is not None:
            colour = colour_of(text)
            if colour:
                values["background"] = colour
        elif key == "color" and colour_of is not None:
            colour = colour_of(text)
            if colour:
                values["color"] = colour
    return values


def tracks(frames, colour_of=None):
    """@keyframes {stage: {prop: value}} -> {property: [(offset, value), ...]}.

    Each property moves through the stops that name it; at 0% and 100% one
    that is not named stands where the component has it (RESTING; a colour
    with no stop at an end keeps the nearest one).
    """
    stops = []
    for stage, props in (frames or {}).items():
        offsets = _stop_offsets(stage)
        if offsets is None:
            continue
        values = stop_values(props or {}, colour_of)
        for offset in offsets:
            stops.append((offset, values))
    stops.sort(key=lambda pair: pair[0])
    found = {}
    for offset, values in stops:
        for name, value in values.items():
            points = found.setdefault(name, [])
            points = [p for p in points if abs(p[0] - offset) > 1e-9]
            points.append((offset, value))
            found[name] = sorted(points, key=lambda p: p[0])
    for name, points in found.items():
        if points[0][0] > 0.0:
            points.insert(0, (0.0, RESTING.get(name, points[0][1])))
        if points[-1][0] < 1.0:
            points.append((1.0, RESTING.get(name, points[-1][1])))
    return found


# --- The animation properties ---------------------------------------------

def _iterations(text):
    raw = str(text).strip().lower()
    if raw == "infinite":
        return -1
    try:
        value = float(raw)
    except ValueError:
        return None
    return max(1, int(math.ceil(value))) if value > 0 else None


def animation_of(style):
    """The component's animation, from its style, or None.

    {name, ms, curve, delay, iterations (-1 for ever), direction, fill}. The
    shorthand `animation: name 500ms ease-out 100ms infinite alternate both`
    and the long properties both work; the long ones win, as in CSS when they
    come after.
    """
    style = style or {}
    found = {}
    shorthand = str(style.get("animation", "") or "").strip()
    if shorthand and shorthand.lower() != "none":
        times = []
        for word in re.findall(r"cubic-bezier\([^)]*\)|\S+", shorthand):
            low = word.lower()
            if motion.parse_duration(low, default=None) is not None and re.match(r"^" + _NUMBER + r"(ms|s)$", low):
                times.append(motion.parse_duration(low, 0))
            elif easing.parse(low) is not None:
                found["curve"] = low
            elif low in DIRECTIONS:
                found["direction"] = low
            elif low in FILLS:
                found["fill"] = low
            elif _iterations(low) is not None and (low == "infinite" or re.match(r"^" + _NUMBER + r"$", low)):
                found["iterations"] = _iterations(low)
            elif low not in ("running", "paused", "normal"):
                found["name"] = word
        if times:
            found["ms"] = times[0]
        if len(times) > 1:
            found["delay"] = times[1]
    if style.get("animation-name"):
        found["name"] = str(style["animation-name"]).strip()
    if style.get("animation-duration") is not None:
        found["ms"] = motion.parse_duration(style["animation-duration"], DEFAULT_MS)
    if style.get("animation-timing-function"):
        found["curve"] = str(style["animation-timing-function"]).strip().lower()
    if style.get("animation-delay") is not None:
        found["delay"] = motion.parse_duration(style["animation-delay"], 0)
    if style.get("animation-iteration-count") is not None:
        found["iterations"] = _iterations(style["animation-iteration-count"]) or 1
    if style.get("animation-direction"):
        found["direction"] = str(style["animation-direction"]).strip().lower()
    if style.get("animation-fill-mode"):
        found["fill"] = str(style["animation-fill-mode"]).strip().lower()
    if not found.get("name") or found["name"].lower() == "none":
        return None
    return {
        "name": found["name"],
        "ms": found.get("ms", DEFAULT_MS),
        # Before 1.16 a keyframe animation always used the curve every other
        # movement in ApkPy used; it stays the one without a word.
        "curve": found.get("curve") or "legacy",
        "delay": found.get("delay", 0),
        "iterations": found.get("iterations", 1),
        "direction": found.get("direction", "normal") if found.get("direction") in DIRECTIONS else "normal",
        # Before 1.16 the end of the animation stayed (fillAfter); `none`
        # puts the component back, as CSS does, when it is asked for.
        "fill": found.get("fill", "forwards") if found.get("fill") in FILLS else "forwards",
    }


# --- Where everything is at a moment ----------------------------------------

def _mix_colour(a, b, amount):
    def channels(text):
        digits = text.lstrip("#")
        if len(digits) == 6:
            digits = "FF" + digits
        return [int(digits[i:i + 2], 16) for i in (0, 2, 4, 6)]
    ca, cb = channels(a), channels(b)
    amount = max(0.0, min(1.0, amount))
    mixed = [int(round(x + (y - x) * amount)) for x, y in zip(ca, cb)]
    return "#%02X%02X%02X%02X" % tuple(mixed)


def progress_at(animation, elapsed_ms):
    """(linear progress in the pass, over?) -- the delay, the passes and the
    direction worked out. Before the delay, None."""
    elapsed = elapsed_ms - animation["delay"]
    if elapsed < 0:
        return None, False
    ms = animation["ms"]
    iterations = animation["iterations"]
    if ms <= 0:
        passes, fraction = (iterations if iterations > 0 else 1), 0.0
        over = True
    else:
        run = elapsed / float(ms)
        over = iterations > 0 and run >= iterations
        if over:
            passes, fraction = iterations - 1, 1.0
        else:
            passes, fraction = int(run), run - int(run)
    direction = animation["direction"]
    backwards = direction == "reverse" or (direction == "alternate" and passes % 2 == 1) \
        or (direction == "alternate-reverse" and passes % 2 == 0)
    return (1.0 - fraction if backwards else fraction), over


def values_at(found_tracks, curve, progress):
    """{property: value} at a linear `progress` through the stops; the curve
    eases each stretch between two stops, as CSS does."""
    spec = easing.spec(curve)
    values = {}
    for name, points in found_tracks.items():
        if progress <= points[0][0]:
            values[name] = points[0][1]
            continue
        if progress >= points[-1][0]:
            values[name] = points[-1][1]
            continue
        for (o1, v1), (o2, v2) in zip(points, points[1:]):
            if o1 <= progress <= o2:
                local = (progress - o1) / (o2 - o1) if o2 > o1 else 1.0
                eased = easing.value(spec, local)
                if name in COLOURS:
                    values[name] = _mix_colour(v1, v2, eased)
                else:
                    values[name] = v1 + (v2 - v1) * eased
                break
    return values
