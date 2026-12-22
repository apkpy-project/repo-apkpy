"""glass: a surface that shows what is behind it, softened and bent.

``card { glass: liquid; }`` is the glass of the newest phone interfaces: what
is behind the box is blurred and its colours deepened, the box's curved edge
bends it the way a lens does -- what is just outside the edge shows inside
it -- a light catches the rim, and a little of the box's own colour lies over
it all. Three kinds:

* ``liquid``  -- the everyday one: blurred, bent at the edge, tinted lightly;
* ``clear``   -- barely blurred, bent more, almost no tint: over photos;
* ``frosted`` -- heavily blurred, not bent, tinted more: text over busy things.

``backdrop-filter: blur(12px) saturate(160%)``, the browser's property, is the
blur and the colour alone. Next to ``glass:`` it sets those two; on its own it
blurs what is behind and nothing else, as a browser does.

``background-color`` is the tint (``rgba(255, 255, 255, 0.3)``); without one,
the theme's surface at the kind's strength. ``border-radius`` is the shape.

The Previewer (features/glass.py) and the phone (ApkpyGlass) draw it from the
same numbers, and bend the edge with the same formula (``bend``/``offset``),
written again in the phone's shader.

It moves, too (the end of this file): a finger on it lights it from under the
finger and a glass that can be tapped swells a little; on a glass bottom bar
the chosen tab is a drop of glass that slides, stretching, to the next one and
follows a finger dragged along the bar; a glass shown again after hide()
comes in as the light bends more and more, rather than fading. Springs, with
the theme's motion: ``Theme(motion="none")`` and Android's animations off
stop it all.
"""

import math
import re

KINDS = ("liquid", "clear", "frosted")

# All lengths in dp. blur is the Gaussian's standard deviation, as CSS reads
# blur(); depth is how far the edge reaches out for what it shows, bezel how
# wide the curved edge is; rim and sheen are the white of the light on the
# edge and over the top; tint is how strong the surface colour lies over it
# when the stylesheet gives none.
_KIND_VALUES = {
    "liquid": {"blur": 8.0, "saturate": 1.6, "depth": 12.0, "bezel": 18.0,
               "dispersion": 0.3, "rim": 0.6, "sheen": 0.10, "tint": 0.22},
    "clear": {"blur": 1.5, "saturate": 1.25, "depth": 14.0, "bezel": 20.0,
              "dispersion": 0.35, "rim": 0.7, "sheen": 0.06, "tint": 0.06},
    "frosted": {"blur": 18.0, "saturate": 1.3, "depth": 0.0, "bezel": 0.0,
                "dispersion": 0.0, "rim": 0.3, "sheen": 0.0, "tint": 0.55},
}

# How strong an opaque background lies over a backdrop-filter of its own.
BACKDROP_TINT = 0.3

# Where nothing behind can be blurred (Android 11 and earlier, a desktop the
# Previewer cannot photograph), the tint is laid on at least this strong, so
# text on the glass stays readable over whatever is behind it.
FALLBACK_TINT = 0.85

RIM_WIDTH = 1.0         # dp
# The rim's light, along the diagonal from the top-left corner: bright where
# the light falls, faint across the middle, a second glint bottom-right.
RIM_STOPS = ((0.0, 1.0), (0.4, 0.12), (0.6, 0.12), (1.0, 0.5))
SHEEN_REACH = 0.5       # the sheen fades out halfway down

# Room the picture behind needs around the box: the edge reaches out by
# depth, and a blur near the box's side reads that far too.
_BLUR_REACH = 2.0


