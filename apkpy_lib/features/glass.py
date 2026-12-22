"""glass, in the Previewer: the picture of a glass surface, drawn with Pillow.

Tk cannot see through a widget, so the glass is a picture: what is behind
the box (a little wider, for the blur and the bent edge to reach), blurred
and saturated as the phone's RenderEffect does, its edge bent by
glass_rules.offset() -- the formula the phone's shader runs -- the tint, the
sheen and the rim's light over it, and the rounded corners cut out. The
widgets inside are given their piece of it, as under a gradient
(gradient_under.py).

What is behind comes from one of two places:

* a box in the column (``behind_in_flow``): its parent's surface -- the
  gradient or picture of the nearest container or screen that has one
  (gradient_under), or the parent's colour;
* a box over other content -- an absolute child, a screen's overlay, the
  floating bar (``behind_photographed``): the window photographed with the box
  lifted off it for an instant, again whenever what is under it scrolls.
"""

import math
import tkinter as tk

from .. import glass_rules as rules

_SAID = set()
_OFFSETS = {}
_OFFSETS_LIMIT = 24
_DIAGONALS = {}
_DIAGONALS_LIMIT = 24
_SUPERSAMPLE = 4


def _say_once(key, text):
    if key not in _SAID:
        _SAID.add(key)
        print("[ApkPy glass] " + text)


def _rgb(value, fallback=(255, 255, 255)):
    raw = str(value or "").strip().lstrip("#")
    try:
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        if len(raw) == 6:
            return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4))
        if len(raw) == 8:       # #AARRGGBB, the engine's resolved form
            return tuple(int(raw[i:i + 2], 16) for i in (2, 4, 6))
    except ValueError:
        pass
    return fallback


def _alpha(value):
    raw = str(value or "").strip().lstrip("#")
    if len(raw) == 8:
        try:
            return int(raw[0:2], 16) / 255.0
        except ValueError:
            return None
    return None


# --- The picture ---------------------------------------------------------------

def _shape_mask(width, height, radius):
    """An anti-aliased mask of the rounded box (L, 0..255)."""
    from PIL import Image, ImageDraw
    s = _SUPERSAMPLE
    big = Image.new("L", (width * s, height * s), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, width * s - 1, height * s - 1), radius=int(round(radius * s)), fill=255)
    return big.resize((width, height), Image.LANCZOS)


def _ring_mask(width, height, radius, inset, stroke):
    """An anti-aliased outline of the box, ``stroke`` wide, centred ``inset``
    in from the edge -- as Android strokes a rect inset by half its width."""
    from PIL import Image, ImageDraw
    s = _SUPERSAMPLE
    big = Image.new("L", (width * s, height * s), 0)
    half = stroke / 2.0
    box = [(inset - half) * s, (inset - half) * s,
           (width - inset + half) * s - 1, (height - inset + half) * s - 1]
    outer_r = max(0.0, radius - inset + half)
    ImageDraw.Draw(big).rounded_rectangle(box, radius=int(round(outer_r * s)), fill=255)
    inner = [box[0] + stroke * s, box[1] + stroke * s, box[2] - stroke * s, box[3] - stroke * s]
    if inner[2] > inner[0] and inner[3] > inner[1]:
        ImageDraw.Draw(big).rounded_rectangle(
            inner, radius=int(round(max(0.0, outer_r - stroke) * s)), fill=0)
    return big.resize((width, height), Image.LANCZOS)


def _diagonal(width, height, glass):
    """The rim's white along the diagonal, as Android's LinearGradient from
    the top-left corner to the bottom-right lays it: each point by its
    projection on that line."""
    key = (width, height, glass.rim)
    found = _DIAGONALS.get(key)
    if found is not None:
        return found
    from PIL import Image
    span = float(width * width + height * height) or 1.0
    table = [int(round(255 * rules.rim_alpha_at(i / 511.0, glass))) for i in range(512)]
    data = []
    for y in range(height):
        base = y * height
        data.extend(table[min(511, int((x * width + base) / span * 511))] for x in range(width))
    picture = Image.new("L", (width, height))
    picture.putdata(data)
    _DIAGONALS[key] = picture
    while len(_DIAGONALS) > _DIAGONALS_LIMIT:
        _DIAGONALS.pop(next(iter(_DIAGONALS)))
    return picture


def _offsets(width, height, radius, bezel, depth):
    """[(x, y, dx, dy)] for every pixel of the bent edge (cached by shape)."""
    key = (width, height, round(radius, 2), round(bezel, 2), round(depth, 2))
    found = _OFFSETS.get(key)
    if found is not None:
        return found
    ring = []
    reach = int(bezel) + 2
    for y in range(height):
        near_y = y < reach or y >= height - reach
        xs = range(width) if near_y else list(range(min(reach, width))) + \
            list(range(max(reach, width - reach), width))
        for x in xs:
            dx, dy = rules.offset(x + 0.5, y + 0.5, width, height, radius, bezel, depth)
            if dx or dy:
                ring.append((x, y, dx, dy))
    _OFFSETS[key] = ring
    while len(_OFFSETS) > _OFFSETS_LIMIT:
        _OFFSETS.pop(next(iter(_OFFSETS)))
    return ring


