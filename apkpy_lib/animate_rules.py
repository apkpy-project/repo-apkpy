"""comp.animate(...): what the Previewer (features/motion_layer.py) and the phone
(ApkpyMotion, core/features/motion.py) share.

    title.animate(opacity=1, y=0, duration=300, curve="emphasized_decelerate")
    card.animate(scale=1.05, loop=True, reverse=True)
    badge.animate(background="#E5484D", then=done)

Each property moves from where it stands to the value given: opacity (0 to 1),
x and y (px in the Previewer, dp on the phone, from where the layout put it),
scale (1 is its own size), rotate (degrees, clockwise), background and color
(any CSS colour). A second animate() starts from wherever the first had got
to. The duration is in milliseconds; without one it is the visibility moment
of Theme(motion=), and with motion="none" every animation lands at once.

The gestures -- fade_in(), fade_out(), pop(), pulse(), shake() -- are short
sequences of these, written once below.
"""

import math
import re

from . import easing, motion

CODE = "U2051"
DOCS = "https://repo-apkpy.pages.dev/reference/motion/"

NUMBERS = ("opacity", "x", "y", "scale", "rotate")
COLOURS = ("background", "color")
PROPERTIES = NUMBERS + COLOURS
OPTIONS = ("duration", "curve", "delay", "loop", "reverse", "then")

# Where a property is when nothing has moved it.
RESTING = {"opacity": 1.0, "x": 0.0, "y": 0.0, "scale": 1.0, "rotate": 0.0}

# The gestures: (first values, [(targets, share of the duration, curve), ...],
# duration in moments of `visibility`). The shares add up to 1.
GESTURES = {
    "fade_in": ({"opacity": 0.0}, [({"opacity": 1.0}, 1.0, "standard")], 1.0),
    "fade_out": ({}, [({"opacity": 0.0}, 1.0, "standard")], 1.0),
    "pop": ({}, [({"scale": 1.12}, 0.4, "emphasized_decelerate"),
                 ({"scale": 1.0}, 0.6, "spring")], 2.0),
    "pulse": ({}, [({"scale": 1.06}, 0.5, "ease-in-out"),
                   ({"scale": 1.0}, 0.5, "ease-in-out")], 3.0),
    "shake": ({}, [({"x": 10.0}, 0.15, "ease-out"), ({"x": -9.0}, 0.2, "ease-in-out"),
                   ({"x": 7.0}, 0.2, "ease-in-out"), ({"x": -4.0}, 0.2, "ease-in-out"),
                   ({"x": 0.0}, 0.25, "ease-out")], 2.5),
}


def refuse(message, received, line=0, suggestions=None):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code=CODE,
        title="An animation ApkPy cannot build",
        cause=("animate() moves a component to the values it is given: opacity, x, "
               "y, scale, rotate, background and color, with duration= in "
               "milliseconds and curve= one of " + ", ".join(easing.names()) + "."),
        expected='card.animate(opacity=1, y=0, duration=300, curve="emphasized")',
        received=received,
        suggestions=suggestions or [
            'title.animate(opacity=0.4)',
            'icon.animate(rotate=360, duration=600, curve="standard", loop=True)',
        ],
        docs=DOCS,
        line=line,
    )


def curve_of(value, line=0):
    """The curve's spec; refused if the word is not a curve."""
    if value is None:
        return easing.CURVES[easing.DEFAULT]
    found = easing.parse(value)
    if found is None:
        refuse("%r is not a curve ApkPy knows." % (value,), "curve=%r" % (value,), line,
               suggestions=['curve="%s"' % name for name in ("standard", "emphasized", "spring")])
    return found


def duration_of(value, preset=None, line=0, moments=1.0):
    """Milliseconds: the number given, or the visibility moment; 0 with motion="none"."""
    if motion.is_disabled(preset):
        return 0
    if value is None:
        return int(round(motion.duration("visibility", preset) * moments))
    ms = motion.parse_duration(value, default=None)
    if ms is None:
        refuse("duration=%r is not a length of time." % (value,), "duration=%r" % (value,), line,
               suggestions=['duration=300', 'duration="0.3s"'])
    return ms


def colour_of(value, line=0):
    """'#RRGGBB' / '#AARRGGBB' for any CSS colour; refused otherwise."""
    from .core import css_colors
    text = css_colors.named(str(value).strip())
    if text.lower().startswith(("rgb", "hsl")):
        name, _, body = text.partition("(")
        text = css_colors.from_function(name, body.rstrip(")")) or text
    elif text.startswith("#") and len(text) in (5, 9):
        text = css_colors.from_css_hex(text[1:])
    if text.startswith("#") and len(text) == 4:
        text = "#" + "".join(d * 2 for d in text[1:])
    if not (text.startswith("#") and len(text) in (7, 9)):
        refuse("%r is not a colour." % (value,), repr(value), line,
               suggestions=['background="#E5484D"', 'color="white"'])
    try:
        int(text[1:], 16)
    except ValueError:
        refuse("%r is not a colour." % (value,), repr(value), line)
    return text.upper()


