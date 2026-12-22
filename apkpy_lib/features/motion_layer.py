# -*- coding: utf-8 -*-
"""Motion in the Previewer: one clock, and a component moved by its picture.

Tk cannot move, scale, rotate or fade a widget the way a phone does: a packed
widget stays where pack put it and has no alpha. So a component that moves is
photographed (its own pixels, from the Previewer's window), the picture is
laid over it on a canvas, and each frame draws the picture where the phone
would draw the view -- moved, scaled, turned and faded by Pillow. When the
movement ends somewhere other than where the component sits (x=40 stays 40 to
the right), the picture stays, and a tap on it is handed to the component.

Every animation runs on one clock (`Clock`): an `after()` about every 16 ms,
measured by `time.perf_counter`, so a frame Tk drops costs smoothness and not
time -- the movement still lasts what the phone's lasts. The curves are
apkpy_lib/easing.py's, solved as ApkpyEase.java solves them.

Where the window cannot be photographed (no BitBlt and no ImageGrab, as on a
Wayland desktop), the component's colours still fade, and the rest jumps to
where it ends; that is said once.
"""

import sys
import time

from .. import easing

__all__ = ["Clock", "clock_for", "Track", "grab_window", "grab_widget", "frame_of",
           "piece_of", "Scene", "scene_for", "PROPERTIES"]

# What a component can be told to move to, and where it starts.
PROPERTIES = {
    "opacity": 1.0,
    "x": 0.0,
    "y": 0.0,
    "scale": 1.0,
    "rotate": 0.0,
}

_FRAME_MS = 16
_SAID = set()


def _say_once(key, text):
    if key not in _SAID:
        _SAID.add(key)
        print("[ApkPy motion] " + text)


class Track:
    """One movement: from where it is to where it is told, over `ms`.

    `apply(values)` is called each frame with {property: value}; `done()` once
    at the end (not when stopped). `loop` repeats it; `reverse` makes every
    second pass go back, as Android's REVERSE repeat mode does. `reverse`
    without `loop` goes there and comes back once (a repeat count of 1).
    """

    def __init__(self, start, end, ms, curve=None, delay=0, loop=False,
                 reverse=False, apply=None, done=None):
        self.start = dict(start)
        self.end = dict(end)
        self.ms = max(0, int(ms))
        self.delay = max(0, int(delay))
        self.curve = easing.spec(curve or easing.DEFAULT)
        self.loop = bool(loop)
        self.reverse = bool(reverse)
        self.apply = apply
        self.done = done
        self.began = None
        self.finished = False

    def values_at(self, elapsed_ms):
        """({property: value} at `elapsed_ms` after it began, whether it is over)."""
        if getattr(self, "sampler", None) is not None:
            return self.sampler(elapsed_ms)
        if elapsed_ms < self.delay:
            return dict(self.start), False
        run = elapsed_ms - self.delay
        if self.ms <= 0:
            return dict(self.end), True
        passes = run / float(self.ms)
        if not self.loop and passes >= (2.0 if self.reverse else 1.0):
            # Over: where it was told, or back where it began.
            fraction, backwards, over = 1.0, self.reverse, True
        else:
            whole = int(passes)
            fraction = passes - whole
            backwards = self.reverse and whole % 2 == 1
            over = False
        eased = easing.value(self.curve, 1.0 - fraction if backwards else fraction)
        values = {}
        for name, to in self.end.items():
            origin = self.start.get(name, PROPERTIES.get(name, 0.0))
            values[name] = origin + (to - origin) * eased
        return values, over


class Clock:
    """The one `after()` loop of a Tk root that every movement shares."""

    def __init__(self, root, now=None):
        self.root = root
        self.now = now or time.perf_counter
        self.tracks = []
        self._job = None
        # A window closed mid-movement: its after() would fire into a Tcl
        # command that is gone ("invalid command name ..._tick").
        try:
            root.bind("<Destroy>", self._closed, add="+")
        except Exception:
            pass

    def _closed(self, event):
        if event.widget is not self.root:
            return
        self.tracks = []
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def add(self, track):
        track.began = self.now()
        self.tracks.append(track)
        if self._job is None:
            self._tick()
        return track

    def stop(self, track):
        if track in self.tracks:
            self.tracks.remove(track)

    def _tick(self):
        self._job = None
        now = self.now()
        for track in list(self.tracks):
            elapsed = (now - track.began) * 1000.0
            values, over = track.values_at(elapsed)
            try:
                if track.apply:
                    track.apply(values)
            except Exception:
                over = True
            if over:
                if track in self.tracks:
                    self.tracks.remove(track)
                track.finished = True
                if track.done:
                    try:
                        track.done()
                    except Exception:
                        pass
        if self.tracks and self._job is None:
            # The next frame is due 16 ms after this one began, not after its
            # drawing ended: four charts redrawing cost ~20 ms, and waiting a
            # full frame on top of that halved the rate.
            spent = (self.now() - now) * 1000.0
            try:
                self._job = self.root.after(max(1, int(_FRAME_MS - spent)), self._tick)
            except Exception:
                self.tracks = []


