"""A box with on_click showing it is pressed, in the Previewer.

    card:pressed { background-color: #EDE7F6; }

On the phone that is the ``state_pressed`` item of the box's drawable. Here
the colour changes in place, on the shape and on whatever inside is painted
the box's colour. Drawing the box again would destroy the widget under the
pointer, and with it the release that makes the tap.
"""

import tkinter as tk

from . import motion_layer


class BoxPress:
    """The pressed colour of one drawn box: `down()` and `up()`."""

    def __init__(self, comp, colour, ms):
        self.comp = comp
        self.colour = colour
        self.ms = max(0, int(ms or 0))
        self.targets = None
        self.base = None
        self.pressed = None
        self.amount = 0.0
        self.track = None

    @staticmethod
    def _rgb(widget, colour):
        try:
            return tuple(value >> 8 for value in widget.winfo_rgb(colour))
        except (tk.TclError, TypeError):
            return None

    def _find(self):
        """What is painted the box's colour: its shape, and the widgets in it.

        Not the widgets around the shape: their colour is what shows past the
        round corners, even when the box is the same colour as its parent.
        """
        inner = self.comp.widget
        made = list(getattr(self.comp, "_apkpy_made", None) or [inner])
        self.base = self._rgb(inner, inner.cget("bg"))
        self.pressed = self._rgb(inner, self.colour)
        if self.base is None or self.pressed is None:
            return []
        around = set()
        widget = inner.master
        while widget is not None:
            around.add(widget)
            if widget in made:
                break
            widget = getattr(widget, "master", None)
        targets = []
        stack = list(made)
        while stack:
            widget = stack.pop()
            stack.extend(widget.winfo_children())
            if isinstance(widget, tk.Canvas):
                for item in widget.find_all():
                    if widget.type(item) == "text":
                        continue
                    for option in ("fill", "outline"):
                        try:
                            value = widget.itemcget(item, option)
                        except tk.TclError:
                            continue
                        if value and self._rgb(widget, value) == self.base:
                            targets.append((widget, item, option))
            if widget not in around:
                try:
                    value = widget.cget("bg")
                except tk.TclError:
                    continue
                if self._rgb(widget, value) == self.base:
                    targets.append((widget, None, "bg"))
        return targets

    def _paint(self, amount):
        self.amount = amount
        colour = "#%02x%02x%02x" % tuple(
            int(round(a + (b - a) * amount)) for a, b in zip(self.base, self.pressed))
        for widget, item, option in self.targets or []:
            try:
                if item is None:
                    widget.configure(**{option: colour})
                else:
                    widget.itemconfigure(item, **{option: colour})
            except tk.TclError:
                pass    # drawn again meanwhile

    def _go(self, target):
        clock = None
        try:
            clock = motion_layer.clock_for(self.comp.widget.winfo_toplevel())
        except (tk.TclError, AttributeError):
            pass
        if self.track is not None and clock is not None:
            clock.stop(self.track)
        self.track = None
        if self.ms <= 0 or clock is None:
            self._paint(target)
            return

        def done():
            self.track = None

        # The selector on the phone fades straight from one to the other.
        self.track = clock.add(motion_layer.Track(
            {"f": self.amount}, {"f": target}, self.ms, curve="linear",
            apply=lambda values: self._paint(values["f"]), done=done))

    def down(self, _event=None):
        try:
            if self.track is None and self.amount == 0.0:
                self.targets = self._find()
            if self.targets:
                self._go(1.0)
        except tk.TclError:
            pass

    def up(self, _event=None):
        if self.targets:
            self._go(0.0)
