# -*- coding: utf-8 -*-
"""The rows of a list arriving and leaving, in the Previewer.

Tk cannot fade a row, so while rows move one picture lies over the list:
each row is cut out of a photograph of the window, and each frame is the list's
background with the rows drawn where the phone would draw them. The picture is
a sibling of the list, so what floats above the list stays above it. When the
movement ends the picture goes and the real rows are there.

The times and distances are list_motion_rules.py's, the ones ApkpyItemMotion
reads on the phone.
"""

import tkinter as tk

from .. import easing, list_motion_rules as rules
from . import motion_layer

_WAIT_TRIES = 60


class ListMotion:

    def __init__(self, canvas, parent, background, appear, stagger, preset, rows, items,
                 waits=None):
        self.canvas = canvas
        self.parent = parent
        self.background = background
        self.rise, self.size = rules.APPEARS[appear]
        self.stagger = stagger
        self.arrive_ms, self.leave_ms, self.move_ms = rules.times(preset)
        self.rows = rows            # () -> [(item index, widget)]
        self.items = items          # () -> the items, in order
        self.waits = waits          # () -> a screen is still sliding in over it
        self.overlay = None
        self.track = None
        self.busy = False
        self.sprites = []
        self.base = None
        self._photo = None
        self._item = None
        canvas.bind("<Destroy>", self._gone, add="+")

    # --- what is on screen ----------------------------------------------------

    def _gone(self, event):
        if event.widget is self.canvas:
            self.finish()

    def _ready(self):
        try:
            return (self.canvas.winfo_exists() and self.canvas.winfo_ismapped()
                    and self.canvas.winfo_width() > 1)
        except tk.TclError:
            return False

    def _read(self):
        """{row's name: (x, y, width, height) in the list}, top to bottom."""
        names = rules.keys_of(self.items())
        left, top = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
        height = self.canvas.winfo_height()
        found = []
        for index, widget in self.rows():
            if index >= len(names):
                continue
            box = (widget.winfo_rootx() - left, widget.winfo_rooty() - top,
                   widget.winfo_width(), widget.winfo_height())
            if box[2] > 1 and box[3] > 1 and box[1] < height and box[1] + box[3] > 0:
                found.append((index, names[index], box))
        return {name: box for _index, name, box in sorted(found, key=lambda row: row[0])}

    def _photograph(self):
        """The list as it is on screen, with nothing laid over it."""
        window = self.canvas.winfo_toplevel()
        if self.overlay is not None:
            self.overlay.place_forget()
        try:
            window.update()
            picture = motion_layer.grab_window(self.canvas)
            if picture is None:
                return None
            left = self.canvas.winfo_rootx() - window.winfo_rootx()
            top = self.canvas.winfo_rooty() - window.winfo_rooty()
            return picture.crop((left, top, left + self.canvas.winfo_width(),
                                 top + self.canvas.winfo_height()))
        finally:
            if self.overlay is not None:
                self._lay()

    # --- the picture over the list --------------------------------------------

    def _lay(self):
        self.overlay.place(in_=self.canvas, x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lift(self.overlay, self.canvas)

    def _cover(self, picture=None):
        if self.overlay is None:
            self.overlay = tk.Canvas(self.parent, bg=self.background, highlightthickness=0, bd=0)
            self.overlay.bind("<Button-1>", lambda e: self._hand_on(e, "<Button-1>"))
            self.overlay.bind("<ButtonRelease-1>", lambda e: self._hand_on(e, "<ButtonRelease-1>"))
            self._item = None
            self._lay()
        if picture is not None:
            self._show(picture)

    def _show(self, frame):
        from PIL import ImageTk
        self._photo = ImageTk.PhotoImage(frame)
        if self._item is None:
            self._item = self.overlay.create_image(0, 0, anchor="nw", image=self._photo)
        else:
            self.overlay.itemconfig(self._item, image=self._photo)

    def _hand_on(self, event, kind):
        # A tap during the movement ends it and is a tap on the row under it.
        self.finish()
        try:
            self.canvas.update_idletasks()
            target = self.canvas.winfo_containing(event.x_root, event.y_root)
            if target is not None:
                target.event_generate(kind, x=event.x_root - target.winfo_rootx(),
                                      y=event.y_root - target.winfo_rooty())
        except tk.TclError:
            pass

    def finish(self):
        """The rows where they end, with nothing over them."""
        if self.track is not None:
            try:
                motion_layer.clock_for(self.canvas.winfo_toplevel()).stop(self.track)
            except tk.TclError:
                pass
            self.track = None
        if self.overlay is not None:
            try:
                self.overlay.destroy()
            except tk.TclError:
                pass
            self.overlay = None
        self._item = self._photo = self.base = None
        self.sprites = []

    # --- the movement ---------------------------------------------------------

    def enter(self):
        """The first rows of a list arriving. The list is covered at once, so
        it is never seen whole before its rows come in."""
        self._cover()
        self._wait(None, _WAIT_TRIES)

    def _wait(self, last, tries):
        # Started once the list stands still: a screen sliding in moves it.
        if self.overlay is None:
            return
        try:
            where = (self.canvas.winfo_rootx(), self.canvas.winfo_rooty(),
                     self.canvas.winfo_width())
            settled = (self._ready() and where == last
                       and not (self.waits is not None and self.waits()))
        except tk.TclError:
            return
        if not settled and tries > 0:
            self.canvas.after(16, lambda: self._wait(where, tries - 1))
            return
        if not settled:
            self.finish()
            return
        self.busy = True
        try:
            after = self._photograph()
            rows = self._read()
        finally:
            self.busy = False
        if after is None or not rows:
            self.finish()
            return
        self._play({}, None, rows, after)

    def around(self, change):
        """Run `change()`, which redraws the rows, and move them to it."""
        if self.busy:
            change()
            return
        self.finish()
        if not self._ready():
            change()
            return
        self.busy = True
        try:
            old = self._read()
            before = self._photograph()
            if before is None:
                change()
                return
            self._cover(before)
            change()
            after = self._photograph()
            new = self._read()
        finally:
            self.busy = False
        if after is None:
            self.finish()
            return
        self._play(old, before, new, after)

    def _play(self, old, before, new, after):
        from PIL import Image
        change = rules.plan(list(old), list(new))
        if not (change["leaving"] or change["moved"] or change["arriving"]):
            self.finish()
            return
        move_at, arrive_at = rules.starts(change["leaving"], change["moved"],
                                          self.leave_ms, self.move_ms)
        base = Image.new("RGBA", after.size, self.background)
        sprites = []

        def cut(picture, box):
            return picture.crop((box[0], box[1], box[0] + box[2], box[1] + box[3]))

        for name in change["staying"]:
            base.paste(cut(after, new[name]), (new[name][0], new[name][1]))
        for name in change["leaving"]:
            box = old[name]
            sprites.append({"kind": "leave", "picture": cut(before, box), "x": box[0],
                            "y": box[1], "at": 0, "ms": self.leave_ms})
        for name in change["moved"]:
            start, end = old[name], new[name]
            sprites.append({"kind": "move", "picture": cut(after, end), "x": start[0],
                            "y": start[1], "to_x": end[0], "to_y": end[1],
                            "at": move_at, "ms": self.move_ms})
        for order, name in enumerate(change["arriving"]):
            box = new[name]
            sprites.append({"kind": "arrive", "picture": cut(after, box), "x": box[0],
                            "y": box[1], "at": arrive_at + rules.delay(order, self.stagger),
                            "ms": self.arrive_ms})
        self.base, self.sprites = base, sprites
        total = max(sprite["at"] + sprite["ms"] for sprite in sprites)
        self._cover()
        self._show(self.frame_at(0))

        def sampler(elapsed):
            return {"t": elapsed}, elapsed >= total

        def apply(values):
            self._show(self.frame_at(values["t"]))

        def done():
            self.track = None
            self.finish()

        track = motion_layer.Track({}, {}, total, apply=apply, done=done)
        track.sampler = sampler
        self.track = track
        motion_layer.clock_for(self.canvas.winfo_toplevel()).add(track)

    def frame_at(self, elapsed):
        """The list `elapsed` ms into the movement."""
        frame = self.base.copy()
        for sprite in self.sprites:
            fraction = (elapsed - sprite["at"]) / float(max(1, sprite["ms"]))
            fraction = max(0.0, min(1.0, fraction))
            kind = sprite["kind"]
            x, y, values = sprite["x"], sprite["y"], {}
            if kind == "leave":
                if fraction >= 1.0:
                    continue
                values["opacity"] = 1.0 - easing.value(easing.spec(rules.LEAVE_CURVE), fraction)
            elif kind == "move":
                eased = easing.value(easing.spec(rules.MOVE_CURVE), fraction)
                x += (sprite["to_x"] - x) * eased
                y += (sprite["to_y"] - y) * eased
            else:
                if elapsed < sprite["at"]:
                    continue
                eased = easing.value(easing.spec(rules.ARRIVE_CURVE), fraction)
                values = {"opacity": eased, "y": self.rise * (1.0 - eased),
                          "scale": self.size + (1.0 - self.size) * eased}
            piece, dx, dy = motion_layer.piece_of(sprite["picture"], values)
            motion_layer.composite(frame, piece, int(round(x)) + dx, int(round(y)) + dy)
        return frame
