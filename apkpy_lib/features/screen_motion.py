# -*- coding: utf-8 -*-
"""One screen replacing another, in the Previewer.

The old screen is photographed and shown in a small window of its own, exactly
over the Previewer. Under it the new screen is drawn and photographed too (the
photograph is of the Previewer's window alone, so what lies over it is not in
it, and the new screen is never seen before its time). Each frame is the two
pictures composed as the phone's window animation draws them.

A hero is cut out of the screen that was opened and flown between the two
places over both pictures, as the phone flies that screen's own view.
"""

import time
import tkinter as tk

from .. import motion, screen_motion_rules as rules
from . import motion_layer

# How long the new screen gets to finish painting, under the cover.
_DRAWN_TRIES = 12
_DRAWN_SAME = 2


def note_hero(app, name, comp):
    """A component with hero= was drawn."""
    app.__dict__.setdefault("_hero_widgets", {}).setdefault(name, []).append(comp)


def declared(screen):
    """The hero names a screen has, drawn or not."""
    def walk(items):
        for comp in items or ():
            hero = comp.kwargs.get("hero")
            if hero:
                yield hero
            yield from walk(comp.children)
            template = comp.kwargs.get("row_template")
            if template is not None:
                yield from walk([template])
    return set(walk(getattr(screen, "components", ())))


def _pointer(root):
    return root.winfo_pointerxy()


def _on_screen(app):
    """{name: (x, y, width, height) under the status strip}. A name many rows
    share is the row under the finger, or none."""
    root, body = app.root, app.body
    top = max(0, body.winfo_rooty() - root.winfo_rooty())
    bottom = root.winfo_height() - top
    found = {}
    for name, comps in getattr(app, "_hero_widgets", {}).items():
        boxes = []
        for comp in comps:
            try:
                # The whole box: a container's children sit in a frame inside it.
                widget = motion_layer.outer_of(comp)
                if widget is None or not (widget.winfo_exists() and widget.winfo_ismapped()):
                    continue
                box = (widget.winfo_rootx() - root.winfo_rootx(),
                       widget.winfo_rooty() - root.winfo_rooty() - top,
                       widget.winfo_width(), widget.winfo_height())
            except tk.TclError:
                continue
            if box[2] > 1 and box[3] > 1 and box[1] < bottom and box[1] + box[3] > 0:
                boxes.append(box)
        if len(boxes) == 1:
            found[name] = boxes[0]
        elif boxes:
            px, py = _pointer(root)
            px -= root.winfo_rootx()
            py -= root.winfo_rooty() + top
            under = [b for b in boxes if b[0] <= px < b[0] + b[2] and b[1] <= py < b[1] + b[3]]
            if under:
                found[name] = under[0]
    return found


def _crop(picture, box):
    x, y, width, height = box
    return picture.crop((x, y, x + width, y + height)).convert("RGBA")