class Glass(object):
    """One glass surface, resolved: what both renderers draw."""

    __slots__ = ("kind", "blur", "saturate", "depth", "bezel", "dispersion",
                 "rim", "sheen", "tint")

    def __init__(self, kind, blur, saturate, depth, bezel, dispersion, rim, sheen, tint):
        self.kind = kind
        self.blur = float(blur)
        self.saturate = float(saturate)
        self.depth = float(depth)
        self.bezel = float(bezel)
        self.dispersion = float(dispersion)
        self.rim = float(rim)
        self.sheen = float(sheen)
        self.tint = float(tint)

    def __repr__(self):
        return "Glass(%s)" % ", ".join("%s=%r" % (k, getattr(self, k)) for k in self.__slots__)

    def __eq__(self, other):
        return isinstance(other, Glass) and all(
            getattr(self, k) == getattr(other, k) for k in self.__slots__)

    def __ne__(self, other):
        return not self == other

    def __hash__(self):
        return hash(tuple(getattr(self, k) for k in self.__slots__))

    def margin(self, scale=1.0):
        """Pixels of what is behind needed past each side of the box."""
        return int(math.ceil((self.depth + _BLUR_REACH * self.blur) * scale)) + 1


def parse_backdrop(value):
    """``{'blur': dp, 'saturate': factor}`` from a backdrop-filter, only the
    functions it gives. ``none`` (or nothing ApkPy reads) is {}."""
    found = {}
    for name, argument in re.findall(r"([a-z-]+)\(\s*([^)]*)\)", str(value or "").lower()):
        argument = argument.strip()
        if name == "blur":
            match = re.match(r"^(\d+(?:\.\d+)?)\s*(px|dp)?$", argument)
            if match:
                found["blur"] = float(match.group(1))
        elif name == "saturate":
            match = re.match(r"^(\d+(?:\.\d+)?)\s*(%)?$", argument)
            if match:
                number = float(match.group(1))
                found["saturate"] = number / 100.0 if match.group(2) else number
    return found


def kind_of(value):
    """The kind a ``glass:`` value names, or None (none, off, or a word ApkPy
    does not have)."""
    word = str(value or "").strip().lower()
    return word if word in KINDS else None


def parse(style):
    """The Glass a component's CSS asks for, or None.

    ``style`` is the component's own declarations (a dict)."""
    style = style or {}
    kind = kind_of(style.get("glass"))
    backdrop = parse_backdrop(style.get("backdrop-filter"))
    if kind is None:
        if not backdrop or backdrop.get("blur", 0.0) <= 0 and \
                abs(backdrop.get("saturate", 1.0) - 1.0) < 1e-6:
            return None
        # The browser's property alone: the blur and the colour, no lens and
        # no light. An opaque background would hide the blur, so it lies at
        # BACKDROP_TINT (tint_alpha).
        return Glass("backdrop", backdrop.get("blur", 0.0), backdrop.get("saturate", 1.0),
                     0.0, 0.0, 0.0, 0.0, 0.0, BACKDROP_TINT)
    values = dict(_KIND_VALUES[kind])
    values.update(backdrop)
    return Glass(kind, values["blur"], values["saturate"], values["depth"], values["bezel"],
                 values["dispersion"], values["rim"], values["sheen"], values["tint"])


def unknown_value(value):
    """True for a ``glass:`` value that is neither a kind nor a way of saying
    no: the stylesheet has a word ApkPy would otherwise drop in silence."""
    word = str(value or "").strip().lower()
    return bool(word) and word not in KINDS and word not in ("none", "off", "false", "0")


# --- The edge -----------------------------------------------------------------

def corner_radius(radius, width, height):
    """The radius the box is drawn with: no more than half its shorter side."""
    return max(0.0, min(float(radius), width / 2.0, height / 2.0))


def bezel_width(glass, radius, width, height):
    """How wide the curved edge is: the kind's bezel, but never wider than
    the corner (a square box has no curve to bend through) or half the box."""
    if glass.depth <= 0 or glass.bezel <= 0:
        return 0.0
    r = corner_radius(radius, width, height)
    return max(0.0, min(glass.bezel, max(r, glass.bezel * 0.5), width / 2.0, height / 2.0))