def _bend(source, out, margin, ring, dispersion):
    """Each pixel of the edge takes what is behind it ``offset`` away.

    ``out`` is the size of ``source`` (the box grown by ``margin``)."""
    src = source.load()
    dst = out.load()
    sw, sh = source.size
    clamp_x = lambda v: 0 if v < 0 else (sw - 1 if v >= sw else v)
    clamp_y = lambda v: 0 if v < 0 else (sh - 1 if v >= sh else v)
    for x, y, dx, dy in ring:
        cx, cy = x + margin + 0.5, y + margin + 0.5
        middle = src[clamp_x(int(cx + dx)), clamp_y(int(cy + dy))]
        if dispersion:
            red = src[clamp_x(int(cx + dx * (1 + dispersion))), clamp_y(int(cy + dy * (1 + dispersion)))][0]
            blue = src[clamp_x(int(cx + dx * (1 - dispersion))), clamp_y(int(cy + dy * (1 - dispersion)))][2]
            dst[x + margin, y + margin] = (red, middle[1], blue)
        else:
            dst[x + margin, y + margin] = middle[:3]


def render(behind, width, height, glass, radius, tint, scale=1.0, fallback=False,
           border=None, border_width=0.0):
    """The glass, an RGBA picture ``width`` x ``height`` with its corners cut.

    ``behind`` is what is under the box, grown by ``glass.margin(scale)`` on
    each side (RGB). ``tint`` is ``(r, g, b, alpha)``. ``fallback``: nothing
    behind could be seen, so the tint lies at the strength that keeps text
    readable (the phone on Android 11 and earlier does the same).
    """
    from PIL import Image, ImageChops, ImageFilter
    width, height = max(1, int(width)), max(1, int(height))
    margin = glass.margin(scale)
    r = rules.corner_radius(radius * scale, width, height)
    source = behind.convert("RGB")
    if source.size != (width + 2 * margin, height + 2 * margin):
        source = source.resize((width + 2 * margin, height + 2 * margin), Image.BILINEAR)
    if not fallback:
        # The phone's order: the edge bent first, then blurred and
        # saturated (ApkpyGlass.Backdrop.effect says why).
        bezel = rules.bezel_width(glass, radius * scale, width, height)
        if bezel > 0:
            bent = source.copy()
            _bend(source, bent, margin,
                  _offsets(width, height, r, bezel, glass.depth * scale), glass.dispersion)
            source = bent
        if glass.blur > 0:
            source = source.filter(ImageFilter.GaussianBlur(glass.blur * scale))
        if abs(glass.saturate - 1.0) > 1e-6:
            matrix = rules.saturation_matrix(glass.saturate)
            source = source.convert("RGB", tuple(v for row in matrix for v in row))
    picture = source.crop((margin, margin, margin + width, margin + height))
    picture = picture.convert("RGBA")

    rgb, alpha = tuple(tint[:3]), float(tint[3])
    alpha = rules.tint_alpha(glass, alpha, fallback)
    if alpha > 0:
        picture.alpha_composite(Image.new("RGBA", (width, height), rgb + (int(round(alpha * 255)),)))
    if glass.sheen > 0:
        reach = max(1, int(round(height * rules.SHEEN_REACH)))
        column = Image.new("L", (1, height), 0)
        column.putdata([int(round(255 * glass.sheen * max(0.0, 1.0 - y / float(reach))))
                        for y in range(height)])
        sheen = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        sheen.putalpha(column.resize((width, height)))
        picture.alpha_composite(sheen)
    if glass.rim > 0:
        stroke = max(1.0, rules.RIM_WIDTH * scale)
        ring = _ring_mask(width, height, r, stroke / 2.0, stroke)
        light = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        light.putalpha(ImageChops.multiply(ring, _diagonal(width, height, glass)))
        picture.alpha_composite(light)
    if border and border_width > 0:
        stroke = max(1.0, border_width * scale)
        ring = _ring_mask(width, height, r, stroke / 2.0, stroke)
        edge_alpha = _alpha(border)
        line = Image.new("RGBA", (width, height), _rgb(border) + (0,))
        line.putalpha(ring if edge_alpha is None else ring.point(lambda v: int(v * edge_alpha)))
        picture.alpha_composite(line)
    picture.putalpha(ImageChops.multiply(picture.getchannel("A"), _shape_mask(width, height, r)))
    return picture


def flatten(picture, base_rgb):
    """The picture over a plain colour, as RGB (what Tk widgets can show)."""
    from PIL import Image
    base = Image.new("RGBA", picture.size, tuple(base_rgb) + (255,))
    base.alpha_composite(picture)
    return base.convert("RGB")


# --- The tint -----------------------------------------------------------------

