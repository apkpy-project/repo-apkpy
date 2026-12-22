"""expander(): a title that opens what is under it.

    faq = expander("How do refunds work?", id="faq", screen=home)
    label("Within 30 days, from the orders page.", parent=faq)

``#faq`` styles the whole box and ``#faq_body`` the part that opens. The sizes,
times and curves are here, for the Previewer (features/expander.py) and the
phone (ApkpyExpander, core/features/expander.py).
"""

import math

from . import motion

CODE = "U2054"
DOCS = "https://repo-apkpy.pages.dev/ui-components/"

METHODS = ("expand", "collapse", "toggle")

HEAD_HEIGHT = 48
HEAD_PADDING = 16
TITLE_SIZE = 16
CHEVRON = 24
# The chevron on a 24-unit grid, pointing down; open, it has turned half a turn.
CHEVRON_POINTS = ((6.0, 9.0), (12.0, 15.0), (18.0, 9.0))
CHEVRON_WIDTH = 2.0
OPEN_ANGLE = 180.0

OPEN_MOMENTS = 1.5
OPEN_CURVE = "emphasized_decelerate"
CLOSE_CURVE = "emphasized_accelerate"


def refuse(message, received, line=0, suggestions=None):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code=CODE,
        title="An expander ApkPy cannot build",
        cause=("expander() is a title written in the source, and what opens under it "
               "is what is given parent= the expander."),
        expected='faq = expander("Shipping", id="faq", screen=home, expanded=False)',
        received=received,
        suggestions=suggestions or [
            'faq = expander("Shipping", screen=home)',
            'label("Two days.", parent=faq)',
        ],
        docs=DOCS,
        line=line,
    )


def time_ms(preset=None):
    """How long it takes to open or close in this Theme(motion=)."""
    return int(round(motion.duration("visibility", preset) * OPEN_MOMENTS))


def body_id(comp_id):
    """The id of the part that opens, for its own CSS block."""
    return "%s_body" % comp_id if comp_id else None


def chevron_points(angle, size=CHEVRON):
    """The chevron's three points, turned `angle` degrees about its middle."""
    turn = math.radians(angle)
    scale = size / float(CHEVRON)
    points = []
    for x, y in CHEVRON_POINTS:
        dx, dy = x - 12.0, y - 12.0
        points.append(((12.0 + dx * math.cos(turn) - dy * math.sin(turn)) * scale,
                       (12.0 + dx * math.sin(turn) + dy * math.cos(turn)) * scale))
    return points
