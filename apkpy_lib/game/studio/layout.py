"""The Layout of a scene, in the Scenes page: the scene as the engine draws it before its first step, and over it
where each thing is. Drag a thing to move it: its scene.add(..., at=(x, y)) is written, one Ctrl+Z each.

"Screen" is the screen as a phone of the chosen shape shows it when the scene opens: the world through the camera,
and the interface (ui=True) at its corners. "World" is the world around, without the interface, to place what the
camera does not show at first; the dashed box is what the phone shows first.

The picture is drawn by the engine itself (apkpygame.desktop.Layout, its --layout mode): what is drawn here is what
the phone draws. The Studio only draws the boxes, the grid and the guides over it.
"""
import json
import os
import queue
import struct
import subprocess
import threading
import tkinter as tk
import types
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from ..compiler import app as app_reader
from ..compiler import bundle
from ..compiler.modules import Program
from ..compiler.reader import ANCHORS, Reader
from ..errors import GameError
from .source import Call
from .ui import ACCENT, LINE, MUTED, px

# (name, short side, long side) in pixels: the shapes of screens the picture can be
PHONES = (("Tall phone (20:9)", 1080, 2400), ("Phone (16:9)", 1080, 1920), ("Tablet (4:3)", 1536, 2048),
          ("The game's size", 0, 0))
GRIDS = ("off", "4", "8", "16", "32")
CORNERS = {tuple(v): k for k, v in ANCHORS.items()}
GUIDE = 6                   # pixels: an edge or a middle this close to another thing's snaps to it
DRAG = 3                    # pixels the mouse moves before a press is a drag
SELECTED = "#2f8cff"
GUIDE_COLOUR = "#ff3fb4"
GRID_ALPHA = 40             # of 255: the grid is seen over any picture, and the picture through it
HIT = 16                    # pixels: a thing smaller than this is picked up from a box this big around it
INTERFACE = ("TouchButton", "Joystick", "Button", "Icons", "Bar", "Panel", "Tabs", "Toggle", "Slider", "Keyboard",
             "ScrollList")


# ── the scene, as the Studio's code says (saved or not) ──────────────────────────────────────────────────────────

class LayoutReader(Reader):
    """game/main.py as the Studio has it, and which scene.add made each entity of each scene (a level's objects
    come from the add of its Tilemap)."""

    def __init__(self, code):
        program = Program(code.root)
        for source in code.sources.values():
            program.texts[source.rel] = source.text
        Reader.__init__(self, os.path.join(code.root, "game", "main.py"), code.root, program=program)
        self.made = {}              # scene name -> [(line of its scene.add, from a level)], one per root entity

    def scene_add(self, func, node, args, kwargs):
        scene = func.owner.model
        before = len(scene.entities)
        Reader.scene_add(self, func, node, args, kwargs)
        self.made.setdefault(scene.name, []).extend((node.lineno, n > 0) for n in range(len(scene.entities) - before))


def snapshot(code, folder):
    """Reads the game from the Studio's code and writes it, without its scripts, as a bundle in folder:
    (model, made). GameError when the code does not read."""
    r = LayoutReader(code)
    model = r.read()
    scripts = {s.name for s in model.scripts}

    def strip(e):
        e.components = [c for c in e.components if c.type not in scripts]      # nothing of the game's code runs
        for child in e.children:
            strip(child)

    for scene in model.scenes:
        for e in scene.entities:
            strip(e)
    try:
        app = app_reader.read(os.path.join(code.root, "writehere.py"))     # t("key") shows the app's words
    except GameError:
        app = None                  # the app's file does not read: its keys are shown, and Play says why
    cache = os.path.join(code.root, "build", "apkpygame", "cache")
    bundle.write(model, types.SimpleNamespace(root=code.root, bundle_dir=folder, cache_dir=cache), app)
    return model, r.made


# ── the engine that draws it ─────────────────────────────────────────────────────────────────────────────────────

def _exactly(stream, n):
    parts, left = [], n
    while left:
        part = stream.read(left)
        if not part:
            raise EOFError
        parts.append(part)
        left -= len(part)
    return b"".join(parts)


class LayoutEngine:
    """The engine in --layout mode: one process, started at the first picture. Answers come on a thread and wait in
    answers until Tk's thread takes them: (info, PIL image), or None when the engine has stopped."""

    def __init__(self, folder):
        self.folder = folder
        self.process = None
        self.answers = queue.Queue()
        self.asked = 0

    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self):
        if self.running():
            return
        from .. import engine
        from .._host import toolchain
        command = [toolchain().java, "-cp", engine.desktop_jar(), "apkpygame.desktop.Main", "--bundle", self.folder,
                   "--layout"]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, bufsize=0)
        threading.Thread(target=self.read, args=(self.process,), daemon=True).start()

    def ask(self, request):
        """Sends a request; its id, which its answer carries."""
        self.start()
        self.asked += 1
        line = json.dumps(dict(request, id=self.asked)) + "\n"
        self.process.stdin.write(line.encode("utf-8"))
        self.process.stdin.flush()
        return self.asked

    def read(self, process):
        out = process.stdout
        try:
            while True:
                if _exactly(out, 1) != b"L":
                    break
                n, = struct.unpack(">i", _exactly(out, 4))
                info = json.loads(_exactly(out, n).decode("utf-8"))
                w, h = struct.unpack(">ii", _exactly(out, 8))
                self.answers.put((info, Image.frombytes("RGBA", (w, h), _exactly(out, w * h * 4))))
        except (EOFError, OSError, ValueError):
            pass
        self.answers.put(None)

    def close(self):
        process, self.process = self.process, None
        if process is None or process.poll() is not None:
            return
        try:
            process.stdin.write(b"quit\n")
            process.stdin.flush()
            process.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            process.kill()


