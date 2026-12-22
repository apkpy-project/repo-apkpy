# -*- coding: utf-8 -*-
"""expander() in the Previewer: a head, and a body whose height moves.

The body is an ordinary container. While it moves its box stops following
what it holds and takes the height of each frame, so what is below it slides
and what is inside is cut off, as on the phone. Sizes, times and curves are
expander_rules.py's.
"""

import os
import tkinter as tk

from .. import expander_rules as rules
from . import motion_layer


def _box_of(body):
    """The frame hide() and show() take away: the container's own box."""
    for widget in getattr(body, "_apkpy_made", None) or []:
        try:
            if widget.winfo_exists():
                return widget
        except tk.TclError:
            pass
    return None


def _natural_height(box):
    return max([child.winfo_reqheight() for child in box.winfo_children()] or [1])


def _draw_chevron(canvas, colour, angle):
    canvas.delete("chevron")
    flat = [value for point in rules.chevron_points(angle) for value in point]
    canvas.create_line(*flat, fill=colour, width=rules.CHEVRON_WIDTH, capstyle="round",
                       joinstyle="round", smooth=False, tags="chevron")


def render_head(comp, parent, background, ink):
    owner = comp.owner
    family = "Segoe UI Semibold" if os.name == "nt" else "Helvetica"
    head = tk.Frame(parent, bg=background, height=rules.HEAD_HEIGHT, cursor="hand2")
    head.pack(side=tk.TOP, fill="x")
    head.pack_propagate(False)
    title = tk.Label(head, text=comp.kwargs.get("text", ""), bg=background, fg=ink,
                     anchor="w", bd=0, font=(family, -rules.TITLE_SIZE))
    title.pack(side=tk.LEFT, fill="x", expand=True, padx=(rules.HEAD_PADDING, 8))
    chevron = tk.Canvas(head, width=rules.CHEVRON, height=rules.CHEVRON, bg=background,
                        highlightthickness=0, bd=0)
    chevron.pack(side=tk.RIGHT, padx=(0, rules.HEAD_PADDING))
    owner._angle = rules.OPEN_ANGLE if owner._open else 0.0
    _draw_chevron(chevron, ink, owner._angle)
    owner._head = {"frame": head, "chevron": chevron, "ink": ink}
    comp.widget = head
    for widget in (head, title, chevron):
        widget.bind("<ButtonRelease-1>", lambda _event: owner.toggle())

    def settle():
        # Before the first paint: a closed expander is never seen open.
        if not owner._open and getattr(owner.body, "_component_hide", None):
            owner.body._component_hide()
    head.after_idle(settle)


def _land(owner, relayout):
    owner._track = None
    box = _box_of(owner.body)
    if box is not None:
        box.pack_propagate(True)
        box.configure(height=0)
        if not owner._open:
            owner.body._component_hide()
        relayout(box)
    owner._angle = rules.OPEN_ANGLE if owner._open else 0.0
    head = getattr(owner, "_head", None)
    if head is not None:
        _draw_chevron(head["chevron"], head["ink"], owner._angle)


def move(owner, opening, preset, relayout):
    """Open or close it; before it is on screen, only the state changes."""
    if owner._open == opening:
        return
    owner._open = opening
    head = getattr(owner, "_head", None)
    box = _box_of(owner.body)
    try:
        on_screen = (head is not None and box is not None and head["frame"].winfo_exists()
                     and head["frame"].winfo_ismapped())
    except tk.TclError:
        on_screen = False
    if not on_screen:
        return
    clock = motion_layer.clock_for(box.winfo_toplevel())
    if getattr(owner, "_track", None) is not None:
        clock.stop(owner._track)
        owner._track = None
    ms = rules.time_ms(preset)
    if ms <= 0:
        if opening:
            owner.body._component_show()
        _land(owner, relayout)
        return
    shown = box.winfo_manager() == "pack"
    start = box.winfo_height() if shown else 0
    box.pack_propagate(False)
    box.configure(height=max(1, start))
    if not shown:
        owner.body._component_show()
    box.update_idletasks()
    end = _natural_height(box) if opening else 0
    first_angle = owner._angle
    last_angle = rules.OPEN_ANGLE if opening else 0.0

    def apply(values):
        progress = values["p"]
        box.configure(height=max(1, int(round(start + (end - start) * progress))))
        owner._angle = first_angle + (last_angle - first_angle) * progress
        _draw_chevron(head["chevron"], head["ink"], owner._angle)
        relayout(box)

    track = motion_layer.Track({"p": 0.0}, {"p": 1.0}, ms,
                               curve=rules.OPEN_CURVE if opening else rules.CLOSE_CURVE,
                               apply=apply, done=lambda: _land(owner, relayout))
    owner._track = track
    clock.add(track)