def tint_of(own_style, theme_tokens, glass):
    """``(r, g, b, alpha)``: the stylesheet's background colour, or the
    theme's surface, at the strength glass_rules.tint_alpha gives it."""
    from ..core import css_colors
    given = (own_style or {}).get("background-color") or (own_style or {}).get("backgroundcolor")
    colour = css_colors.named(str(given or (theme_tokens or {}).get("surface") or "#FFFFFF").strip())
    if str(colour).strip().lower() == "transparent":
        return (255, 255, 255, 0.0)
    alpha = None
    if given:
        alpha = _alpha(colour)
        if alpha is None:
            alpha = 1.0
    return _rgb(colour) + (rules.tint_alpha(glass, alpha),)


def surface_colour(tint, parent_rgb):
    """The plain colour the content sits on before the picture is painted
    under it: the tint over the parent's colour, as Tk can show it."""
    alpha = float(tint[3])
    mixed = tuple(int(round(p + (t - p) * alpha)) for p, t in zip(parent_rgb, tint[:3]))
    return "#%02x%02x%02x" % mixed


# --- What is behind -----------------------------------------------------------

def placed_host(widget):
    """The nearest widget above ``widget`` (itself included) that floats over
    other content -- a screen's overlay, the floating bar, a child a
    container placed by coordinates -- or None for a box in the column."""
    current = widget
    while current is not None:
        if current.__dict__.get("_apkpy_overlay"):
            return current
        try:
            manager = current.winfo_manager()
        except Exception:
            return None
        master = getattr(current, "master", None)
        if manager == "place" and master is not None and \
                master.__dict__.get("_apkpy_relayout") is not None and \
                not current.__dict__.get("_apkpy_see_skip"):
            return current
        current = master
    return None


def behind_in_flow(widget, width, height, margin, parent_rgb):
    """What a box in the column has under it: the nearest gradient or picture
    around it (gradient_under), or its parent's colour; grown by ``margin``."""
    from PIL import Image
    full_w, full_h = width + 2 * margin, height + 2 * margin
    tile = Image.new("RGB", (full_w, full_h), tuple(parent_rgb))
    panel = getattr(widget, "master", None)
    while panel is not None and panel.__dict__.get("_apkpy_gradient_under") is None:
        panel = getattr(panel, "master", None)
    if panel is None:
        return tile
    _content, picture_at, _surface = panel._apkpy_gradient_under
    try:
        found = picture_at()
    except Exception:
        found = None
    if found is None:
        return tile
    image, ox, oy = found
    try:
        left = widget.winfo_rootx() - panel.winfo_rootx() - ox - margin
        top = widget.winfo_rooty() - panel.winfo_rooty() - oy - margin
    except Exception:
        return tile
    return _crop_into(tile, image, left, top)


def _crop_into(tile, image, left, top):
    """``tile`` with the part of ``image`` it covers pasted in, the tile's
    corner at (left, top) of the image."""
    x1, y1 = max(left, 0), max(top, 0)
    x2, y2 = min(left + tile.width, image.width), min(top + tile.height, image.height)
    if x2 > x1 and y2 > y1:
        tile.paste(image.crop((x1, y1, x2, y2)).convert("RGB"), (x1 - left, y1 - top))
    return tile


_GRABBING = [False]


def photograph(host):
    """The window with ``host`` lifted off it for an instant (RGB), or None
    when this desktop cannot photograph its own window."""
    from . import motion_layer
    window = host.winfo_toplevel()
    try:
        info = host.place_info()
    except Exception:
        info = None
    if not info:
        return None
    _GRABBING[0] = True
    try:
        host.place_forget()
        _repaint(window)
        picture = motion_layer.grab_window(window)
    except Exception:
        picture = None
    finally:
        try:
            host.place_configure(info)
            window.update_idletasks()
        except Exception:
            pass
        _GRABBING[0] = False
    if picture is None:
        _say_once("grab", "This desktop does not let the Previewer photograph its own window, "
                          "so glass over other content is drawn as its tint here. "
                          "On the phone it shows what is behind it.")
        return None
    return picture.convert("RGB")


def _repaint(window):
    """Have what was under the lifted widget painted before the photograph.

    Tk paints in answer to an Expose, at idle, and Windows sends that paint
    only when nothing else is waiting: one update() was not always enough,
    and the photograph caught the window's own white where the bar had been.
    RedrawWindow asks for the paint now; the updates let Tk do it."""
    import sys
    import time
    window.update_idletasks()
    if sys.platform == "win32":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetAncestor(window.winfo_id(), 2)
            # RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW
            user32.RedrawWindow(hwnd, None, None, 0x0001 | 0x0004 | 0x0080 | 0x0100)
        except Exception:
            pass
    for _ in range(3):
        window.update()
        time.sleep(0.008)
    window.update_idletasks()


# --- On a panel ---------------------------------------------------------------