def box_distance(x, y, half_w, half_h, radius):
    """Signed distance from (x, y) -- measured from the box's centre -- to the
    edge of a rounded box: negative inside. The shader's box()."""
    qx = abs(x) - half_w + radius
    qy = abs(y) - half_h + radius
    outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
    return outside + min(max(qx, qy), 0.0) - radius


def bend(t):
    """How far the edge bends at ``t`` (0 where the curve starts, 1 at the
    edge), as a share of depth: a circle's profile, flat inside, steep at
    the rim."""
    t = max(0.0, min(1.0, t))
    return 1.0 - math.sqrt(max(0.0, 1.0 - t * t))


def offset(x, y, width, height, radius, bezel, depth):
    """(dx, dy): where the glass at (x, y) -- box coordinates, from its
    top-left -- shows what is behind it, relative to straight through.
    Outward, along the edge's normal, by depth * bend(t)."""
    if bezel <= 0 or depth <= 0:
        return 0.0, 0.0
    half_w, half_h = width / 2.0, height / 2.0
    r = corner_radius(radius, width, height)
    px, py = x - half_w, y - half_h
    d = box_distance(px, py, half_w, half_h, r)
    if d > 0 or d < -bezel:
        return 0.0, 0.0
    nx = box_distance(px + 1.0, py, half_w, half_h, r) - box_distance(px - 1.0, py, half_w, half_h, r)
    ny = box_distance(px, py + 1.0, half_w, half_h, r) - box_distance(px, py - 1.0, half_w, half_h, r)
    length = math.hypot(nx, ny)
    if length < 1e-6:
        return 0.0, 0.0
    amount = depth * bend(1.0 + d / bezel)
    return nx / length * amount, ny / length * amount


# --- Colour -------------------------------------------------------------------

# Android's ColorMatrix.setSaturation weights, so both saturate alike.
_LUMA = (0.213, 0.715, 0.072)


def saturation_matrix(amount):
    """The 3x4 matrix (rows R, G, B; last column the offset) that saturates
    by ``amount`` -- the one ColorMatrix.setSaturation builds."""
    s = float(amount)
    inverse = 1.0 - s
    r, g, b = (w * inverse for w in _LUMA)
    return ((r + s, g, b, 0.0),
            (r, g + s, b, 0.0),
            (r, g, b + s, 0.0))


def android_blur_radius(sigma):
    """The radius RenderEffect.createBlurEffect wants for a Gaussian of this
    standard deviation: Android turns a radius r into 0.57735 r + 0.5."""
    sigma = float(sigma)
    if sigma <= 0.5:
        return 0.0
    return (sigma - 0.5) / 0.57735


def tint_alpha(glass, given_alpha=None, fallback=False):
    """How strong the tint lies (0 .. 1).

    ``given_alpha`` is the alpha of the background colour the stylesheet
    gave, or None for none. A colour with an alpha of its own keeps it; an
    opaque one (the theme's surface, a card's default) would hide everything
    behind, so it lies at the kind's strength. ``fallback``: nothing behind
    can be blurred, and the tint is at least FALLBACK_TINT, so text on the
    glass stays readable."""
    if given_alpha is not None and float(given_alpha) < 0.999:
        alpha = float(given_alpha)
    else:
        alpha = glass.tint
    if fallback:
        alpha = max(alpha, FALLBACK_TINT)
    return max(0.0, min(1.0, alpha))


def rim_alpha_at(fraction, glass):
    """The rim's white at ``fraction`` (0 top-left .. 1 bottom-right)."""
    fraction = max(0.0, min(1.0, fraction))
    for (a, va), (b, vb) in zip(RIM_STOPS, RIM_STOPS[1:]):
        if a <= fraction <= b:
            local = 0.0 if b == a else (fraction - a) / (b - a)
            return glass.rim * (va + (vb - va) * local)
    return glass.rim * RIM_STOPS[-1][1]


