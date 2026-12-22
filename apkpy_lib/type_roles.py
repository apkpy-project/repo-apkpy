"""Material 3's fifteen text styles.

    label("Hello", variant="display_large")
    title { font-size: var(--title-lg); }

The sizes and the tracking are the ones in Material's own TextAppearance styles.
A Theme(font_size=) moves them all together, as it moves the rest of the ramp.
"""

#: role: (size, line height, tracking in em, weight)
ROLES = {
    "display_large": (57, 64, -0.00438596, "400"),
    "display_medium": (45, 52, 0, "400"),
    "display_small": (36, 44, 0, "400"),
    "headline_large": (32, 40, 0, "400"),
    "headline_medium": (28, 36, 0, "400"),
    "headline_small": (24, 32, 0, "400"),
    "title_large": (22, 28, 0, "400"),
    "title_medium": (16, 24, 0.009375, "500"),
    "title_small": (14, 20, 0.00714286, "500"),
    "body_large": (16, 24, 0.03125, "400"),
    "body_medium": (14, 20, 0.01785714, "400"),
    "body_small": (12, 16, 0.03333333, "400"),
    "label_large": (14, 20, 0.00714286, "500"),
    "label_medium": (12, 16, 0.04166667, "500"),
    "label_small": (11, 16, 0.04545455, "500"),
}

_SHORT = {"large": "lg", "medium": "md", "small": "sm"}

#: The base size Material's numbers are written against.
BASE = 14.0

#: The system's own typefaces for the weights between regular and bold.
SYSTEM_WEIGHTS = {
    "100": "sans-serif-thin",
    "200": "sans-serif-thin",
    "300": "sans-serif-light",
    "500": "sans-serif-medium",
    "600": "sans-serif-medium",
}


def token_name(role):
    """``title_large`` is ``--title-lg`` in a stylesheet."""
    kind, size = role.split("_")
    return "%s-%s" % (kind, _SHORT[size])


TOKEN_NAMES = tuple(token_name(role) for role in ROLES)


def _scaled(number, base):
    return int(round(number * float(base or BASE) / BASE))


def tokens(base=BASE):
    """``{"title-lg": "22px", ...}`` for a Theme whose body is ``base``."""
    return {token_name(role): "%dpx" % _scaled(values[0], base)
            for role, values in ROLES.items()}


def style(role, base=BASE):
    """The declarations of one role."""
    size, line, tracking, weight = ROLES[role]
    return {
        "font-size": "%dpx" % _scaled(size, base),
        "line-height": "%dpx" % _scaled(line, base),
        "letter-spacing": "%.8gem" % tracking,
        "font-weight": weight,
    }


def system_family(weight):
    """The system typeface for a weight, or None when none is needed."""
    return SYSTEM_WEIGHTS.get(str(weight or "").strip().lower())