class Surface(object):
    """A glass box in the Previewer: the canvas that draws it and the frame
    its content sits in."""

    def __init__(self, canvas, content, glass, radius, tint, parent_bg, border=None,
                 border_width=0.0, press_mode=0):
        self.canvas = canvas
        self.content = content
        self.glass = glass
        self.radius = float(radius)
        self.tint = tint
        self.parent_bg = parent_bg
        self.border = border
        self.border_width = float(border_width)
        self.picture = None         # RGBA, the shape's size
        self.box = None             # where the shape lies on the canvas
        self._photo = None
        self._made_for = None
        self._window = None         # (picture, key) of the last photograph
        self._watching = False
        self._seen_scroll = None
        self._pending = None
        self._scrollers = None
        self._queued = None
        # Motion: held (a spring towards 1), where the light is, how far in
        # after show(), the bar's drop, the clock's track while it moves.
        self.press_mode = int(press_mode)
        self.press = 0.0
        self.press_v = 0.0
        self.pressed = False
        self.follow_finger = True
        self.glow_at = None
        self.appear = 1.0
        self._appear_ms = 0
        self._appear_began = None
        self.drop = None
        self._track = None
        self._last_ms = None
        self._behind_crop = None
        self._rims = {}
        canvas._apkpy_glass = self
        try:
            _listen(canvas.winfo_toplevel())
        except Exception:
            pass

    def scale(self):
        """Pixels per dp: the Previewer draws a dp as a pixel."""
        return 1.0

    def parent_rgb(self):
        try:
            return tuple(v >> 8 for v in self.canvas.winfo_rgb(self.parent_bg))
        except Exception:
            return (255, 255, 255)

    def draw(self, box):
        """Draw the glass in ``box`` (x1, y1, x2, y2) on the canvas."""
        from PIL import Image, ImageTk
        from . import gradient_under
        if _GRABBING[0]:
            # Another glass is photographing the window, and this one's
            # <Configure> came out of it: draw once that is done, or it is
            # never drawn at all (a floating button next to a glass bar).
            self._queue(box)
            return
        x1, y1, x2, y2 = (int(round(v)) for v in box)
        width, height = max(1, x2 - x1), max(1, y2 - y1)
        margin = self.glass.margin()
        host = placed_host(self.canvas)
        window = None
        if host is not None:
            window = self._window_picture(host)
            self._watch()
        if window is not None:
            top_window = self.canvas.winfo_toplevel()
            cx = self.canvas.winfo_rootx() - top_window.winfo_rootx()
            cy = self.canvas.winfo_rooty() - top_window.winfo_rooty()
            behind = _crop_into(Image.new("RGB", (width + 2 * margin, height + 2 * margin),
                                          self.parent_rgb()),
                                window, cx + x1 - margin, cy + y1 - margin)
            self._paint_around(host, window)
        else:
            behind = behind_in_flow(self.canvas, width, height, margin, self.parent_rgb())
        fallback = host is not None and window is None
        key = (x1, y1, width, height, fallback, behind.tobytes())
        if key != self._made_for or self.picture is None:
            self.picture = render(behind, width, height, self.glass, self.radius, self.tint,
                                  fallback=fallback, border=self.border,
                                  border_width=self.border_width)
            self._made_for = key
            self._behind_crop = behind.crop(
                (margin, margin, margin + width, margin + height)).convert("RGBA")
        self.box = (x1, y1, x2, y2)
        self._show()
        gradient_under.schedule(self.canvas)

    def _show(self):
        """The glass with what moves on it, on the canvas and under the
        content (``_flat``)."""
        from PIL import Image, ImageTk
        shown = self._compose()
        self._photo = ImageTk.PhotoImage(shown, master=self.canvas)
        # The glass over what is behind it, unblurred past the shape: a
        # widget inside that reaches out of the curve (a button in a round
        # one) shows what the phone shows there, its clip.
        under = (self._behind_crop.copy() if self._behind_crop is not None
                 else Image.new("RGBA", shown.size, self.parent_rgb() + (255,)))
        under.alpha_composite(shown)
        self._flat = under.convert("RGB")
        x1, y1 = self.box[0], self.box[1]
        self.canvas.delete("glass_shape")
        self.canvas.create_image(x1, y1, image=self._photo, anchor="nw", tags="glass_shape")
        self.canvas.tag_lower("glass_shape")

    def _rim_of(self, size):
        """The rim's light (L), as render() lays it."""
        from PIL import ImageChops
        found = self._rims.get(size)
        if found is None:
            width, height = size
            r = rules.corner_radius(self.radius, width, height)
            stroke = max(1.0, rules.RIM_WIDTH * self.scale())
            found = ImageChops.multiply(_ring_mask(width, height, r, stroke / 2.0, stroke),
                                        _diagonal(width, height, self.glass))
            self._rims = {size: found}
        return found

    def _compose(self):
        from PIL import Image, ImageChops
        picture = self.picture
        if self.appear < 0.999 and self._behind_crop is not None:
            # Coming in: from what is behind, unbent and untinted, to glass.
            plain = self._behind_crop.copy()
            plain.putalpha(picture.getchannel("A"))
            picture = Image.blend(plain, picture, max(0.0, min(1.0, self.appear)))
        if self.drop is not None:
            return self.drop.paint(picture)
        if self.press > 0.002 and self.glow_at is not None and self.press_mode != 2:
            picture = picture.copy()
            shape = picture.getchannel("A")
            reach = max(1, int(round(rules.GLOW_REACH_DP * self.scale())))
            amount = rules.glow_alpha(self.press) * self.appear
            mask = Image.new("L", picture.size, 0)
            mask.paste(_glow_disc(reach).point(lambda v: int(v * amount)),
                       (int(round(self.glow_at[0])) - reach, int(round(self.glow_at[1])) - reach))
            layer = Image.new("RGBA", picture.size, (255, 255, 255, 0))
            layer.putalpha(ImageChops.multiply(mask, shape))
            picture.alpha_composite(layer)
            boost = min(1.0, rules.RIM_BOOST * max(0.0, min(1.0, self.press))) * self.appear
            if boost > 0.004 and self.glass.rim > 0:
                layer = Image.new("RGBA", picture.size, (255, 255, 255, 0))
                layer.putalpha(self._rim_of(picture.size).point(lambda v: int(v * boost)))
                picture.alpha_composite(layer)
        return picture

    # --- Motion ---

    def hold(self, x_root, y_root, follow=True):
        self.pressed = True
        self.follow_finger = follow
        self._glow_to(x_root, y_root)
        self.kick()

    def follow(self, x_root, y_root):
        if self.pressed and self.follow_finger:
            self._glow_to(x_root, y_root)
            self.kick()

    def let_go(self):
        self.pressed = False
        self.kick()

    def _glow_to(self, x_root, y_root):
        if self.box is None:
            return
        try:
            self.glow_at = (x_root - self.canvas.winfo_rootx() - self.box[0],
                            y_root - self.canvas.winfo_rooty() - self.box[1])
        except Exception:
            pass

    def come_in(self, ms):
        self.appear = 0.0
        self._appear_ms = int(ms)
        self._appear_began = None
        self.kick()

    def kick(self):
        """Move on the Previewer's clock until everything rests."""
        from . import motion_layer
        if self._track is not None:
            return
        try:
            clock = motion_layer.clock_for(self.canvas.winfo_toplevel())
        except Exception:
            return
        track = motion_layer.Track({}, {}, 0)
        track.sampler = self._frame
        track.done = self._stopped
        self._last_ms = None
        self._track = track
        clock.add(track)

    def _stopped(self):
        self._track = None

    def _frame(self, elapsed_ms):
        if not _exists(self.canvas) or self.picture is None or self.box is None:
            self.appear = 1.0
            return {}, True
        seconds = 0.016 if self._last_ms is None else (elapsed_ms - self._last_ms) / 1000.0
        seconds = max(0.0, min(0.064, seconds))
        self._last_ms = elapsed_ms
        constants = rules.spring_constants(_preset())
        moving = False
        if self.drop is not None:
            moving = self.drop.step(seconds, constants)
        else:
            target = 1.0 if self.pressed else 0.0
            self.press, self.press_v = rules.spring_step(self.press, self.press_v, target,
                                                         seconds, constants)
            if rules.at_rest(self.press, self.press_v, target):
                self.press, self.press_v = target, 0.0
            else:
                moving = True
        if self.appear < 1.0:
            if self._appear_began is None:
                self._appear_began = elapsed_ms
            run = elapsed_ms - self._appear_began
            if constants is None or run >= self._appear_ms:
                self.appear = 1.0
            else:
                self.appear = rules.appear_amount(run, self._appear_ms)
                moving = True
        try:
            from . import gradient_under
            self._show()
            gradient_under.paint(self.canvas, moving=True)
        except Exception:
            pass
        return {}, not moving

    def _queue(self, box):
        if self.__dict__.get("_queued"):
            self._queued = box
            return
        self._queued = box

        def later():
            pending, self._queued = self._queued, None
            if pending is not None and _exists(self.canvas):
                try:
                    self.draw(pending)
                except Exception:
                    pass

        try:
            self.canvas.after(_REDRAW_MS, later)
        except Exception:
            self._queued = None

    def picture_at(self):
        """(RGB picture, x, y) for gradient_under: the glass over the parent's
        colour, where it lies on the canvas."""
        if self.picture is None or self.box is None:
            return None
        flat = self.__dict__.get("_flat")
        if flat is None:
            flat = flatten(self.picture, self.parent_rgb())
        return flat, self.box[0], self.box[1]

    def redraw(self):
        if self.box is not None:
            try:
                self.draw(self.box)
            except Exception:
                pass

    def _window_picture(self, host):
        """The window without ``host``, photographed again only when the
        glass has moved or what is under it has scrolled."""
        try:
            key = (host.winfo_rootx(), host.winfo_rooty(), host.winfo_width(),
                   host.winfo_height(), self._scroll_position())
        except Exception:
            return None
        if not host.winfo_ismapped():
            return None
        if self._window is not None and self._window[1] == key:
            return self._window[0]
        picture = photograph(host)
        self._window = (picture, key) if picture is not None else None
        if not self.__dict__.get("_settled"):
            # The first photograph comes while the window is still painting
            # itself for the first time: once more when it has settled.
            self._settled = True
            try:
                self.canvas.after(_SETTLE_MS, self._again)
            except Exception:
                pass
        return picture

    def _again(self):
        if _exists(self.canvas):
            self._window = None
            self.redraw()

    def _paint_around(self, host, window):
        """What is behind shows around the shape too: under the canvas's
        corners and the frames up to ``host`` (the margin round a floating
        bar), unblurred, as the phone shows it."""
        from .. import ui
        top_window = self.canvas.winfo_toplevel()
        widget = self.canvas
        while widget is not None:
            try:
                left = widget.winfo_rootx() - top_window.winfo_rootx()
                top = widget.winfo_rooty() - top_window.winfo_rooty()
                w, h = widget.winfo_width(), widget.winfo_height()
            except Exception:
                return
            if w > 1 and h > 1:
                from PIL import Image
                tile = _crop_into(Image.new("RGB", (w, h), self.parent_rgb()), window, left, top)
                try:
                    widget._apkpy_under_painted = self
                    ui._see_paint(widget, tile)
                except Exception:
                    pass
            if widget is host:
                return
            widget = getattr(widget, "master", None)

    def _scroll_position(self):
        """Where every scrolled canvas in the window is: a change means what
        is under a floating glass has moved."""
        scrollers = self._scrollers
        if scrollers is None or not all(_exists(c) for c in scrollers):
            scrollers = self._scrollers = _find_scrollers(self.canvas.winfo_toplevel())
        found = []
        for canvas in scrollers:
            try:
                found.append((round(canvas.canvasy(0)), round(canvas.canvasx(0))))
            except Exception:
                pass
        return tuple(found)

    def _watch(self):
        """Draw again once what is under the box has scrolled and stopped."""
        if self._watching:
            return
        self._watching = True
        self._seen_scroll = self._scroll_position()

        def tick():
            if not _exists(self.canvas):
                return
            now = self._scroll_position()
            if now != self._seen_scroll:
                if self._pending == now:
                    # Still for one look: photograph it.
                    self._seen_scroll = now
                    self._pending = None
                    self.redraw()
                else:
                    self._pending = now
            try:
                self.canvas.after(_WATCH_MS, tick)
            except Exception:
                pass

        try:
            self.canvas.after(_WATCH_MS, tick)
        except Exception:
            self._watching = False