def clock_for(root):
    clock = getattr(root, "_apkpy_motion_clock", None)
    if clock is None:
        clock = Clock(root)
        try:
            root._apkpy_motion_clock = clock
        except Exception:
            pass
    return clock


# --- Photographing a component ----------------------------------------------

def _grab_printwindow(window):
    """The window drawn into a bitmap by Windows itself (PrintWindow).

    Only this window's pixels, never what another program draws over it
    (memory: an overlay of another app once came out in a screen grab), and
    it works while the window is invisible on screen.
    """
    import ctypes
    from ctypes import wintypes
    from PIL import Image

    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

    class _Header(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    hwnd = window.winfo_id()
    width, height = window.winfo_width(), window.winfo_height()
    if width < 1 or height < 1:
        return None
    dc = user32.GetDC(hwnd)
    memory = gdi32.CreateCompatibleDC(dc)
    bitmap = gdi32.CreateCompatibleBitmap(dc, width, height)
    old = gdi32.SelectObject(memory, bitmap)
    try:
        # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        if not user32.PrintWindow(hwnd, memory, 3):
            return None
        header = _Header()
        header.biSize = ctypes.sizeof(_Header)
        header.biWidth, header.biHeight = width, -height
        header.biPlanes, header.biBitCount = 1, 32
        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(header), 0)
        return Image.frombuffer("RGB", (width, height), buffer, "raw", "BGRX", 0, 1).convert("RGBA")
    finally:
        gdi32.SelectObject(memory, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(hwnd, dc)


def _grab_windows(window):
    """A Tk window's pixels from its own surface (BitBlt), on Windows."""
    import ctypes
    from ctypes import wintypes
    from PIL import Image

    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

    class _Header(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    hwnd = window.winfo_id()
    width, height = window.winfo_width(), window.winfo_height()
    if width < 1 or height < 1:
        return None
    dc = user32.GetDC(hwnd)
    memory = gdi32.CreateCompatibleDC(dc)
    bitmap = gdi32.CreateCompatibleBitmap(dc, width, height)
    old = gdi32.SelectObject(memory, bitmap)
    try:
        if not gdi32.BitBlt(memory, 0, 0, width, height, dc, 0, 0, 0x00CC0020):
            return None
        header = _Header()
        header.biSize = ctypes.sizeof(_Header)
        header.biWidth, header.biHeight = width, -height
        header.biPlanes, header.biBitCount = 1, 32
        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(header), 0)
        return Image.frombuffer("RGB", (width, height), buffer, "raw", "BGRX", 0, 1).convert("RGBA")
    finally:
        gdi32.SelectObject(memory, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(hwnd, dc)


def _grab_screen(window):
    from PIL import ImageGrab
    x, y = window.winfo_rootx(), window.winfo_rooty()
    width, height = window.winfo_width(), window.winfo_height()
    if width < 1 or height < 1:
        return None
    return ImageGrab.grab(bbox=(x, y, x + width, y + height)).convert("RGBA")


def grab_window(widget):
    """A picture of the window `widget` is in, as it is on screen now, or None."""
    try:
        window = widget.winfo_toplevel()
        window.update_idletasks()
    except Exception:
        return None
    grabs = ((_grab_printwindow, _grab_windows) if sys.platform == "win32" else ()) + (_grab_screen,)
    for grab in grabs:
        try:
            picture = grab(window)
        except Exception:
            picture = None
        if picture is not None:
            return picture
    _say_once("grab", "This desktop does not let the Previewer photograph its own window, "
                      "so movement, scaling and turning jump to where they end here. "
                      "On the phone they move as written.")
    return None


def grab_widget(widget, pad=0, fill=None):
    """(picture of `widget`, picture of its box grown by `pad` on each side).

    In the second, the component's own box is painted `fill` -- what is under
    it -- so the moving picture is not drawn over a copy of itself. (None,
    None) when the window cannot be photographed.
    """
    from PIL import ImageDraw
    # Everything painted first: just after a screen opens, what Tk has not
    # drawn yet came out grey in the picture, and stayed grey while it moved.
    try:
        widget.winfo_toplevel().update()
    except Exception:
        return None, None
    window_picture = grab_window(widget)
    if window_picture is None:
        return None, None
    window = widget.winfo_toplevel()
    left = widget.winfo_rootx() - window.winfo_rootx()
    top = widget.winfo_rooty() - window.winfo_rooty()
    width, height = widget.winfo_width(), widget.winfo_height()
    own = window_picture.crop((left, top, left + width, top + height))
    around = window_picture.crop((left - pad, top - pad, left + width + pad, top + height + pad))
    if fill is not None:
        ImageDraw.Draw(around).rectangle((pad, pad, pad + width - 1, pad + height - 1), fill=fill)
    # Where `around` starts in the window, for the canvas laid over it.
    around.info["at"] = (left - pad, top - pad)
    return own, around


# --- The picture over the component -----------------------------------------

def piece_of(picture, values, picture_end=None):
    """The picture as the phone would draw the view with these values, and
    where its top-left goes from the box's top-left (Android scales and turns
    a view about its middle). With `picture_end` -- the component drawn again
    in the colours it moves to -- the two are blended by values["_mix"]: a
    flat colour blended is the colour between."""
    from PIL import Image
    scale = max(0.0, values.get("scale", 1.0))
    turn = values.get("rotate", 0.0)
    alpha = max(0.0, min(1.0, values.get("opacity", 1.0)))
    piece = picture
    if picture_end is not None:
        mix = max(0.0, min(1.0, values.get("_mix", 1.0)))
        if picture_end.size != picture.size:
            picture_end = picture_end.resize(picture.size, Image.BILINEAR)
        piece = Image.blend(picture, picture_end, mix) if mix < 1.0 else picture_end
    if abs(scale - 1.0) > 1e-4:
        w = max(1, int(round(piece.width * scale)))
        h = max(1, int(round(piece.height * scale)))
        piece = piece.resize((w, h), Image.BILINEAR)
    if abs(turn) > 1e-3:
        piece = piece.rotate(-turn, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        piece = piece.copy()
        piece.putalpha(piece.getchannel("A").point(lambda a: int(a * alpha)))
    dx = int(round(picture.width / 2.0 - piece.width / 2.0 + values.get("x", 0.0)))
    dy = int(round(picture.height / 2.0 - piece.height / 2.0 + values.get("y", 0.0)))
    return piece, dx, dy


def composite(frame, piece, x, y):
    """`piece` laid over `frame` at (x, y), see-through as it is.

    alpha_composite, clipped at the edges. Pasting a see-through picture with
    itself as the mask counts its alpha twice: every fade came out grey.
    """
    sx, sy = max(0, -x), max(0, -y)
    dx, dy = max(0, x), max(0, y)
    w = min(piece.width - sx, frame.width - dx)
    h = min(piece.height - sy, frame.height - dy)
    if w > 0 and h > 0:
        frame.alpha_composite(piece, dest=(dx, dy), source=(sx, sy, sx + w, sy + h))


def frame_of(picture, values, around, picture_end=None):
    """The picture moved by `values`, over `around` (its box grown by the same
    margin on each side)."""
    pad = (around.width - picture.width) // 2
    piece, dx, dy = piece_of(picture, values, picture_end)
    frame = around.convert("RGBA")
    composite(frame, piece, pad + dx, pad + dy)
    return frame


# --- The scene: every component moving in a window ---------------------------

class Actor:
    """A component in the scene: its box in the window, its picture at rest,
    where it is now, and the canvas over the part of the window it reaches."""

    def __init__(self, comp, widget, box, pad, picture, behind):
        self.comp = comp
        self.widget = widget
        self.box = box                  # (left, top, width, height) in the window
        self.pad = pad
        self.picture = picture
        self.picture_end = None
        self.behind = behind
        self.values = dict(PROPERTIES)
        self.canvas = None
        self._photo = None
        self._item = None

    @property
    def region(self):
        left, top, width, height = self.box
        return (left - self.pad, top - self.pad, width + 2 * self.pad, height + 2 * self.pad)


class Scene:
    """What moves in one window.

    One photograph of the window (`base`), taken when nothing was laid over
    it, and the same with every moving component's box painted the colour
    behind it (`background`). Each component has a canvas over the part of
    the window it can reach, and every canvas draws the background and every
    component that passes through it, in the order the screen lays them out:
    with a canvas each, two neighbours moving at once froze each other.
    """

    def __init__(self, window):
        self.window = window
        self.base = None
        self.background = None
        self.actors = []

    def _hidden_snapshot(self):
        """The window as it is under the canvases."""
        for actor in self.actors:
            try:
                actor.canvas.place_forget()
            except Exception:
                pass
        try:
            self.window.update()
        except Exception:
            pass
        picture = grab_window(self.window)
        for actor in self.actors:
            self._place(actor)
        return picture

    def _place(self, actor):
        import tkinter as tk
        left, top, width, height = actor.region
        try:
            actor.canvas.place(x=left, y=top, width=width, height=height)
            tk.Misc.lift(actor.canvas)
        except Exception:
            pass

    def snapshot(self, quiet=True):
        """Photograph the window again when nothing else is moving (`quiet`);
        while something is, keep the photograph already taken."""
        if self.base is not None and not quiet:
            return self.base
        picture = self._hidden_snapshot()
        if picture is None:
            return None
        self.base = picture
        self.background = picture.copy()
        for actor in self.actors:
            self._fill(actor)
        return picture

    def refresh(self, comp, widget):
        """This component's part of the photograph again: its content changed
        while other things are moving, and the photograph is kept for them."""
        picture = self._hidden_snapshot()
        if picture is None or self.base is None:
            return
        actor = self.actor_of(comp)
        boxes = [self.box_of(widget)] + ([actor.box] if actor is not None else [])
        for left, top, width, height in boxes:
            self.base.paste(picture.crop((left, top, left + width, top + height)), (left, top))

    def _fill(self, actor):
        from PIL import ImageDraw
        left, top, width, height = actor.box
        ImageDraw.Draw(self.background).rectangle(
            (left, top, left + width - 1, top + height - 1), fill=actor.behind)

    def box_of(self, widget):
        return (widget.winfo_rootx() - self.window.winfo_rootx(),
                widget.winfo_rooty() - self.window.winfo_rooty(),
                widget.winfo_width(), widget.winfo_height())

    def actor_of(self, comp):
        return next((actor for actor in self.actors if actor.comp is comp), None)

    def add(self, comp, widget, pad, behind, quiet=True):
        """The component on the scene (or already there, with room for `pad`)."""
        import tkinter as tk
        actor = self.actor_of(comp)
        base = self.snapshot(quiet=quiet)
        if base is None:
            return None
        box = self.box_of(widget)
        left, top, width, height = box
        picture = base.crop((left, top, left + width, top + height))
        if actor is None:
            actor = Actor(comp, widget, box, pad, picture, behind)
            actor.canvas = tk.Canvas(self.window, highlightthickness=0, bd=0)
            actor.canvas.bind("<Button-1>", lambda e, a=actor: self._hand_on(e, "<Button-1>"))
            actor.canvas.bind("<ButtonRelease-1>", lambda e, a=actor: self._hand_on(e, "<ButtonRelease-1>"))
            self.actors.append(actor)
            # In the order the screen lays them out: lower down drawn later.
            self.actors.sort(key=lambda a: (a.box[1], a.box[0]))
        else:
            if quiet:
                actor.picture = picture
            actor.widget, actor.box, actor.behind = widget, box, behind
            actor.pad = max(actor.pad, pad)
        if self.background is not None:
            self._fill(actor)
        self._place(actor)
        return actor

    def remove(self, actor):
        if actor in self.actors:
            self.actors.remove(actor)
        try:
            actor.canvas.destroy()
        except Exception:
            pass
        if not self.actors:
            self.base = self.background = None
        elif self.base is not None:
            left, top, width, height = actor.box
            self.background.paste(self.base.crop((left, top, left + width, top + height)),
                                  (left, top))
        self.render()

    def _hand_on(self, event, kind):
        # A tap on the scene is a tap on what is under it.
        for actor in self.actors:
            try:
                actor.canvas.place_forget()
            except Exception:
                pass
        try:
            self.window.update_idletasks()
            target = self.window.winfo_containing(event.x_root, event.y_root)
        except Exception:
            target = None
        for actor in self.actors:
            self._place(actor)
        if target is not None:
            try:
                target.event_generate(kind, x=event.x_root - target.winfo_rootx(),
                                      y=event.y_root - target.winfo_rooty())
            except Exception:
                pass

    def render(self):
        from PIL import Image, ImageTk
        if self.background is None:
            return
        drawn = []
        for actor in self.actors:
            piece, dx, dy = piece_of(actor.picture, actor.values, actor.picture_end)
            drawn.append((piece, actor.box[0] + dx, actor.box[1] + dy))
        for actor in self.actors:
            left, top, width, height = actor.region
            frame = self.background.crop((left, top, left + width, top + height)).convert("RGBA")
            for piece, x, y in drawn:
                if x < left + width and y < top + height \
                        and x + piece.width > left and y + piece.height > top:
                    composite(frame, piece, x - left, y - top)
            actor._photo = ImageTk.PhotoImage(frame)
            try:
                if actor._item is None:
                    actor._item = actor.canvas.create_image(0, 0, anchor="nw", image=actor._photo)
                else:
                    actor.canvas.itemconfig(actor._item, image=actor._photo)
            except Exception:
                pass


def scene_for(window):
    scene = getattr(window, "_apkpy_motion_scene", None)
    if scene is None:
        scene = Scene(window)
        try:
            window._apkpy_motion_scene = scene
        except Exception:
            pass
    return scene


# --- comp.animate(...) --------------------------------------------------------

_STATE = "_apkpy_motion"


def state_of(comp):
    state = getattr(comp, _STATE, None)
    if state is None:
        state = {"values": dict(PROPERTIES), "overlay": None, "track": None,
                 "colours": {}}
        setattr(comp, _STATE, state)
    return state


def _resting(values):
    return (abs(values.get("x", 0.0)) < 0.01 and abs(values.get("y", 0.0)) < 0.01
            and abs(values.get("scale", 1.0) - 1.0) < 1e-4
            and abs(values.get("rotate", 0.0)) < 0.01
            and values.get("opacity", 1.0) > 0.999)


def outer_of(comp):
    """The widget the phone's view is: the box the component made in its
    parent (comp._apkpy_made), not the frame its children sit in. A rounded
    container's children sit in a frame inside the canvas that draws it."""
    made = []
    for widget in getattr(comp, "_apkpy_made", None) or []:
        try:
            if widget.winfo_exists() and widget.winfo_ismapped():
                made.append(widget)
        except Exception:
            pass
    if made:
        return max(made, key=lambda w: w.winfo_width() * w.winfo_height())
    return comp.widget


def _clock_of(comp):
    try:
        return clock_for(comp.widget.winfo_toplevel())
    except Exception:
        return None


def stop(comp, counting=True):
    """Stop where it is: what is drawn stays drawn."""
    state = state_of(comp)
    clock = _clock_of(comp)
    # count: label.count_to(), which set_state() leaves counting (counting=False).
    for key in ("track", "count") if counting else ("track",):
        if state.get(key) is not None and clock is not None:
            clock.stop(state[key])
        state[key] = None
    # Stopped while one content was replacing another: the new one is there,
    # with the component back where it was.
    record = state.pop("swap", None)
    if record is not None:
        state["values"].update(record["rest"])
        if record["change"] is not None:
            record["change"]()
        after_render(comp, record["behind"])


def _pad_for(widget, begin, end):
    span = max(abs(begin.get("x", 0)), abs(end.get("x", 0)),
               abs(begin.get("y", 0)), abs(end.get("y", 0)))
    grow = max(begin.get("scale", 1.0), end.get("scale", 1.0), 1.0)
    width, height = widget.winfo_width(), widget.winfo_height()
    turn = 0.0
    if abs(begin.get("rotate", 0)) > 0.01 or abs(end.get("rotate", 0)) > 0.01:
        turn = ((width ** 2 + height ** 2) ** 0.5 - min(width, height)) / 2.0
    return int(min(400, span + max(width, height) * (grow - 1.0) / 2.0 + turn + 4))


def _mapped(widget):
    try:
        return (widget is not None and widget.winfo_exists() and widget.winfo_ismapped()
                and widget.winfo_width() > 1)
    except Exception:
        return False


def _quiet(window):
    clock = getattr(window, "_apkpy_motion_clock", None)
    return clock is None or not clock.tracks


def _restyle(state, restyle, comp, colours):
    state["restyling"] = True
    try:
        restyle(comp, colours)
    finally:
        state["restyling"] = False


def _settle(state, actor, scene):
    """At the end: back where the layout put it, nothing over it."""
    if _resting(actor.values):
        scene.remove(actor)
        if state.get("overlay") is actor:
            state["overlay"] = None
    else:
        scene.render()


def animate(comp, targets, ms, curve=None, delay=0, loop=False, reverse=False,
            then=None, background_of=None, restyle=None, start=None, **_):
    """Move `comp` to `targets` ({property: number, or '#RRGGBB' for
    background and color}).

    `background_of(comp)` is the colour behind it (what fills the place a
    moved picture left); `restyle(comp, {css})` draws the component again in
    other colours (ui.py, through a state of its own). `start` sets values
    before the movement, as fade_in() starts from opacity 0. Answers the
    Track, or None when nothing is on screen to move (the values are kept for
    the next render).
    """
    state = state_of(comp)
    stop(comp)
    if start:
        state["values"].update(start)
    numbers = {k: float(v) for k, v in targets.items() if k in PROPERTIES}
    colours = {k: v for k, v in targets.items() if k in ("background", "color")}
    widget = outer_of(comp)
    if reverse and not loop and not _mapped(widget):
        # There and back with nothing on screen: it ends where it began.
        if then:
            then()
        return None
    colours_before = dict(state["colours"])
    if not _mapped(widget):
        state["values"].update(numbers)
        if colours and restyle is not None:
            state["colours"].update(colours)
            _restyle(state, restyle, comp, dict(state["colours"]))
        if then:
            then()
        return None
    window = widget.winfo_toplevel()
    scene = scene_for(window)
    behind = background_of(comp) if background_of else "#ffffff"
    begin = dict(state["values"])
    end = dict(begin)
    end.update(numbers)
    actor = scene.add(comp, widget, _pad_for(widget, begin, end), behind,
                      quiet=_quiet(window))
    if actor is None:
        # Nothing to photograph: the values land at once.
        state["values"].update(numbers)
        if colours and restyle is not None:
            state["colours"].update(colours)
            _restyle(state, restyle, comp, dict(state["colours"]))
        if then:
            then()
        return None
    state["overlay"] = actor
    actor.values = dict(begin)
    actor.picture_end = None
    if colours and restyle is not None:
        state["colours"].update(colours)
        _restyle(state, restyle, comp, dict(state["colours"]))
        # The same rectangle as the picture at rest: the new drawing can sit
        # a pixel or two elsewhere, and the two are blended pixel by pixel.
        picture = scene._hidden_snapshot()
        if picture is not None:
            left, top, width, height = actor.box
            actor.picture_end = picture.crop((left, top, left + width, top + height))
        actor.widget = outer_of(comp)
    actor.values["_mix"] = 0.0
    scene.render()

    def apply(values):
        state["values"].update({k: v for k, v in values.items() if k != "_mix"})
        actor.values = dict(values)
        scene.render()

    def done():
        state["track"] = None
        if reverse and not loop and colours and restyle is not None:
            # Back where it began: the colours it had, and its old picture.
            actor.picture_end = None
            state["colours"].clear()
            state["colours"].update(colours_before)
            _restyle(state, restyle, comp, dict(colours_before))
        if actor.picture_end is not None:
            # From now on its picture is the one in the new colours.
            actor.picture, actor.picture_end = actor.picture_end, None
        actor.values.pop("_mix", None)
        _settle(state, actor, scene)
        if then:
            then()

    track = Track(dict(begin, _mix=0.0), dict(end, _mix=1.0), ms, curve=curve,
                  delay=delay, loop=loop, reverse=reverse, apply=apply, done=done)
    state["track"] = track
    clock_for(window).add(track)
    return track


def crossfade(comp, change, ms, curve=None, delay=0, background_of=None):
    """Draw `comp` again (`change()`) with the old drawing fading into the new
    one over `ms` -- set_state() with a `transition:`, as ApkpyMotion.crossfade
    lays the old drawable over the new on the phone. Where it was moved,
    turned or faded, it stays so."""
    widget = outer_of(comp)
    if ms <= 0 or not _mapped(widget):
        change()
        return None
    state = state_of(comp)
    stop(comp)
    window = widget.winfo_toplevel()
    scene = scene_for(window)
    behind = background_of(comp) if background_of else "#ffffff"
    actor = scene.add(comp, widget, _pad_for(widget, state["values"], state["values"]),
                      behind, quiet=_quiet(window))
    if actor is None:
        change()
        return None
    state["overlay"] = actor
    state["restyling"] = True
    try:
        change()
    finally:
        state["restyling"] = False
    picture = scene._hidden_snapshot()
    if picture is None:
        _settle(state, actor, scene)
        return None
    left, top, width, height = actor.box
    actor.picture_end = picture.crop((left, top, left + width, top + height))
    actor.widget = outer_of(comp)
    resting = dict(state["values"])
    actor.values = dict(resting, _mix=0.0)
    scene.render()

    def apply(values):
        actor.values = dict(resting, _mix=values.get("_mix", 1.0))
        scene.render()

    def done():
        state["track"] = None
        actor.picture, actor.picture_end = actor.picture_end, None
        actor.values = dict(resting)
        _settle(state, actor, scene)

    track = Track({"_mix": 0.0}, {"_mix": 1.0}, ms, curve=curve, delay=delay,
                  apply=apply, done=done)
    state["track"] = track
    clock_for(window).add(track)
    return track


def play_keyframes(comp, animation, tracks, background_of=None, restyle=None, tries=20):
    """A @keyframes animation (keyframes_rules.py), as ApkpyMotion.keyframes()
    plays it on the phone: the same stops, curve, delay, passes and fill.

    Started when the component is on screen: right after it is drawn it is
    not mapped yet, so it asks again on the next turns of the event loop.
    Colours change through a picture of the component in the colours of
    each stop (drawn by `restyle`), blended stretch by stretch.
    """
    from .. import keyframes_rules
    widget = outer_of(comp)
    if not _mapped(widget):
        if tries > 0 and widget is not None:
            try:
                widget.after(15, lambda: play_keyframes(comp, animation, tracks, background_of,
                                                        restyle, tries - 1))
            except Exception:
                pass
        return None
    state = state_of(comp)
    stop(comp)
    window = widget.winfo_toplevel()
    scene = scene_for(window)
    behind = background_of(comp) if background_of else "#ffffff"
    numbers = {k: v for k, v in tracks.items() if k in PROPERTIES}
    colour_tracks = {k: v for k, v in tracks.items() if k in ("background", "color")}
    curve = animation["curve"]
    fill = animation["fill"]
    reverse_start = animation["direction"] in ("reverse", "alternate-reverse")
    rest = {name: PROPERTIES[name] for name in numbers}

    # Room for the farthest the picture goes, at any stop.
    extremes = {}
    for name, points in numbers.items():
        for _offset, value in points:
            if name in ("x", "y", "rotate"):
                extremes[name] = max(abs(extremes.get(name, 0.0)), abs(value))
            elif name == "scale":
                extremes[name] = max(extremes.get(name, 1.0), value)
    actor = scene.add(comp, widget, _pad_for(widget, {}, extremes), behind,
                      quiet=_quiet(window))
    if actor is None:
        return None
    state["overlay"] = actor
    picture = actor.picture

    # A picture in the colours of each colour stop.
    stops, pictures = [], []
    if colour_tracks and restyle is not None:
        offsets = sorted({offset for points in colour_tracks.values() for offset, _ in points})
        left, top, width, height = actor.box
        for offset in offsets:
            _restyle(state, restyle, comp, keyframes_rules.values_at(colour_tracks, "linear", offset))
            window_picture = scene._hidden_snapshot()
            if window_picture is not None:
                stops.append(offset)
                pictures.append(window_picture.crop((left, top, left + width, top + height)))
        actor.widget = outer_of(comp)

    def colour_picture(progress):
        if not pictures or progress < 0:
            return picture
        if progress <= stops[0]:
            return pictures[0]
        if progress >= stops[-1]:
            return pictures[-1]
        from PIL import Image
        for i in range(len(stops) - 1):
            if stops[i] <= progress <= stops[i + 1]:
                span = stops[i + 1] - stops[i]
                local = (progress - stops[i]) / span if span > 0 else 1.0
                return Image.blend(pictures[i], pictures[i + 1],
                                   max(0.0, min(1.0, easing.value(curve, local))))
        return pictures[-1]

    def sampler(elapsed):
        progress, over = keyframes_rules.progress_at(animation, elapsed)
        if progress is None:
            if fill in ("backwards", "both"):
                progress = 1.0 if reverse_start else 0.0
            else:
                return dict(rest, _p=-1.0), False
        values = keyframes_rules.values_at(numbers, curve, progress)
        if over and fill in ("none", "backwards"):
            values = dict(rest)
            progress = -1.0
        values["_p"] = progress
        return values, over

    def apply(values):
        values = dict(values)
        progress = values.pop("_p", -1.0)
        state["values"].update(values)
        actor.picture = colour_picture(progress)
        actor.values = values
        scene.render()

    def done():
        state["track"] = None
        if pictures and fill in ("none", "backwards") and restyle is not None:
            _restyle(state, restyle, comp, {})
            actor.picture = picture
        _settle(state, actor, scene)

    track = Track({}, {}, animation["ms"], apply=apply, done=done)
    track.sampler = sampler
    state["track"] = track
    apply(sampler(0)[0])
    clock_for(window).add(track)
    return track


def after_render(comp, background_of=None):
    """The component was drawn again: lay it where its values say.

    Not while animate() itself draws it again in new colours (it photographs
    the new drawing and carries on); otherwise its picture is stale, and a
    component left moved, turned or faded is photographed again there.
    """
    state = getattr(comp, _STATE, None)
    if not state or state.get("restyling"):
        return
    actor = state.get("overlay")
    if actor is not None:
        scene = scene_for(actor.canvas.winfo_toplevel()) if actor.canvas else None
        if scene is not None:
            scene.remove(actor)
        state["overlay"] = None
    if state.get("track") is None and not _resting(state["values"]):
        animate(comp, {}, 0, background_of=background_of)


def swap(comp, switch, ms, share, curves, change, background_of=None, restyle=None):
    """One content leaving and the next arriving (set_value(animate=)).

    `switch` is (y out, y in, scale) and `change()` puts the new content in,
    between the two halves. As ApkpyMotion.swap on the phone.
    """
    stop(comp)
    state = state_of(comp)
    if ms <= 0 or not _mapped(outer_of(comp)):
        change()
        return
    y_out, y_in, scale = switch
    values = state["values"]
    rest = {"opacity": values.get("opacity", 1.0), "y": values.get("y", 0.0),
            "scale": values.get("scale", 1.0)}
    record = {"rest": rest, "change": change, "behind": background_of}
    out_ms = int(ms * share)
    kwargs = {"background_of": background_of, "restyle": restyle}

    def arrive():
        record["change"] = None
        state.pop("swap", None)
        change()
        try:
            widget = outer_of(comp)
            scene_for(widget.winfo_toplevel()).refresh(comp, widget)
        except Exception:
            pass
        state["values"].update({"opacity": 0.0, "y": rest["y"] + y_in,
                                "scale": rest["scale"] * scale})
        after_render(comp, background_of)

        def landed():
            state.pop("swap", None)

        animate(comp, dict(rest), ms - out_ms, curve=curves[1], then=landed, **kwargs)
        if state.get("track") is not None:
            state["swap"] = record

    animate(comp, {"opacity": 0.0, "y": rest["y"] + y_out, "scale": rest["scale"] * scale},
            out_ms, curve=curves[0], then=arrive, **kwargs)
    if record["change"] is not None:
        state["swap"] = record


def sequence(comp, steps, then=None, start=None, **kwargs):
    """A gesture: [(targets, ms, curve), ...] one after the other, the first
    from `start` when it is given (fade_in() begins at opacity 0)."""
    steps = list(steps)
    if not steps:
        if then:
            then()
        return

    def run(index):
        if index >= len(steps):
            if then:
                then()
            return
        targets, ms, curve = steps[index]
        animate(comp, targets, ms, curve=curve, then=lambda: run(index + 1),
                start=start if index == 0 else None, **kwargs)

    run(0)
