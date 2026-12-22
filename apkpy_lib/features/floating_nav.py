"""The floating bottom bar, in the Previewer (theme.nav_look says when).

A rounded card held ``margin`` off the screen's edges, over the screen's own
colour, with the items in a frame inset enough to clear the corners. On the
phone the content runs on under the card; Tk cannot show through a frame, so
here the strip around the card is painted the screen's colour, which is what
a phone shows once the page has scrolled to its end.

A glass bar (``bottom_nav { glass: liquid; }``) is placed over the content
instead, as the phone has it, and draws what is under it (features/glass.py).
"""

import math
import tkinter as tk

from ..core import css_colors
from ..theme import NAV_BAR_DP


def plain(colour, behind):
    seen = str(css_colors.over(css_colors.named(str(colour or "").strip()), behind) or behind)
    return seen if seen.startswith("#") and len(seen) in (4, 7) else behind


def build(ui, root, look, behind):
    """``(outer, inner, bar_colour)``: pack ``outer``; put the items in ``inner``."""
    margin = int(round(look["margin"]))
    radius = int(round(look["radius"]))
    bar = plain(look["bar"], behind)
    outer = tk.Frame(root, bg=behind, height=NAV_BAR_DP + margin)
    outer.pack(fill="x", side="bottom")
    outer.pack_propagate(False)
    canvas = tk.Canvas(outer, bg=behind, highlightthickness=0, bd=0, height=NAV_BAR_DP)
    canvas.pack(fill="x", padx=margin, pady=(0, margin))
    inner = tk.Frame(canvas, bg=bar)
    window = canvas.create_window(0, 0, window=inner, anchor="nw")
    top = 4
    side = 1
    if radius > top:
        side = int(math.ceil(radius - math.sqrt(max(0, radius * radius - (radius - top) ** 2))))
    border = plain(look["border"], bar) if look.get("border") else ""

    def draw(_event=None):
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 4 or height < 4:
            return
        canvas.delete("nav_shape")
        ui._create_rounded_rect(canvas, 0, 0, width - 1, height - 1, min(radius, height // 2),
                                fill=bar, outline=border or bar,
                                width=max(1, int(round(look.get("border_width") or 1))),
                                tags="nav_shape")
        canvas.tag_lower("nav_shape")
        canvas.coords(window, side, top)
        canvas.itemconfigure(window, width=max(1, width - 2 * side),
                             height=max(1, height - 2 * top))

    canvas.bind("<Configure>", draw)
    return outer, inner, bar


def build_glass(ui, area, look, behind, theme_tokens):
    """``(outer, inner, bar_colour, clear)`` for a glass bar placed over the
    bottom of ``area``; ``clear`` is the room the content needs at its end
    to come out from under it."""
    from . import glass as glass_feature
    margin = int(round(look["margin"]))
    radius = int(round(look["radius"]))
    glass = look["glass"]
    own = {"background-color": look["bar"]}
    tint = glass_feature.tint_of(own, theme_tokens, glass)
    try:
        behind_rgb = tuple(v >> 8 for v in area.winfo_rgb(behind))
    except Exception:
        behind_rgb = (255, 255, 255)
    bar = glass_feature.surface_colour(tint, behind_rgb)
    clear = NAV_BAR_DP + 2 * margin
    outer = tk.Frame(area, bg=behind, height=NAV_BAR_DP + margin)
    outer._apkpy_overlay = True
    outer.place(relx=0, rely=1.0, anchor="sw", relwidth=1.0, height=NAV_BAR_DP + margin)
    outer.lift()
    canvas = tk.Canvas(outer, bg=behind, highlightthickness=0, bd=0, height=NAV_BAR_DP)
    canvas.pack(fill="x", padx=margin, pady=(0, margin))
    inner = tk.Frame(canvas, bg=bar)
    window = canvas.create_window(0, 0, window=inner, anchor="nw")
    top = 4
    side = 1
    if radius > top:
        side = int(math.ceil(radius - math.sqrt(max(0, radius * radius - (radius - top) ** 2))))
    border = look.get("border") if look.get("border") else None
    surface = glass_feature.Surface(canvas, inner, glass, min(radius, NAV_BAR_DP // 2), tint,
                                    behind, border=border,
                                    border_width=float(look.get("border_width") or 0))

    def draw(_event=None):
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 4 or height < 4:
            return
        surface.draw((0, 0, width, height))
        canvas.coords(window, side, top)
        canvas.itemconfigure(window, width=max(1, width - 2 * side),
                             height=max(1, height - 2 * top))

    canvas.bind("<Configure>", draw)
    from . import gradient_under
    gradient_under.install(canvas, inner, surface.picture_at, bar)
    outer._apkpy_glass = surface
    return outer, inner, bar, clear


def pill_rgba(colour):
    """``(r, g, b, alpha 0..1)`` of the indicator's colour, for the glass
    bar's drop (which keeps an alpha the bar's own colour would lose)."""
    from .glass import _rgb, _alpha
    named = css_colors.named(str(colour or "").strip())
    rgb = _rgb(named) or (232, 222, 248)
    alpha = _alpha(named)
    return tuple(rgb) + (1.0 if alpha is None else alpha,)
