"""One screen replacing another: the numbers both sides read.

    on_click_navigate(detail, transition="shared_x")
    run(start_screen=home, theme=Theme(transition="fade_through"))

Each kind says what the screen arriving and the screen leaving do, as stretches
of (property, from, to, start, end): start and end are shares of the whole time.
x and y are shares of the screen's own width and height. Back plays the same
thing the other way round, so nothing here is written twice.

The phone gets these as res/anim files (core/features/screen_motion.py); the
Previewer composes them from photographs (features/screen_motion.py).
"""

import re

from . import motion

CODE = "U2055"
DOCS = "https://repo-apkpy.pages.dev/reference/motion/"

# Material's motion patterns: the outgoing screen is gone by 35% and the
# incoming one takes the rest, so the two are never read at once.
THROUGH = 0.35

KINDS = {
    "slide": {
        "enter": [("x", 1.0, 0.0, 0.0, 1.0)],
        "exit": [("x", 0.0, -0.3, 0.0, 1.0)],
    },
    "slide_up": {
        "enter": [("y", 1.0, 0.0, 0.0, 1.0)],
        "exit": [("y", 0.0, -0.3, 0.0, 1.0)],
    },
    "fade": {
        "enter": [("opacity", 0.0, 1.0, 0.0, 1.0)],
        "exit": [],
    },
    "fade_through": {
        "enter": [("opacity", 0.0, 1.0, THROUGH, 1.0), ("scale", 0.92, 1.0, THROUGH, 1.0)],
        "exit": [("opacity", 1.0, 0.0, 0.0, THROUGH)],
    },
    "zoom": {
        "enter": [("opacity", 0.0, 1.0, 0.0, 0.6), ("scale", 0.85, 1.0, 0.0, 1.0)],
        "exit": [("scale", 1.0, 1.06, 0.0, 1.0)],
    },
    "shared_x": {
        "enter": [("opacity", 0.0, 1.0, THROUGH, 1.0), ("x", 0.08, 0.0, 0.0, 1.0)],
        "exit": [("opacity", 1.0, 0.0, 0.0, THROUGH), ("x", 0.0, -0.08, 0.0, 1.0)],
    },
    "shared_y": {
        "enter": [("opacity", 0.0, 1.0, THROUGH, 1.0), ("y", 0.04, 0.0, 0.0, 1.0)],
        "exit": [("opacity", 1.0, 0.0, 0.0, THROUGH), ("y", 0.0, -0.04, 0.0, 1.0)],
    },
    "shared_z": {
        "enter": [("opacity", 0.0, 1.0, THROUGH, 1.0), ("scale", 0.8, 1.0, 0.0, 1.0)],
        "exit": [("opacity", 1.0, 0.0, 0.0, THROUGH), ("scale", 1.0, 1.1, 0.0, 1.0)],
    },
}


def refuse(message, received, line=0):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code=CODE,
        title="A screen transition ApkPy cannot build",
        cause="transition= is one of: " + ", ".join(motion.SCREEN_TRANSITIONS) + ".",
        expected='on_click_navigate(detail, transition="shared_x")',
        received=received,
        suggestions=['on_click_navigate(detail, transition="fade_through")',
                     'run(start_screen=home, theme=Theme(transition="shared_x"))'],
        docs=DOCS,
        line=line,
    )


# --- hero= : one element that goes from a screen to the next -------------------

HERO_COMPONENTS = ("image", "avatar", "card", "container")
HERO_PREFIX = "apkpy_hero_"
# What the rest of the screen does while a hero flies.
HERO_KIND = "fade"
_HERO_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def refuse_hero(message, received, line=0):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code=CODE,
        title="A hero ApkPy cannot build",
        cause="hero= is a name written in the file, on an image, avatar, card or "
              "container, and the same name on the screen it goes to.",
        expected='image("cover.jpg", hero="cover", screen=detail)',
        received=received,
        suggestions=['image("cover.jpg", hero="cover", screen=home)',
                     'image("cover.jpg", hero="cover", screen=detail)'],
        docs=DOCS,
        line=line,
    )


def hero_name(value, line=0):
    """The name, or None when there is none."""
    if value is None:
        return None
    if not isinstance(value, str) or not _HERO_NAME.match(value):
        refuse_hero("hero=%r is not a name: letters, digits and _." % (value,),
                    "hero=%r" % (value,), line)
    return value


def transition_name(name):
    return HERO_PREFIX + name


def hero_box(start, end, progress):
    """(x, y, width, height) `progress` (0 to 1, not eased) of the way."""
    eased = motion.ease(max(0.0, min(1.0, progress)))
    return tuple(a + (b - a) * eased for a, b in zip(start, end))


def backwards(layer):
    """The same stretches, played from the end to the start."""
    return [(name, end, start, 1.0 - stop, 1.0 - begin)
            for name, start, end, begin, stop in layer]


def parts(kind):
    """{"enter", "exit", "back_enter", "back_exit"}: what each screen does.

    back_enter is the screen coming back (what left, undone); back_exit is
    the screen closing (what arrived, undone).
    """
    found = KINDS[kind]
    return {"enter": found["enter"], "exit": found["exit"],
            "back_enter": backwards(found["exit"]), "back_exit": backwards(found["enter"])}


def layers(kind, back=False):
    """(the one underneath, the one on top). The screen opened is on top both
    when it arrives and when it closes."""
    found = parts(kind)
    return (found["back_enter"], found["back_exit"]) if back else (found["exit"], found["enter"])


def values_at(layer, progress):
    """{opacity, x, y, scale} `progress` (0 to 1, not eased) into the whole."""
    values = {"opacity": 1.0, "x": 0.0, "y": 0.0, "scale": 1.0}
    for name, start, end, begin, stop in layer:
        span = max(1e-6, stop - begin)
        local = max(0.0, min(1.0, (progress - begin) / span))
        values[name] = start + (end - start) * motion.ease(local)
    return values