_WATCH_MS = 140
_REDRAW_MS = 60
_SETTLE_MS = 700


def _exists(widget):
    try:
        return bool(widget.winfo_exists())
    except Exception:
        return False


def _find_scrollers(window):
    found = []
    pending = [window]
    while pending:
        current = pending.pop()
        try:
            pending.extend(current.winfo_children())
        except Exception:
            continue
        if isinstance(current, tk.Canvas):
            try:
                if str(current.cget("yscrollcommand") or current.cget("xscrollcommand")) or \
                        current.cget("scrollregion"):
                    found.append(current)
            except Exception:
                pass
    return found


# --- Motion ---------------------------------------------------------------------
# glass_rules' last part, as ApkpyGlass does it: the light under a finger,
# the rim lit more while held, coming in after show(), and the bar's drop.
# The swell of a glass that is held is the phone's: here the light shows it.

# Where the bar's drop was when a tab was chosen (a fraction of the bar's
# width) and how many times that has happened: the next screen's bar, built
# anew, starts its drop from there -- each tab is its own Activity on the phone.
_BAR = {"x": None, "serial": 0}
_GLOWS = {}


def _preset():
    import sys
    ui = sys.modules.get("apkpy_lib.ui")
    try:
        return ui._motion_preset() if ui is not None else None
    except Exception:
        return None