# --- Motion -----------------------------------------------------------------
# The same numbers in ApkpyGlass (written into it by core/features/glass.py).

PRESS_GROW_DP = 8.0      # a glass that can be tapped grows by this along its longer side
PRESS_GROW_MAX = 1.1     # ... a small one by no more than a tenth
GLOW_ALPHA = 0.32        # the light under the finger, white, at its middle
GLOW_REACH_DP = 72.0     # how far it reaches
RIM_BOOST = 0.8          # the rim lit this much more, times its own, while held
DROP_LIFT = 1.18         # the bar's drop while a finger is on the bar
DROP_GLASS = 0.45        # how much of the drop's colour gives way to glass, lifted
DROP_STRETCH = 0.35      # wider by up to this, moving at full speed
DROP_SQUASH = 0.12       # and lower by up to this
DROP_SPEED_DP = 2400.0   # dp per second that count as full speed
DROP_RIM = 0.5           # the white on the drop's own rim
SPRING_DAMPING = 0.72    # under 1: it overshoots a little and settles
SPRING_PERIOD = 1.3      # its period, in screen moments (motion.duration("screen"))
APPEAR_CURVE = "emphasized_decelerate"
_STEP_S = 0.004          # the spring is stepped in pieces no longer than this


def press_scale(width_dp, height_dp):
    """How much a glass that can be tapped grows while it is held."""
    longer = max(float(width_dp), float(height_dp), 1.0)
    return min(PRESS_GROW_MAX, 1.0 + PRESS_GROW_DP / longer)


def spring_constants(preset=None):
    """(stiffness, damping) of the glass's spring, for a unit mass and time in
    seconds; None when the theme turns motion off."""
    from . import motion
    period_ms = motion.duration("screen", preset) * SPRING_PERIOD
    if period_ms <= 0:
        return None
    omega = 2.0 * math.pi / (period_ms / 1000.0)
    return omega * omega, 2.0 * SPRING_DAMPING * omega


def spring_step(x, v, target, seconds, constants):
    """(x, v) ``seconds`` later, pulled towards ``target``. Stepped in short
    pieces, so a slow frame moves it as far as two quick ones."""
    if constants is None:
        return float(target), 0.0
    stiffness, damping = constants
    x, v, left = float(x), float(v), max(0.0, float(seconds))
    while left > 1e-9:
        h = min(_STEP_S, left)
        v += (-stiffness * (x - target) - damping * v) * h
        x += v * h
        left -= h
    return x, v


def at_rest(x, v, target, unit=1.0):
    """Close enough to stop: within a five-hundredth of ``unit`` and nearly
    still (``unit`` is 1 for an amount, a pixel for a position)."""
    return abs(x - target) < 0.002 * unit and abs(v) < 0.05 * unit


def appear_ms(preset=None):
    """How long a glass takes to come in after show()."""
    from . import motion
    return motion.duration("screen", preset)


def appear_amount(elapsed_ms, total_ms):
    """How far in (0 .. 1) ``elapsed_ms`` after show()."""
    from . import easing
    if total_ms <= 0:
        return 1.0
    return easing.value(APPEAR_CURVE, max(0.0, min(1.0, float(elapsed_ms) / total_ms)))


def drop_size(width, height, speed, full_speed, lift):
    """The bar's drop: ``width`` x ``height`` at rest, wider and lower while
    it moves (``speed`` against ``full_speed``, same units), larger while a
    finger is on the bar (``lift`` 0 .. 1)."""
    moving = min(1.0, abs(float(speed)) / max(1e-6, float(full_speed)))
    grow = 1.0 + (DROP_LIFT - 1.0) * max(0.0, float(lift))
    return (width * grow * (1.0 + DROP_STRETCH * moving),
            height * grow * (1.0 - DROP_SQUASH * moving))


def glow_alpha(press):
    return GLOW_ALPHA * max(0.0, min(1.0, float(press)))