# ── where things are ─────────────────────────────────────────────────────────────────────────────────────────────

def phone_size(phone, game_size, landscape):
    """(width, height) in pixels of the screen the picture stands for."""
    _, short, long_ = PHONES[phone]
    if not short:
        w, h = game_size
        return (int(w), int(h)) if w and h else (360, 640)
    return (long_, short) if landscape else (short, long_)


def fitted(size, room, margin=16):
    """size scaled to fit room (keeping its shape), as whole pixels."""
    w, h = size
    k = min((room[0] - 2 * margin) / float(w), (room[1] - 2 * margin) / float(h))
    return max(1, int(round(w * k))), max(1, int(round(h * k)))


def units_per_pixel(info, thing):
    """How many game units one pixel of the picture is, for this thing (the interface is not zoomed)."""
    port = info["viewport"]
    zoom = 1.0 if thing.get("ui") else info["camera"]["zoom"]
    return 1.0 / (port["scale"] * zoom)


def to_world(info, x, y):
    """A point of the picture (pixels) to the world, through the camera of that picture."""
    port, cam = info["viewport"], info["camera"]
    s, z = port["scale"], cam["zoom"]
    return (cam["x"] + ((x - port["x"]) / s - port["width"] / 2) / z,
            cam["y"] + ((y - port["y"]) / s - port["height"] / 2) / z)


def to_picture(info, wx, wy):
    """A point of the world to the picture (pixels)."""
    port, cam = info["viewport"], info["camera"]
    s, z = port["scale"], cam["zoom"]
    return (port["x"] + s * (port["width"] / 2 + z * (wx - cam["x"])),
            port["y"] + s * (port["height"] / 2 + z * (wy - cam["y"])))


def to_screen(info, x, y, corner=(0, 0)):
    """A point of the picture to the screen's units, as at= of an interface thing kept to that corner."""
    port = info["viewport"]
    dw, dh = port["design"]
    return ((x - port["x"]) / port["scale"] - (port["width"] - dw) * corner[0],
            (y - port["y"]) / port["scale"] - (port["height"] - dh) * corner[1])


def corner_at(info, x, y):
    """The corner an interface thing put here keeps to on a longer phone: by thirds of the screen."""
    port = info["viewport"]
    u = ((x - port["x"]) / port["scale"]) / max(1e-9, port["width"])
    v = ((y - port["y"]) / port["scale"]) / max(1e-9, port["height"])
    third = lambda t: 0 if t < 1 / 3.0 else (1 if t > 2 / 3.0 else 0.5)
    return third(u), third(v)


def snap_to_guides(moving, others, limit=GUIDE):
    """moving and others are boxes (x0, y0, x1, y1). The shift (dx, dy) that lines one of moving's edges or middles
    up with another box's, if one is within limit pixels (else 0), and the lines to draw: [("x" or "y", where)]."""
    shifts, lines = [0, 0], []
    for axis, (a, b) in enumerate(((0, 2), (1, 3))):
        mine = (moving[a], (moving[a] + moving[b]) / 2.0, moving[b])
        best = None
        for box in others:
            for theirs in (box[a], (box[a] + box[b]) / 2.0, box[b]):
                for m in mine:
                    d = theirs - m
                    if abs(d) <= limit and (best is None or abs(d) < abs(best[0])):
                        best = (d, theirs)
        if best is not None:
            shifts[axis] = best[0]
            lines.append(("x" if axis == 0 else "y", best[1]))
    return shifts[0], shifts[1], lines


def number(v):
    """A coordinate as the code writes it: a whole number when it is one."""
    r = round(v)
    return str(int(r)) if abs(v - r) < 1e-6 else ("%.1f" % v)


# ── the view ─────────────────────────────────────────────────────────────────────────────────────────────────────