def _glow_disc(reach):
    """White falling off from the middle to nothing at ``reach`` (L)."""
    found = _GLOWS.get(reach)
    if found is not None:
        return found
    from PIL import Image
    size = 2 * reach + 1
    data = []
    for y in range(size):
        dy = y - reach
        for x in range(size):
            d = math.sqrt((x - reach) ** 2 + dy * dy) / float(reach or 1)
            data.append(int(round(255 * max(0.0, 1.0 - d))))
    disc = Image.new("L", (size, size))
    disc.putdata(data)
    _GLOWS[reach] = disc
    while len(_GLOWS) > 8:
        _GLOWS.pop(next(iter(_GLOWS)))
    return disc


class _Rim(object):
    rim = 0.0

    def __init__(self, rim):
        self.rim = rim


class Drop(object):
    """A glass bottom bar's chosen tab, a drop of glass (glass_rules.drop_size)
    drawn into the bar's picture, under the items."""

    def __init__(self, surface, items, index, colour):
        self.surface = surface
        self.items = list(items)        # the widgets the pill sits on, one per tab
        self.index = int(index)
        self.colour = tuple(colour)     # (r, g, b, alpha 0..1)
        self.x = None
        self.v = 0.0
        self.lift = 0.0
        self.lift_v = 0.0
        self.lift_target = 0.0
        self.held = None
        self.dragging = False
        self.finger = None
        self.touch = None
        self.seen = None
        self._wait = 0
        self._moved = None
        surface.drop = self
        # The tabs settle after the glass is drawn (their words are measured
        # late): the drop goes where they end up.
        seen = set()
        for widget in self.items:
            for one in (widget, getattr(widget, "master", None)):
                if one is not None and str(one) not in seen:
                    seen.add(str(one))
                    try:
                        one.bind("<Configure>", self._tabs_moved, add="+")
                    except Exception:
                        pass

    def _tabs_moved(self, _event=None):
        if self._moved is not None:
            return
        try:
            self._moved = self.surface.canvas.after_idle(self._redraw_now)
        except Exception:
            self._moved = None

    def _redraw_now(self):
        self._moved = None
        self.surface.redraw()

    def boxes(self):
        """Each tab's pill (x1, y1, x2, y2) in the bar picture's coordinates."""
        canvas = self.surface.canvas
        ox = canvas.winfo_rootx() + (self.surface.box[0] if self.surface.box else 0)
        oy = canvas.winfo_rooty() + (self.surface.box[1] if self.surface.box else 0)
        found = []
        for widget in self.items:
            try:
                x, y = widget.winfo_rootx() - ox, widget.winfo_rooty() - oy
                found.append((x, y, x + widget.winfo_width(), y + widget.winfo_height()))
            except Exception:
                found.append(None)
        return found

    def target(self, boxes):
        centres = [(b[0] + b[2]) / 2.0 for b in boxes if b]
        if not centres:
            return None
        if self.dragging and self.finger is not None:
            return max(min(centres), min(max(centres), self.finger))
        chosen = self.held if self.held is not None else self.index
        box = boxes[chosen] if 0 <= chosen < len(boxes) else None
        return (box[0] + box[2]) / 2.0 if box else None

    def paint(self, picture):
        from PIL import Image, ImageChops, ImageDraw
        boxes = self.boxes()
        if not (0 <= self.index < len(boxes)) or boxes[self.index] is None:
            return picture
        target = self.target(boxes)
        try:
            laid = all(w.winfo_ismapped() for w in self.items)
        except Exception:
            laid = False
        if not laid:
            # Before Tk has laid the tabs out every one of them is at 0:
            # draw the drop once they are.
            self._wait += 1
            if self._wait < 40:
                try:
                    self.surface.canvas.after(25, self.surface.redraw)
                except Exception:
                    pass
            return picture
        if self.x is None:
            # Handed on once: a bar built again later for the same screen
            # (a state change) starts where its tab is.
            follow = _BAR["x"] is not None and _BAR.get("used") != _BAR["serial"]
            self.x = _BAR["x"] * picture.width if follow else target
            self.v = 0.0
            self.seen = _BAR["used"] = _BAR["serial"]
            if target is not None and abs(self.x - target) > 0.5:
                self.surface.kick()
        elif (self.surface._track is None and self.held is None and target is not None):
            # At rest it sits on its tab, wherever the window put the tab.
            self.x, self.v = target, 0.0
        x1, y1, x2, y2 = boxes[self.index]
        scale = self.surface.scale()
        width, height = rules.drop_size(x2 - x1, y2 - y1, self.v,
                                        rules.DROP_SPEED_DP * scale, self.lift)
        cy = (y1 + y2) / 2.0
        left, top = self.x - width / 2.0, cy - height / 2.0
        s = _SUPERSAMPLE
        pw, ph = max(1, int(math.ceil(width)) + 2), max(1, int(math.ceil(height)) + 2)
        fx, fy = left - int(math.floor(left)) + 1, top - int(math.floor(top)) + 1
        big = Image.new("L", (pw * s, ph * s), 0)
        ImageDraw.Draw(big).rounded_rectangle(
            ((fx - 1) * s, (fy - 1) * s, (fx - 1 + width) * s - 1, (fy - 1 + height) * s - 1),
            radius=int(round(height / 2.0 * s)), fill=255)
        shape = big.resize((pw, ph), Image.LANCZOS)
        strength = self.colour[3] * (1.0 - rules.DROP_GLASS * max(0.0, min(1.0, self.lift)))
        strength *= self.surface.appear
        patch = Image.new("RGBA", (pw, ph), self.colour[:3] + (0,))
        patch.putalpha(shape.point(lambda v: int(v * strength)))
        white = rules.DROP_RIM * (0.6 + 0.4 * max(0.0, min(1.0, self.lift))) * self.surface.appear
        stroke = max(1.0, rules.RIM_WIDTH * scale)
        ring = _ring_mask(pw, ph, height / 2.0, stroke / 2.0 + 1, stroke)
        light = Image.new("RGBA", (pw, ph), (255, 255, 255, 0))
        light.putalpha(ImageChops.multiply(ring, _diagonal(pw, ph, _Rim(white))))
        patch.alpha_composite(light)
        out = picture.copy()
        layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
        layer.paste(patch, (int(math.floor(left)) - 1, int(math.floor(top)) - 1))
        out.alpha_composite(layer)
        out.putalpha(ImageChops.multiply(out.getchannel("A"), picture.getchannel("A")))
        return out

    def step(self, seconds, constants):
        """Move on; True while it still moves."""
        boxes = self.boxes()
        target = self.target(boxes)
        if target is None or self.x is None:
            return False
        if self.seen != _BAR["serial"]:
            # Another bar moved the drop since this one last looked.
            if _BAR["x"] is not None and self.surface.picture is not None:
                self.x = _BAR["x"] * self.surface.picture.width
                self.v = 0.0
            self.seen = _BAR["serial"]
        self.x, self.v = rules.spring_step(self.x, self.v, target, seconds, constants)
        moving = not rules.at_rest(self.x, self.v, target, 125.0)
        if not moving:
            self.x, self.v = target, 0.0
        self.lift, self.lift_v = rules.spring_step(self.lift, self.lift_v, self.lift_target,
                                                   seconds, constants)
        if rules.at_rest(self.lift, self.lift_v, self.lift_target):
            self.lift, self.lift_v = self.lift_target, 0.0
        else:
            moving = True
        return moving

    # A finger (the mouse) on the bar.

    def _local(self, x_root):
        canvas = self.surface.canvas
        return x_root - canvas.winfo_rootx() - (self.surface.box[0] if self.surface.box else 0)

    def down(self, index, x_root):
        self.held = index
        self.touch = self.finger = self._local(x_root)
        self.dragging = False
        self.lift_target = 1.0
        self.surface.kick()

    def move(self, x_root):
        self.finger = self._local(x_root)
        if self.touch is not None and abs(self.finger - self.touch) > 8 * self.surface.scale():
            self.dragging = True
        self.surface.kick()

    def up(self, x_root):
        """The tab under the pointer, where the drop is handed on from."""
        x = self._local(x_root)
        centres = [((b[0] + b[2]) / 2.0) if b else None for b in self.boxes()]
        under = min((i for i, c in enumerate(centres) if c is not None),
                    key=lambda i: abs(centres[i] - x), default=self.index)
        chosen = under if self.dragging else (self.held if self.held is not None else under)
        self.held = None
        self.dragging = False
        self.lift_target = 0.0
        if self.x is not None and self.surface.picture is not None:
            _BAR["x"] = self.x / float(self.surface.picture.width)
            _BAR["serial"] += 1
            self.seen = _BAR["serial"]
        self.surface.kick()
        return chosen