def _without(picture, boxes):
    """The picture with the hero's place empty: it is in flight."""
    from PIL import ImageDraw
    if not boxes:
        return picture
    picture = picture.convert("RGBA")
    draw = ImageDraw.Draw(picture)
    for x, y, width, height in boxes:
        side = x - 2 if x >= 2 else min(picture.width - 1, x + width + 1)
        level = max(0, min(picture.height - 1, y + height // 2))
        draw.rectangle((x, y, x + width - 1, y + height - 1), fill=picture.getpixel((side, level)))
    return picture


class ScreenMotion:

    def __init__(self, app, kind, back, ms, screen=None, sources=None, saved=None):
        self.app = app
        self.kind = kind
        self.back = back
        self.ms = ms
        self.screen = screen
        self.sources = sources or {}    # {hero: where it is now}
        self.saved = saved or {}        # {hero: where it came from}, on Back
        self.flights = []
        self.cover = None
        self.canvas = None
        self.track = None
        self.old = None
        self.new = None
        self.box = None
        self._photo = None
        self._item = None
        self.below, self.above = rules.layers(kind, back)

    def _region(self):
        root, body = self.app.root, self.app.body
        top = max(0, body.winfo_rooty() - root.winfo_rooty())
        return (root.winfo_rootx(), root.winfo_rooty() + top, root.winfo_width(),
                max(1, root.winfo_height() - top), top)

    def _cut(self, picture):
        _x, _y, width, height, top = self.box
        return picture.crop((0, top, width, top + height))

    def _show(self, frame):
        from PIL import ImageTk
        self._photo = ImageTk.PhotoImage(frame)
        if self._item is None:
            self._item = self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        else:
            self.canvas.itemconfig(self._item, image=self._photo)

    def start(self):
        """Over the old screen, before it is taken away. False if it cannot."""
        root = self.app.root
        root.update_idletasks()
        picture = motion_layer.grab_window(root)
        if picture is None:
            return False
        self.box = self._region()
        x, y, width, height, _top = self.box
        self.old = self._cut(picture)
        cover = tk.Toplevel(root)
        cover.withdraw()
        cover.overrideredirect(True)
        cover.attributes("-alpha", root.attributes("-alpha"))
        cover.geometry("%dx%d+%d+%d" % (width, height, x, y))
        self.canvas = tk.Canvas(cover, width=width, height=height, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.cover = cover
        self._show(self.old)
        cover.deiconify()
        cover.lift(root)
        cover.update_idletasks()
        return True

    def land(self):
        """The new screen is drawn: move from one to the other."""
        if self.cover is None:
            return
        try:
            picture = self._drawn()
        except tk.TclError:
            picture = None
        if picture is None or self.cover is None or self._region() != self.box:
            self.finish()
            return
        self.new = picture
        self._take_off()
        self._show(self.frame_at(0))

        def sampler(elapsed):
            return {"t": elapsed}, elapsed >= self.ms

        def apply(values):
            self._show(self.frame_at(values["t"]))

        def done():
            self.track = None
            self.finish()

        track = motion_layer.Track({}, {}, self.ms, apply=apply, done=done)
        track.sampler = sampler
        self.track = track
        motion_layer.clock_for(self.app.root).add(track)

    def _take_off(self):
        """Each hero is the view of the screen that was opened, both ways."""
        if self.back:
            self.flights = [{"picture": _crop(self.old, start), "start": start, "end": self.saved[name]}
                            for name, start in self.sources.items() if name in self.saved]
        else:
            here = _on_screen(self.app) if self.sources else {}
            opened = {}
            for name, start in self.sources.items():
                if name in here:
                    opened[name] = start
                    self.flights.append({"picture": _crop(self.new, here[name]),
                                         "start": start, "end": here[name]})
            if self.screen is not None:
                self.screen._opened_heroes = opened
        self.old = _without(self.old, [flight["start"] for flight in self.flights])
        self.new = _without(self.new, [flight["end"] for flight in self.flights])

    def _drawn(self):
        """The new screen once it stops changing. Rounded backgrounds are
        painted a moment after the layout, and a picture taken before them
        showed cards with only their outline. Something that never stops
        (a spinner) is taken as it is when the tries run out."""
        from PIL import ImageChops
        root = self.app.root
        last = None
        same = 0
        for _try in range(_DRAWN_TRIES):
            root.update()
            picture = motion_layer.grab_window(root)
            if picture is None or self.cover is None:
                return None
            picture = self._cut(picture)
            if last is not None and picture.size == last.size \
                    and ImageChops.difference(picture.convert("RGB"), last.convert("RGB")).getbbox() is None:
                same += 1
                if same >= _DRAWN_SAME:
                    return picture
            else:
                same = 0
            last = picture
            time.sleep(0.012)
        return last

    def frame_at(self, elapsed):
        from PIL import Image
        progress = max(0.0, min(1.0, elapsed / float(self.ms)))
        width, height = self.new.size
        frame = Image.new("RGBA", (width, height), getattr(self.app, "_screen_ink_bg", "#ffffff"))
        pictures = (self.new, self.old) if self.back else (self.old, self.new)
        for picture, layer in zip(pictures, (self.below, self.above)):
            values = rules.values_at(layer, progress)
            values["x"] *= width
            values["y"] *= height
            piece, dx, dy = motion_layer.piece_of(picture, values)
            motion_layer.composite(frame, piece, dx, dy)
        for flight in self.flights:
            x, y, w, h = rules.hero_box(flight["start"], flight["end"], progress)
            piece = flight["picture"].resize((max(1, int(round(w))), max(1, int(round(h)))),
                                             Image.BILINEAR)
            motion_layer.composite(frame, piece, int(round(x)), int(round(y)))
        return frame

    def finish(self):
        if self.track is not None:
            try:
                motion_layer.clock_for(self.app.root).stop(self.track)
            except tk.TclError:
                pass
            self.track = None
        if self.cover is not None:
            try:
                self.cover.destroy()
            except tk.TclError:
                pass
            self.cover = None
        if getattr(self.app, "_screen_motion", None) is self:
            self.app._screen_motion = None


def running(app):
    return getattr(app, "_screen_motion", None) is not None


def begin(app, kind, back, preset, screen=None, leaving=None):
    """Lay the old screen over the window, or None for a change at once."""
    current = getattr(app, "_screen_motion", None)
    if current is not None:
        current.finish()
    ms = motion.duration("screen", preset)
    if ms <= 0:
        return None
    try:
        here = _on_screen(app)
    except tk.TclError:
        here = {}
    saved = getattr(leaving, "_opened_heroes", {}) if back else {}
    wanted = saved if back else declared(screen)
    sources = {name: box for name, box in here.items() if name in wanted}
    if sources:
        kind = rules.HERO_KIND
    if kind == "none":
        return None
    moving = ScreenMotion(app, kind, back, ms, screen, sources, saved)
    try:
        started = moving.start()
    except (tk.TclError, OSError):
        started = False
    if not started:
        moving.finish()
        return None
    app._screen_motion = moving
    return moving