class LayoutView(tk.Frame):
    """The picture of one scene, with its things to pick up and move, and a panel: the chosen thing, and objects to
    add. page: the ScenesScreen (its code, its Settings, its redraw)."""

    def __init__(self, parent, page):
        tk.Frame.__init__(self, parent)
        self.page = page
        self.code = page.code
        self.folder = os.path.join(self.code.root, "build", "apkpygame", "layout")
        self.engine = LayoutEngine(self.folder)
        self.scene = None               # the scene's variable in game/main.py
        self.mode = tk.StringVar(value="screen")
        self.phone = tk.StringVar(value=PHONES[0][0])
        self.grid = tk.StringVar(value="8")
        self.on_screen = tk.BooleanVar(value=False)
        self.written = None             # the versions of the code the picture's bundle was written from
        self.problem = None
        self.model, self.made = None, {}
        self.things = []                # one per root entity: its answer, its add (or None) and if a level made it
        self.info = None                # the answer of the picture shown
        self.image = self.photo = None
        self.background = self.ghost = None     # while dragging: the scene without the thing, and the thing alone
        self.want = {}                  # purpose -> id of the request whose answer is awaited
        self.selected = None            # the add's key (("add", scene, n)) of the chosen thing
        self.drag = None
        self.adding = None
        self.world_camera = None        # [x, y, zoom] of the World picture
        self.pending = None
        self.message = ""
        self.build()
        self.after(40, self.poll)

    # ── the parts ──

    def build(self):
        bar = tk.Frame(self, padx=px(self, 8), pady=px(self, 5))
        bar.pack(fill="x")
        for value, text in (("screen", "Screen"), ("world", "World")):
            tk.Radiobutton(bar, text=text, value=value, variable=self.mode, indicatoron=False, padx=px(self, 10),
                           pady=px(self, 2), command=self.mode_changed).pack(side="left")
        tk.Label(bar, text="Shape", fg=MUTED).pack(side="left", padx=(px(self, 14), px(self, 4)))
        phones = ttk.Combobox(bar, state="readonly", width=19, textvariable=self.phone, values=[p[0] for p in PHONES])
        phones.pack(side="left")
        phones.bind("<<ComboboxSelected>>", lambda e: self.later())
        tk.Label(bar, text="Grid", fg=MUTED).pack(side="left", padx=(px(self, 14), px(self, 4)))
        grid = ttk.Combobox(bar, state="readonly", width=4, textvariable=self.grid, values=GRIDS)
        grid.pack(side="left")
        grid.bind("<<ComboboxSelected>>", lambda e: self.grid_changed())
        self.zoom_bar = tk.Frame(bar)
        tk.Button(self.zoom_bar, text="-", width=2, command=lambda: self.zoom(1 / 1.25)).pack(side="left")
        tk.Button(self.zoom_bar, text="+", width=2, command=lambda: self.zoom(1.25)).pack(side="left", padx=1)
        tk.Button(self.zoom_bar, text="All", command=self.fit_world).pack(side="left")
        body = tk.Frame(self)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg="#1b1e24", highlightthickness=0, takefocus=1)
        self.canvas.pack(side="left", fill="both", expand=True)
        tk.Frame(body, bg=LINE, width=1).pack(side="left", fill="y")
        self.panel = tk.Frame(body, width=px(self, 250), padx=px(self, 10), pady=px(self, 8))
        self.panel.pack(side="left", fill="y")
        self.panel.pack_propagate(False)
        self.status = tk.Label(self, text="", fg=MUTED, anchor="w", justify="left", padx=px(self, 8), pady=px(self, 3))
        self.status.pack(fill="x")
        c = self.canvas
        c.bind("<Configure>", lambda e: self.later())
        c.bind("<ButtonPress-1>", self.press)
        c.bind("<B1-Motion>", self.motion)
        c.bind("<ButtonRelease-1>", self.release)
        c.bind("<Motion>", self.hover)
        c.bind("<ButtonPress-3>", self.pan_start)
        c.bind("<B3-Motion>", self.pan)
        c.bind("<MouseWheel>", self.wheel)
        for key, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            c.bind("<KeyPress-%s>" % key, lambda e, dx=dx, dy=dy: self.nudge(dx, dy, e))
        c.bind("<Delete>", lambda e: self.remove())
        self.fill_panel()

    def mode_changed(self):
        if self.mode.get() == "world":
            self.zoom_bar.pack(side="left", padx=(px(self, 14), 0))
        else:
            self.zoom_bar.pack_forget()
        self.later()

    # ── the scene ──

    def show_scene(self, piece):
        """The scene of this @scene piece (or none), drawn again when its code changed."""
        name = piece.name if piece is not None else None
        if name != self.scene:
            self.scene, self.selected, self.world_camera, self.info = name, None, None, None
            self.things = []
        self.later()

    def later(self, ms=120):
        if self.pending is not None:
            self.after_cancel(self.pending)
        self.pending = self.after(ms, self.render)

    def versions(self):
        return tuple(sorted((rel, s.version) for rel, s in self.code.sources.items()))

    def scene_name(self):
        main = self.code.main
        return main.scene_names.get(self.scene, self.scene) if main is not None and self.scene else None

    def render(self):
        """Writes the scene again if its code changed, and asks the engine for the picture of the shown mode."""
        self.pending = None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.scene is None or w < 40 or h < 40 or not self.winfo_viewable():
            return
        if self.written != self.versions():
            if self.want:
                self.later(60)              # the engine is reading the last bundle: write when it has answered
                return
            try:
                self.model, self.made = snapshot(self.code, self.folder)
                self.problem = None
            except GameError as e:
                self.problem = str(e).strip().splitlines()[0] if str(e).strip() else e.code
                self.written = self.versions()
                self.draw()
                return
            except (OSError, ValueError) as e:
                self.problem = "The picture could not be made: %s" % e
                self.draw()
                return
            self.written = self.versions()
        if self.problem:
            self.draw()
            return
        try:
            self.want = {"picture": self.engine.ask(self.request(w, h))}
        except Exception as e:                          # no Java, no engine: said, the rest of the page works
            self.problem = "The picture needs the engine: %s" % e
            self.draw()

    def request(self, w, h, **extra):
        game = self.model
        landscape = game.orientation == "landscape" or game.size[0] > game.size[1]
        phone = PHONES[[p[0] for p in PHONES].index(self.phone.get())]
        r = {"scene": self.scene_name(), "phone": phone[1] or 1080}
        if self.mode.get() == "world":
            r.update(width=w, height=h, world=True)
            if self.world_camera is not None:
                r["camera"] = list(self.world_camera)
        else:
            pw, ph = fitted(phone_size(PHONES.index(phone), game.size, landscape), (w, h))
            r.update(width=pw, height=ph)
        r.update(extra)
        return r

    def poll(self):
        if not self.winfo_exists():
            return
        try:
            while True:
                answer = self.engine.answers.get_nowait()
                if answer is None:
                    self.want = {}
                    continue
                self.answered(*answer)
        except queue.Empty:
            pass
        self.after(40, self.poll)

    def answered(self, info, image):
        purpose = next((p for p, i in self.want.items() if i == info.get("id")), None)
        if purpose is None:
            return                      # an old answer: something newer was asked since
        del self.want[purpose]
        if info.get("error"):
            self.problem = info["error"].get("message", "the engine could not draw the scene")
            self.draw()
            return
        if purpose == "picture":
            self.problem = None
            self.info = info
            self.image = image
            self.photo = ImageTk.PhotoImage(self.with_grid(image))
            self.background = self.ghost = None
            if self.mode.get() == "world" and self.world_camera is None:
                cam = info["camera"]
                self.world_camera = [cam["x"], cam["y"], cam["zoom"]]
            self.match(info)
            if self.mode.get() == "world" and "start" not in self.want:
                self.want["start"] = self.engine.ask(self.request(10, 10, world=False, width=10, height=10))
            self.draw()
            self.fill_panel()
        elif purpose == "start":
            self.start_view = info              # where the camera is when the scene opens (for the dashed box)
            self.draw()
        elif purpose in ("background", "ghost") and self.drag is not None:
            setattr(self, purpose, ImageTk.PhotoImage(self.with_grid(image) if purpose == "background" else image))
            self.draw_drag()

    def match(self, info):
        """Each root entity of the answer, with the scene.add of the code that made it."""
        main = self.code.main
        adds = {main.lines.line_number(p.start): p for p in main.find("add", self.scene)}
        made = self.made.get(self.scene_name(), [])
        self.things = []
        for e in info.get("entities", []):
            line, from_level = made[e["i"]] if e["i"] < len(made) else (None, False)
            add = adds.get(line) if line is not None else None
            self.things.append({"e": e, "add": add, "level": from_level})

    # ── drawing ──

    def origin(self):
        if self.photo is None:
            return 0, 0
        return ((self.canvas.winfo_width() - self.photo.width()) // 2,
                (self.canvas.winfo_height() - self.photo.height()) // 2)

    def shown(self, thing):
        e = thing["e"]
        return not (self.mode.get() == "world" and e["ui"])

    def box(self, thing):
        """Its box on the canvas, or a small square at its origin when it draws nothing."""
        ox, oy = self.origin()
        e = thing["e"]
        if e.get("box"):
            x0, y0, x1, y1 = e["box"]
            return x0 + ox, y0 + oy, x1 + ox, y1 + oy
        if e.get("origin"):
            x, y = e["origin"]
            return x + ox - 5, y + oy - 5, x + ox + 5, y + oy + 5
        return None

    def chosen(self):
        for thing in self.things:
            if thing["add"] is not None and thing["add"].key == self.selected and not thing["level"]:
                return thing
        return None

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if self.photo is not None:
            ox, oy = self.origin()
            c.create_image(ox, oy, anchor="nw", image=self.photo, tags="picture")
            if self.mode.get() == "screen":
                c.create_rectangle(ox - 1, oy - 1, ox + self.photo.width(), oy + self.photo.height(), outline="#4a5060")
            if self.mode.get() == "world":
                self.draw_first_view()
            for thing in self.things:
                if not self.shown(thing):
                    continue
                b = self.box(thing)
                if b is not None and not thing["e"].get("box"):
                    c.create_rectangle(*b, outline="#9aa3b5", dash=(2, 2))          # draws nothing: its place
            self.draw_selection()
        if self.problem:
            c.create_rectangle(0, h - px(self, 26), w, h, fill="#3a1d1d", outline="")
            c.create_text(px(self, 8), h - px(self, 13), anchor="w", text=self.problem[:160], fill="#ffb4b4")
        elif self.photo is None and self.scene is not None:
            c.create_text(w // 2, h // 2, text="Drawing the scene...", fill="#9aa3b5")
        self.say()

    def grid_changed(self):
        if self.image is not None:
            self.photo = ImageTk.PhotoImage(self.with_grid(self.image))
        self.draw()

    def grid_lines(self, size):
        """([x...], [y...]) of the grid's lines in a picture of this size: every square of the grid, or every 2, 4...
        of them when they would be closer than 8 pixels."""
        step = self.grid.get()
        if step == "off" or self.info is None:
            return [], []
        step = float(step)
        port = self.info["viewport"]
        zoom = 1.0 if self.mode.get() == "screen" else self.info["camera"]["zoom"]
        while step * port["scale"] * zoom < 8:
            step *= 2
        if self.mode.get() == "screen":
            first = (port["x"], port["y"])
            area = self.area()
        else:
            wx, wy = to_world(self.info, 0, 0)
            first = to_picture(self.info, (wx // step) * step, (wy // step) * step)
            area = (0, 0, size[0], size[1])
        each = step * port["scale"] * zoom
        out = []
        for axis in (0, 1):
            at, lines = first[axis], []
            while at <= area[axis + 2] + 0.5:
                if at >= area[axis] - 0.5:
                    lines.append(int(round(at)))
                at += each
            out.append(lines)
        return out[0], out[1]

    def area(self):
        """(x0, y0, x1, y1): the game's part of the picture, without the bars of scale="fit"."""
        port = self.info["viewport"]
        return (port["x"], port["y"], port["x"] + port["width"] * port["scale"],
                port["y"] + port["height"] * port["scale"])

    def with_grid(self, image):
        xs, ys = self.grid_lines(image.size)
        if not xs and not ys:
            return image
        over = Image.new("RGBA", image.size, (0, 0, 0, 0))
        pen = ImageDraw.Draw(over)
        x0, y0, x1, y1 = self.area() if self.mode.get() == "screen" else (0, 0) + image.size
        for x in xs:
            pen.line([(x, y0), (x, y1)], fill=(255, 255, 255, GRID_ALPHA))
        for y in ys:
            pen.line([(x0, y), (x1, y)], fill=(255, 255, 255, GRID_ALPHA))
        return Image.alpha_composite(image.convert("RGBA"), over)

    def draw_first_view(self):
        """World: the dashed box of what the phone shows when the scene opens."""
        start = getattr(self, "start_view", None)
        if start is None or self.info is None:
            return
        port, cam = start["viewport"], start["camera"]
        half_w, half_h = port["width"] / 2 / cam["zoom"], port["height"] / 2 / cam["zoom"]
        ox, oy = self.origin()
        x0, y0 = to_picture(self.info, cam["x"] - half_w, cam["y"] - half_h)
        x1, y1 = to_picture(self.info, cam["x"] + half_w, cam["y"] + half_h)
        self.canvas.create_rectangle(ox + x0, oy + y0, ox + x1, oy + y1, outline="#ffffff", dash=(6, 4), width=2)
        self.canvas.create_text(ox + x0 + 4, oy + y0 + 4, anchor="nw", text="the phone shows this first",
                                fill="#ffffff")

    def draw_selection(self):
        thing = self.chosen()
        if thing is None or not self.shown(thing):
            return
        b = self.box(thing)
        if b is None:
            return
        self.canvas.create_rectangle(b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1, outline=SELECTED, width=2, tags="chosen")
        self.canvas.create_text(b[0], b[1] - 3, anchor="sw", text=thing["e"]["name"], fill=SELECTED, tags="chosen")

    def say(self, text=None):
        if text is not None:
            self.message = text
        port = self.info["viewport"] if self.info else None
        size = ""
        if port and self.mode.get() == "screen":
            size = "This shape shows %s x %s units (the game is %s x %s).  " % (
                number(port["width"]), number(port["height"]), number(port["design"][0]), number(port["design"][1]))
        self.status.config(text=size + self.message)

    # ── picking up and moving ──

    def thing_at(self, x, y):
        """The thing under (x, y) on the canvas: the smallest box that holds it (a coin over the grass)."""
        best = None
        for thing in self.things:
            if not self.shown(thing):
                continue
            b = self.box(thing)
            if b is None:
                continue
            gx, gy = max(2, (HIT - (b[2] - b[0])) / 2.0), max(2, (HIT - (b[3] - b[1])) / 2.0)
            if not (b[0] - gx <= x <= b[2] + gx and b[1] - gy <= y <= b[3] + gy):
                continue
            area = (b[2] - b[0]) * (b[3] - b[1])
            if best is None or area <= best[0]:
                best = (area, thing)
        return best[1] if best else None

    def add_of(self, thing):
        """Its scene.add as the code is now. The picture's answer is older than the last change until the next one
        comes: a piece read before a change still says the at= it had (two arrows in a row moved it once)."""
        add = thing["add"]
        return self.code.main.piece_of(add.key) if add is not None and self.code.main is not None else None

    def anchor_of(self, thing):
        add = self.add_of(thing)
        anchor = add.call.get("anchor") if add is not None else None
        if anchor is not None and anchor.kind == "literal" and anchor.value in ANCHORS:
            return ANCHORS[anchor.value]
        return [0, 0] if add is not None else (thing["e"].get("anchor") or [0, 0])

    def movable(self, thing):
        """None when it can be moved here, else why not."""
        if thing["level"]:
            return "%s is an object of the level: move it in Levels." % thing["e"]["name"]
        add = self.add_of(thing)
        if add is None:
            return "%s is not added by a line of game/main.py that the Studio can change." % thing["e"]["name"]
        at = add.call.get("at")
        if at is not None and (at.kind != "literal" or not isinstance(at.value, (tuple, list))):
            return "%s: at=%s is worked out in the code; change it there, or in Settings." % (thing["e"]["name"], at.text)
        if self.info and self.info.get("kind") == "2.5d" and not thing["e"]["ui"]:
            return "2.5D: things in the world are placed in Settings (x, y, elevation); things on the screen move here."
        return None

    def current_at(self, thing):
        add = self.add_of(thing)
        at = add.call.get("at") if add is not None else None
        if at is not None and at.kind == "literal":
            return list(at.value)
        return [thing["e"]["x"], thing["e"]["y"]]

    def press(self, event):
        self.canvas.focus_set()
        thing = self.thing_at(event.x, event.y)
        self.drag = None
        if thing is None:
            self.selected = None
            self.draw()
            self.fill_panel()
            return
        self.selected = thing["add"].key if thing["add"] is not None else None
        why = self.movable(thing)
        self.draw()
        self.fill_panel(thing)
        if why:
            self.say(why)
            return
        self.say("Drag to move it; the arrow keys move it one unit (Shift: one square of the grid).")
        self.drag = {"thing": thing, "x": event.x, "y": event.y, "at": self.current_at(thing), "moved": False,
                     "per": units_per_pixel(self.info, thing["e"]), "box": self.box(thing), "dx": 0, "dy": 0,
                     "lines": []}

    def motion(self, event):
        d = self.drag
        if d is None:
            return
        dx, dy = event.x - d["x"], event.y - d["y"]
        if not d["moved"]:
            if abs(dx) < DRAG and abs(dy) < DRAG:
                return
            d["moved"] = True
            i = d["thing"]["e"]["i"]
            w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
            base = self.request(w, h)
            self.want["background"] = self.engine.ask(dict(base, hide=[i]))
            self.want["ghost"] = self.engine.ask(dict(base, only=i))
        b = d["box"]
        others = self.guides(d["thing"])
        gx, gy, lines = snap_to_guides((b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy), others)
        at = d["at"]
        per = d["per"]
        step = 0 if self.grid.get() == "off" else float(self.grid.get())
        nx, ny = at[0] + (dx + gx) * per, at[1] + (dy + gy) * per
        if step and not any(l[0] == "x" for l in lines):
            nx = round(nx / step) * step
        if step and not any(l[0] == "y" for l in lines):
            ny = round(ny / step) * step
        nx, ny = round(nx), round(ny)
        d["new"] = (nx, ny)
        d["dx"], d["dy"] = (nx - at[0]) / per, (ny - at[1]) / per
        d["lines"] = lines
        self.draw_drag()
        self.say("at=(%s, %s)" % (number(nx), number(ny)))

    def guides(self, moving):
        """The boxes a moved thing lines up with: the others (not a background that covers the whole picture), and
        on the Screen, the screen's edges and middle."""
        if self.photo is None:
            return []
        ox, oy = self.origin()
        picture = (ox, oy, ox + self.photo.width(), oy + self.photo.height())
        out = []
        for t in self.things:
            if t is moving or not self.shown(t):
                continue
            b = self.box(t)
            if b is None or (b[0] <= picture[0] and b[1] <= picture[1] and b[2] >= picture[2] and b[3] >= picture[3]):
                continue
            out.append(b)
        if self.mode.get() == "screen":
            out.append(picture)
        return out

    def draw_drag(self):
        d = self.drag
        if d is None or not d["moved"]:
            return
        c = self.canvas
        ox, oy = self.origin()
        if self.background is not None:
            c.delete("picture")
            c.create_image(ox, oy, anchor="nw", image=self.background, tags="picture")
            c.tag_lower("picture")
        c.delete("moving")
        c.delete("chosen")
        if self.ghost is not None:
            c.create_image(ox + d["dx"], oy + d["dy"], anchor="nw", image=self.ghost, tags="moving")
        b = d["box"]
        c.create_rectangle(b[0] + d["dx"] - 1, b[1] + d["dy"] - 1, b[2] + d["dx"] + 1, b[3] + d["dy"] + 1,
                           outline=SELECTED, width=2, tags="moving")
        w, h = c.winfo_width(), c.winfo_height()
        for axis, where in d["lines"]:
            if axis == "x":
                c.create_line(where, 0, where, h, fill=GUIDE_COLOUR, tags="moving")
            else:
                c.create_line(0, where, w, where, fill=GUIDE_COLOUR, tags="moving")

    def release(self, event):
        d, self.drag = self.drag, None
        self.want.pop("background", None)
        self.want.pop("ghost", None)
        if d is None or not d["moved"] or "new" not in d:
            self.draw()
            return
        if tuple(d["new"]) != tuple(d["at"][:2]):
            self.write_at(d["thing"], d["new"])
        else:
            self.draw()

    def write_at(self, thing, xy, merge=None):
        add = self.add_of(thing)
        at = add.call.get("at")
        rest = list(at.value[2:]) if at is not None and at.kind == "literal" else []
        text = "(%s)" % ", ".join(number(v) for v in list(xy) + rest)
        self.code.main.set_arg(add.call, "at", text, merge=merge)
        self.page.touched("scenes")
        self.selected = add.key
        self.say("%s at=%s. Ctrl+Z puts it back." % (thing["e"]["name"], text))
        self.page.redraw()

    def nudge(self, dx, dy, event):
        thing = self.chosen()
        if thing is None or self.movable(thing):
            return
        step = 1
        if event.state & 0x1:
            step = 10 if self.grid.get() == "off" else int(self.grid.get())
        at = self.current_at(thing)
        self.write_at(thing, (at[0] + dx * step, at[1] + dy * step), merge=("nudge", thing["add"].key))

    def remove(self):
        thing = self.chosen()
        add = self.add_of(thing) if thing is not None else None
        if add is None:
            return
        self.code.main.remove_piece(add)
        self.page.touched("scenes")
        self.selected = None
        self.say("Took %s out of the scene. Ctrl+Z puts it back." % thing["e"]["name"])
        self.page.redraw()

    def hover(self, event):
        if self.drag is not None:
            return
        self.canvas.delete("hover")
        thing = self.thing_at(event.x, event.y)
        if thing is not None and thing is not self.chosen():
            b = self.box(thing)
            self.canvas.create_rectangle(*b, outline="#ffffff", tags="hover")

    # ── the World's camera ──

    def zoom(self, k, at=None):
        if self.mode.get() != "world" or self.world_camera is None:
            return
        self.world_camera[2] = max(0.05, min(16.0, self.world_camera[2] * k))
        self.later(30)

    def fit_world(self):
        """The whole world in the picture: everything in it, or the camera's bounds."""
        if self.info is None or self.model is None:
            return
        boxes = []
        ox, oy = self.origin()
        for thing in self.things:
            e = thing["e"]
            if e["ui"] or not e.get("box"):
                continue
            x0, y0 = to_world(self.info, e["box"][0], e["box"][1])
            x1, y1 = to_world(self.info, e["box"][2], e["box"][3])
            if (x1 - x0) < 20000 and (y1 - y0) < 20000:
                boxes.append((x0, y0, x1, y1))
        if not boxes:
            return
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        port = self.info["viewport"]
        zoom = min(port["width"] / max(1.0, x1 - x0), port["height"] / max(1.0, y1 - y0)) * 0.92
        self.world_camera = [(x0 + x1) / 2, (y0 + y1) / 2, zoom]
        self.later(30)

    def pan_start(self, event):
        self.panning = (event.x, event.y)

    def pan(self, event):
        if self.mode.get() != "world" or self.world_camera is None or self.info is None:
            return
        x, y = self.panning
        per = 1.0 / (self.info["viewport"]["scale"] * self.world_camera[2])
        self.world_camera[0] -= (event.x - x) * per
        self.world_camera[1] -= (event.y - y) * per
        self.panning = (event.x, event.y)
        self.later(20)

    def wheel(self, event):
        self.zoom(1.15 if event.delta > 0 else 1 / 1.15)

    # ── the panel ──

    def fill_panel(self, thing=None):
        for child in self.panel.winfo_children():
            child.destroy()
        p = self.panel
        thing = thing or self.chosen()
        if thing is None:
            tk.Label(p, text="Click a thing to choose it.", fg=MUTED, wraplength=px(self, 220), justify="left").pack(anchor="w")
        else:
            self.thing_panel(p, thing)
        tk.Frame(p, bg=LINE, height=1).pack(fill="x", pady=px(self, 10))
        self.add_panel(p)

    def thing_panel(self, p, thing):
        e, add = thing["e"], self.add_of(thing)
        tk.Label(p, text=e["name"], font=("", 12, "bold")).pack(anchor="w")
        call = add.call.get(0) if add is not None else None
        made = "an object of the level" if thing["level"] else (
            "%s()" % call.func if isinstance(call, Call) and call.func != "Entity" else "written in the scene")
        tk.Label(p, text=("on the screen, " if e["ui"] else "in the world, ") + made, fg=MUTED).pack(anchor="w")
        why = self.movable(thing)
        row = tk.Frame(p)
        row.pack(anchor="w", pady=(px(self, 6), 0))
        tk.Label(row, text="At").pack(side="left")
        at = self.current_at(thing) if add is not None else [e["x"], e["y"]]
        boxes = []
        for v in at[:2]:
            entry = tk.Entry(row, width=6)
            entry.insert(0, number(v))
            entry.pack(side="left", padx=(px(self, 4), 0))
            boxes.append(entry)
            if why:
                entry.configure(state="disabled")

        def typed(event=None):
            try:
                xy = (float(boxes[0].get()), float(boxes[1].get()))
            except ValueError:
                return
            self.write_at(thing, xy)

        for entry in boxes:
            entry.bind("<Return>", typed)
        if e["ui"] and add is not None and not why:
            row = tk.Frame(p)
            row.pack(anchor="w", pady=(px(self, 4), 0))
            tk.Label(row, text="Corner").pack(side="left")
            corner = ttk.Combobox(row, state="readonly", width=12, values=list(ANCHORS))
            corner.set(CORNERS.get(tuple(self.anchor_of(thing)), "top-left"))
            corner.pack(side="left", padx=(px(self, 4), 0))
            corner.bind("<<ComboboxSelected>>", lambda ev: self.set_corner(thing, corner.get()))
            if self.model is not None and self.model.scale != "expand":
                tk.Label(p, text='The corner counts when the game\'s scaling is "expand".', fg=MUTED,
                         wraplength=px(self, 220), justify="left").pack(anchor="w")
        links = tk.Frame(p)
        links.pack(anchor="w", pady=(px(self, 8), 0))
        if add is not None and isinstance(call, Call) and call.func != "Entity":
            name = call.func
            link = tk.Label(links, text="Open the object", fg=ACCENT, cursor="hand2")
            link.pack(anchor="w")
            link.bind("<Button-1>", lambda ev: self.page.shell.go("objects", name))
        if add is not None:
            link = tk.Label(links, text="Its settings", fg=ACCENT, cursor="hand2")
            link.pack(anchor="w")
            link.bind("<Button-1>", lambda ev: self.page.open_settings(add.key))
        if why:
            tk.Label(p, text=why, fg=MUTED, wraplength=px(self, 220), justify="left").pack(anchor="w", pady=(px(self, 6), 0))

    def set_corner(self, thing, name):
        """The corner it keeps to; it stays where it is on this picture (its at= changes with it)."""
        add = self.add_of(thing)
        new = ANCHORS[name]
        old = self.anchor_of(thing)
        port = self.info["viewport"]
        dw, dh = port["design"]
        at = self.current_at(thing)
        x = at[0] + (port["width"] - dw) * (old[0] - new[0])
        y = at[1] + (port["height"] - dh) * (old[1] - new[1])
        main = self.code.main
        with main.one_step():
            if name == "top-left":
                if add.call.get("anchor") is not None:
                    main.remove_arg(add.call, "anchor")
            else:
                main.set_arg(add.call, "anchor", '"%s"' % name)
            fresh = main.piece_of(add.key)
            rest = list(at[2:])
            main.set_arg(fresh.call, "at", "(%s)" % ", ".join(number(v) for v in [x, y] + rest))
        self.page.touched("scenes")
        self.say("%s keeps to the %s. Ctrl+Z puts it back." % (thing["e"]["name"], name))
        self.page.redraw()

    def add_panel(self, p):
        tk.Label(p, text="Add to the scene", font=("", 11, "bold")).pack(anchor="w")
        tk.Label(p, text="Drag an object onto the picture, or double-click it.", fg=MUTED, wraplength=px(self, 220),
                 justify="left").pack(anchor="w")
        tk.Checkbutton(p, text="On the screen (interface)", variable=self.on_screen).pack(anchor="w")
        self.objects = tk.Listbox(p, activestyle="none", exportselection=False, height=10)
        self.objects.pack(fill="both", expand=True, pady=(px(self, 4), 0))
        self.prefabs = []
        for _, piece in self.code.prefabs():
            needs = [f.name for f in piece.params if f.default is None]
            self.prefabs.append((piece.name, needs))
            self.objects.insert("end", piece.name + ("  (needs %s)" % ", ".join(needs) if needs else ""))
            if needs:
                self.objects.itemconfig("end", fg=MUTED)
        self.objects.bind("<ButtonPress-1>", self.add_press)
        self.objects.bind("<ButtonRelease-1>", self.add_release)
        self.objects.bind("<Double-Button-1>", lambda e: self.add_here(None))

    def add_press(self, event):
        i = self.objects.nearest(event.y)
        self.adding = i if 0 <= i < len(self.prefabs) else None

    def add_release(self, event):
        i, self.adding = self.adding, None
        if i is None:
            return
        target = self.winfo_containing(event.x_root, event.y_root)
        if target is self.canvas:
            self.add_here((event.x_root - self.canvas.winfo_rootx(), event.y_root - self.canvas.winfo_rooty()), i)

    def add_here(self, point, i=None):
        """The chosen object into this scene, where it was dropped (or the middle of the picture)."""
        if i is None:
            chosen = self.objects.curselection()
            if not chosen:
                return
            i = chosen[0]
        name, needs = self.prefabs[i]
        if needs:
            self.say("%s needs %s: add it from Settings, where its call can be written." % (name, ", ".join(needs)))
            return
        if self.info is None or self.photo is None:
            return
        ox, oy = self.origin()
        if point is None:
            point = (ox + self.photo.width() // 2, oy + self.photo.height() // 2)
        x, y = point[0] - ox, point[1] - oy
        main = self.code.main
        extra = ""
        if self.on_screen.get() and self.mode.get() == "screen":
            corner = corner_at(self.info, x, y) if self.model.scale == "expand" else (0, 0)
            at = to_screen(self.info, x, y, corner)
            extra = ", ui=True" + (', anchor="%s"' % CORNERS[corner] if corner != (0, 0) else "")
        else:
            at = to_world(self.info, x, y)
            step = 0 if self.grid.get() == "off" else float(self.grid.get())
            if step:
                at = (round(at[0] / step) * step, round(at[1] / step) * step)
        text = "%s.add(%s(), at=(%s, %s)%s)" % (self.scene, name, number(round(at[0])), number(round(at[1])), extra)
        adds = main.find("add", self.scene)
        scene = main.first("scene", self.scene)
        main.add_statement(text, after=adds[-1] if adds else scene, blank_lines=0 if adds else 1)
        self.page.touched("scenes")
        added = main.find("add", self.scene)
        self.selected = added[-1].key if added else None
        self.say("Added %s. Ctrl+Z takes it out." % name)
        self.page.redraw()

    def close(self):
        self.engine.close()