def appear_in(widget, ms=None):
    """show() after hide(): every glass in ``widget`` comes in."""
    if ms is None:
        ms = rules.appear_ms(_preset())
    if not ms:
        return
    found = []
    current = widget
    for _ in range(3):
        if current is None:
            break
        if current.__dict__.get("_apkpy_glass") is not None:
            found.append(current._apkpy_glass)
        current = getattr(current, "master", None)
    pending = [widget] if widget is not None else []
    while pending:
        current = pending.pop()
        surface = current.__dict__.get("_apkpy_glass")
        if surface is not None and surface not in found:
            found.append(surface)
        try:
            pending.extend(current.winfo_children())
        except Exception:
            pass
    for surface in found:
        if isinstance(surface, Surface):
            surface.come_in(ms)


def _surface_of(widget):
    current = widget
    while current is not None:
        surface = current.__dict__.get("_apkpy_glass")
        if isinstance(surface, Surface):
            return surface
        current = getattr(current, "master", None)
    return None


def _taps(widget):
    try:
        if str(widget.cget("command")):
            return True
    except Exception:
        pass
    try:
        sequences = widget.bind()
    except Exception:
        return False
    return any(("Button-1" in s or "ButtonPress-1" in s or "ButtonRelease-1" in s)
               for s in sequences)