def argb(colour):
    """'#RRGGBB' / '#AARRGGBB' -> the 32-bit 0xAARRGGBB number."""
    digits = colour[1:]
    if len(digits) == 6:
        digits = "FF" + digits
    return int(digits, 16)


# --- transition: what set_state() and show()/hide() animate ------------------

# The CSS words a state can change, and what ApkPy moves for each.
TRANSITION_WORDS = {
    "all": "all",
    "background": "background", "background-color": "background",
    "background-image": "background",
    "border-color": "background", "border": "background", "border-width": "background",
    "border-radius": "background",
    "color": "color",
    "opacity": "opacity",
    "transform": "transform",
}


def transition_of(style, preset=None):
    """{what: (ms, curve spec, delay)} from a style's `transition:`.

    `transition: background-color 200ms, color 200ms ease-out` or
    `transition: all 250ms emphasized`. A bare duration (`transition: 240ms`,
    as before 1.16) is everything. With Theme(motion="none"), nothing.
    `what` is background, color, opacity, transform or all.
    """
    raw = str((style or {}).get("transition", "") or "").strip()
    if not raw or raw.lower() == "none" or motion.is_disabled(preset):
        return {}
    found = {}
    for part in raw.split(","):
        words = part.split()
        if not words:
            continue
        what, times, curve = "all", [], None
        for word in words:
            low = word.lower()
            ms = motion.parse_duration(low, default=None)
            if ms is not None and low not in ("none",):
                times.append(ms)
            elif low in TRANSITION_WORDS:
                what = TRANSITION_WORDS[low]
            elif easing.parse(low) is not None:
                curve = low
        if not times:
            continue
        found[what] = (times[0], easing.parse(curve) if curve else easing.CURVES["standard"],
                       times[1] if len(times) > 1 else 0)
    return found


def transition_for(style, what, preset=None):
    """(ms, curve, delay) for one kind of change, or None."""
    found = transition_of(style, preset)
    return found.get(what) or found.get("all")


def check_names(names, line=0):
    for name in names:
        if name not in PROPERTIES and name not in OPTIONS:
            refuse("animate() has no %s=." % name, "%s=..." % name, line)


# --- label.count_to() --------------------------------------------------------
# The number a label shows counting to a new one, in the "value" moment (a
# chart's bars move in it too) and through the chart's curve. It counts from
# the number the label shows, so a second count_to() starts where the first
# had got to. ApkpyMotion.count does these sums again in Java.

COUNT_OPTIONS = ("duration", "curve", "prefix", "suffix", "then")
COUNT_CURVE = "emphasized_decelerate"
COUNT_MOMENTS = motion.MOMENTS["value"]

_NUMBER = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


def count_decimals(value):
    """How many decimals the number counts in: as many as the target has
    (12.5 counts in tenths, 1234 in units), at most 6."""
    text = repr(float(value)).lower()
    if "e" in text or "n" in text:
        return 0
    return min(6, len(text.partition(".")[2].rstrip("0")))


def count_start(text, prefix="", suffix=""):
    """The number a label shows, without its prefix and suffix; 0 if none."""
    text = str(text or "")
    if prefix and text.startswith(prefix):
        text = text[len(prefix):]
    if suffix and text.endswith(suffix):
        text = text[:len(text) - len(suffix)]
    found = _NUMBER.search(text)
    return float(found.group(0)) if found else 0.0


def count_number(value, decimals):
    """``value`` written with ``decimals`` decimals, halves up, as on the phone."""
    scaled = int(math.floor(value * 10 ** decimals + 0.5))
    digits = str(abs(scaled))
    if decimals:
        digits = digits.rjust(decimals + 1, "0")
        digits = digits[:-decimals] + "." + digits[-decimals:]
    return ("-" if scaled < 0 else "") + digits


def count_text(start, end, progress, decimals, prefix="", suffix=""):
    return prefix + count_number(start + (end - start) * progress, decimals) + suffix


# --- set_value(animate=) and set_src(animate=) ------------------------------
# One content leaving and the next arriving: what leaves goes in the first
# part of the time, accelerating; what arrives takes the rest, decelerating.
# (y it leaves towards, y it arrives from, the size it is at while hidden).

SWITCHES = {
    "fade": (0.0, 0.0, 1.0),
    "slide_up": (-8.0, 8.0, 1.0),
    "scale": (0.0, 0.0, 0.92),
}
SWITCH_SHARE = 0.35
SWITCH_MOMENTS = 1.5
SWITCH_OUT = "emphasized_accelerate"
SWITCH_IN = "emphasized_decelerate"


def switch_of(kind, line=0):
    """(y out, y in, scale) of animate="fade" and the rest; refused otherwise."""
    found = SWITCHES.get(str(kind))
    if found is None:
        refuse("animate=%r is not a way to change content." % (kind,), "animate=%r" % (kind,),
               line, suggestions=['animate="%s"' % name for name in sorted(SWITCHES)])
    return found