_HELD = {"surface": None}


def _on_press(event):
    surface = _surface_of(event.widget)
    if surface is None or surface.drop is not None or surface.press_mode == 2:
        return
    # Held where it can be tapped: the glass itself (the light follows the
    # finger), or a button in it (the light is where the button is).
    host = (surface.canvas, surface.content)
    widget, tapped = event.widget, None
    while widget is not None and widget is not surface.canvas:
        if _taps(widget):
            tapped = widget
        widget = getattr(widget, "master", None)
    if any(_taps(w) for w in host) or tapped in host:
        surface.hold(event.x_root, event.y_root, follow=True)
    elif tapped is not None:
        try:
            x = tapped.winfo_rootx() + tapped.winfo_width() / 2.0
            y = tapped.winfo_rooty() + tapped.winfo_height() / 2.0
        except Exception:
            return
        surface.hold(x, y, follow=False)
    else:
        return
    _HELD["surface"] = surface


def _on_motion(event):
    surface = _HELD["surface"]
    if surface is not None:
        surface.follow(event.x_root, event.y_root)


def _on_release(_event):
    surface, _HELD["surface"] = _HELD["surface"], None
    if surface is not None:
        surface.let_go()


def _listen(window):
    # bind_all is the whole Tk's, so once per Tk, not per window.
    root = window._root()
    if root.__dict__.get("_apkpy_glass_hands"):
        return
    root._apkpy_glass_hands = True
    try:
        window.bind_all("<ButtonPress-1>", _on_press, add="+")
        window.bind_all("<B1-Motion>", _on_motion, add="+")
        window.bind_all("<ButtonRelease-1>", _on_release, add="+")
    except Exception:
        pass
