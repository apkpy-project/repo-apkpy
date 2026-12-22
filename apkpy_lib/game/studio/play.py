"""The Play section of the Studio: the real game, built from the saved files and run inside the Studio's window,
the same engine as on the phone. For testing it: pause, one step at a time, slower, the colliders drawn, the
variables seen and changed while it runs, and a new run each time the game's files are saved.

By Ruben Rego (the monster-rpg template's Studio), shared by every game's Studio.
"""
import os
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk

from .ui import ACCENT, BAD, MUTED, px

FIRST = "(its first scene)"
BUILD = ("import sys; from apkpy_lib.game.build import bundle_only; from apkpy_lib.game.project import Project; "
         "bundle_only(Project('.'))")
SPEEDS = (("1x", 1.0), ("1/2", 0.5), ("1/4", 0.25), ("2x", 2.0))
WATCH_SAVES_MS = 600             # how often the game's files are looked at, for "Start again when saved"
LIT_SECONDS = 0.6                # a variable that changed stays in colour this long (while the game runs)
SKIP = {"build", "dist", "backups", "__pycache__"}
MOST_FILES = 3000


def scene_names(root):
    """The scenes game/main.py declares, in its order."""
    try:
        with open(os.path.join(root, "game", "main.py"), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    return re.findall(r'\bgame\.scene\(\s*["\']([\w.-]+)["\']', text)


def files_stamp(root):
    """(path, size, time) of what the game is built from: its folder, but not the build, the Studio's copies,
    hidden folders or made APKs (the game's own saves are in build). Saving any of them changes it."""
    out = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP)
        for name in sorted(files):
            if name.startswith(".") or name.endswith((".apk", ".aab", ".pyc")):
                continue
            path = os.path.join(folder, name)
            try:
                st = os.stat(path)
            except OSError:
                continue
            out.append((path, st.st_size, st.st_mtime_ns))
            if len(out) >= MOST_FILES:
                return tuple(out)
    return tuple(out)


def number_text(v):
    """A variable as the game writes it: 3, not 3.0."""
    v = float(v)
    if v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    return ("%.4f" % v).rstrip("0").rstrip(".")


class GameScreen(tk.Frame):
    """The real game, inside this window."""

    HINT = "Click the game first. Arrow keys and space play, Esc is the phone's Back, the mouse is a finger."
    PLAYING = "Playing. " + HINT

    def __init__(self, parent, shell):
        tk.Frame.__init__(self, parent)
        self.shell = shell
        self.game = None
        self.builder = None
        self.pending = None
        self.last_scene = None              # what Play last started ("": the first scene): a save starts it again
        self.stamp = None                   # the game's files when it was built
        self.paused = False
        self.rows = {}                      # variable -> its row in the list
        self.lit = {}                       # variable -> when it last changed
        self.editor = None
        top = tk.Frame(self, pady=px(self, 4), padx=px(self, 6))
        top.pack(fill="x")
        self.build_buttons(top)
        self.status = tk.Label(top, text=self.HINT, fg=MUTED, anchor="w")
        self.status.pack(side="left", padx=px(self, 8))
        self.build_test_bar()
        body = tk.Frame(self)
        body.pack(fill="both", expand=True)
        self.build_side(body)
        self.area = tk.Frame(body, bg="#111318")
        self.area.pack(side="left", fill="both", expand=True)
        self.set_running(False)
        self.after(WATCH_SAVES_MS, self.watch_saves)

    def build_buttons(self, top):
        tk.Button(top, text="Play", command=self.play_from_start).pack(side="left", padx=1)
        tk.Label(top, text="from", fg=MUTED).pack(side="left", padx=(px(self, 6), px(self, 2)))
        self.scene_box = ttk.Combobox(top, state="readonly", width=16, postcommand=self.fill_scenes)
        self.scene_box.pack(side="left")
        self.fill_scenes()
        self.scene_box.set(FIRST)
        tk.Button(top, text="Stop", command=self.stop_pressed).pack(side="left", padx=(px(self, 6), 1))

    def build_test_bar(self):
        """Pause, Step, the speed, the colliders, and starting again when saved."""
        bar = tk.Frame(self, padx=px(self, 6))
        bar.pack(fill="x", pady=(0, px(self, 4)))
        self.pause_button = tk.Button(bar, text="Pause", width=8, command=self.toggle_pause)
        self.pause_button.pack(side="left", padx=1)
        self.step_button = tk.Button(bar, text="Step", command=self.step)
        self.step_button.pack(side="left", padx=1)
        tk.Label(bar, text="Speed", fg=MUTED).pack(side="left", padx=(px(self, 10), px(self, 2)))
        self.speed_box = ttk.Combobox(bar, state="readonly", width=4, values=[name for name, _ in SPEEDS])
        self.speed_box.set(SPEEDS[0][0])
        self.speed_box.bind("<<ComboboxSelected>>", lambda e: self.set_speed())
        self.speed_box.pack(side="left")
        self.colliders = tk.BooleanVar(self, False)
        ttk.Checkbutton(bar, text="Show colliders", variable=self.colliders, command=self.show_colliders).pack(
            side="left", padx=(px(self, 12), 0))
        self.again = tk.BooleanVar(self, False)
        ttk.Checkbutton(bar, text="Start again when saved", variable=self.again).pack(side="left", padx=(px(self, 12), 0))

    def build_side(self, body):
        """What is going on, and the game's variables (a value can be changed while it runs)."""
        side = tk.Frame(body, padx=px(self, 8), pady=px(self, 6), width=px(self, 230))
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="Now", font=("", 10, "bold"), anchor="w").pack(fill="x")
        self.now = tk.Label(side, text="Not playing.", fg=MUTED, anchor="w", justify="left")
        self.now.pack(fill="x")
        tk.Label(side, text="Variables", font=("", 10, "bold"), anchor="w").pack(fill="x", pady=(px(self, 10), px(self, 2)))
        holder = tk.Frame(side)
        holder.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(holder, columns=("name", "value"), show="headings", selectmode="browse")
        self.tree.heading("name", text="Name", anchor="w")
        self.tree.heading("value", text="Value", anchor="w")
        self.tree.column("name", width=px(self, 120), anchor="w")
        self.tree.column("value", width=px(self, 80), anchor="w")
        self.tree.tag_configure("new", foreground=ACCENT)
        scroll = ttk.Scrollbar(holder, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", self.edit_value)
        self.tree.bind("<Return>", self.edit_value)
        tk.Label(side, text="Double-click a value to change it while the game runs.", fg=MUTED, anchor="w",
                 justify="left", wraplength=px(self, 210)).pack(fill="x", pady=(px(self, 4), 0))

    def fill_scenes(self):
        self.scene_box.configure(values=[FIRST] + scene_names(self.shell.project.root))

    def play_from_start(self):
        chosen = self.scene_box.get() if hasattr(self, "scene_box") else FIRST
        self.start("" if chosen in ("", FIRST) else chosen)

    def start(self, scene):
        """Saves, builds in the background, and then opens the game here. scene "" is the game's first scene."""
        self.stop()
        self.shell.save_all()
        self.last_scene = scene
        self.stamp = files_stamp(self.shell.project.root)
        if self.shell.has_map_problem():
            self.status.config(text="Fix the problem at the bottom first.", fg=BAD)
            return
        self.status.config(text="Building...", fg=MUTED)
        self.pending = scene
        self.builder = subprocess.Popen([sys.executable, "-c", BUILD], cwd=self.shell.project.root, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, errors="replace")
        self.after(100, self.watch_build)

    def watch_build(self):
        if self.builder is None:
            return
        if self.builder.poll() is None:
            self.after(100, self.watch_build)
            return
        said = self.builder.stdout.read()
        code, self.builder = self.builder.returncode, None
        if code:
            lines = [l.strip() for l in said.strip().splitlines() if l.strip()]
            told = next((i for i, l in enumerate(lines) if l.startswith("APKPY ")), None)
            words = " ".join(lines[told:told + 2]) if told is not None else (lines[-1] if lines else "The build failed.")
            self.status.config(text=words[:160], fg=BAD)
            return
        self.open_game(self.pending)

    def open_game(self, scene):
        from apkpy_lib.game import desktop
        from apkpy_lib.game.embedded import EmbeddedGame
        from apkpy_lib.game.project import Project
        desktop._config.update({"bundle": None, "store": None, "project": Project(self.shell.project.root)})
        command = desktop.command(scene, "{}", "--parent-pipe")
        bundle = command[command.index("--bundle") + 1]
        self.update_idletasks()
        self.clear_vars()
        self.game = EmbeddedGame(self.area, lambda w, h: command + ["--embed", "%dx%d" % (w, h)], bundle, self.ended)
        self.game.on_watch = self.show_state
        self.game.send("watch on")
        if self.colliders.get():
            self.game.send("colliders on")
        if self.speed() != 1:
            self.game.send("speed %g" % self.speed())
        self.set_running(True)
        self.status.config(text=self.PLAYING, fg=MUTED)

    def ended(self, value):
        if '"suspended":true' not in value:
            self.set_running(False)
        self.status.config(text="The game ended.", fg=MUTED)

    def stop_pressed(self):
        """Stop: and a save does not start it again."""
        self.last_scene = None
        self.stop()

    def stop(self):
        self.pending = None
        if self.builder is not None and self.builder.poll() is None:
            self.builder.kill()
        self.builder = None
        self.cancel_edit()
        if self.game is not None:
            game, self.game = self.game, None
            try:
                game.close()
            except (tk.TclError, OSError):
                pass
            if game.label.winfo_exists():
                game.label.destroy()
        for child in self.area.winfo_children():          # an error shown where the game was
            child.destroy()
        self.set_running(False)

    def reload(self):
        if hasattr(self, "scene_box"):
            self.fill_scenes()

    # ── testing ──────────────────────────────────────────────────────────────

    def playing(self):
        return self.game is not None and self.game.alive()

    def set_running(self, running):
        self.paused = False
        self.pause_button.config(text="Pause", state="normal" if running else "disabled")
        self.step_button.config(state="normal" if running else "disabled")
        if not running and self.now.cget("text") != "Not playing.":
            self.now.config(text=self.now.cget("text").split("\n")[0] + "\nNot playing.")

    def focus_game(self):
        if self.game is not None and self.game.label.winfo_exists():
            self.game.label.focus_set()

    def toggle_pause(self):
        if not self.playing():
            return
        self.paused = not self.paused
        self.game.send("pause" if self.paused else "play")
        self.pause_button.config(text="Resume" if self.paused else "Pause")
        self.focus_game()

    def step(self):
        """One step of the game (1/60 s), paused before and after."""
        if not self.playing():
            return
        self.paused = True
        self.pause_button.config(text="Resume")
        self.game.send("step")
        self.focus_game()

    def speed(self):
        return dict(SPEEDS).get(self.speed_box.get(), 1.0)

    def set_speed(self):
        if self.playing():
            self.game.send("speed %g" % self.speed())
        self.focus_game()

    def show_colliders(self):
        if self.playing():
            self.game.send("colliders " + ("on" if self.colliders.get() else "off"))
        self.focus_game()

    def show_state(self, state):
        """What the engine says is going on (a few times a second, and after each step)."""
        if self.game is None:
            return
        paused = bool(state.get("paused"))
        if paused != self.paused:
            self.paused = paused
            self.pause_button.config(text="Resume" if paused else "Pause")
        lines = ["Scene: %s" % (state.get("scene") or "?")]
        if paused:
            lines.append("Paused at step %d" % state.get("step", 0))
        else:
            lines.append("Step %d, %d fps, %d things" % (state.get("step", 0), state.get("fps", 0), state.get("entities", 0)))
        self.now.config(text="\n".join(lines))
        self.show_vars(state.get("vars") or {}, paused)

    def show_vars(self, values, paused):
        now = time.monotonic()
        changed = set()
        for name, value in values.items():
            text = number_text(value)
            row = self.rows.get(name)
            if row is None:
                at = sum(1 for other in self.rows if other.lower() < name.lower())       # in a-z order
                self.rows[name] = self.tree.insert("", at, values=(name, text))
            elif self.tree.set(row, "value") != text:
                self.tree.set(row, "value", text)
                changed.add(name)
        if paused:                                         # paused: what the last step changed
            self.lit = {name: now for name in changed}
        else:
            self.lit.update((name, now) for name in changed)
            self.lit = {name: at for name, at in self.lit.items() if now - at < LIT_SECONDS}
        for name, row in self.rows.items():
            self.tree.item(row, tags=("new",) if name in self.lit else ())

    def clear_vars(self):
        self.cancel_edit()
        self.tree.delete(*self.tree.get_children())
        self.rows, self.lit = {}, {}

    def edit_value(self, e):
        row = self.tree.identify_row(e.y) if e.type == tk.EventType.ButtonPress else self.tree.focus()
        if not row:
            return
        name = self.tree.set(row, "name")
        if not self.playing() or any(c.isspace() for c in name):
            return
        self.cancel_edit()
        self.tree.see(row)
        self.tree.update_idletasks()
        box = self.tree.bbox(row, "value")
        if not box:
            return
        x, y, w, h = box
        entry = self.editor = tk.Entry(self.tree, relief="solid", bd=1)
        entry.insert(0, self.tree.set(row, "value"))
        entry.select_range(0, "end")
        entry.place(x=x, y=y, width=w, height=h)
        entry.focus_set()
        entry.bind("<Return>", lambda ev: self.finish_edit(name))
        entry.bind("<KP_Enter>", lambda ev: self.finish_edit(name))
        entry.bind("<Escape>", lambda ev: self.cancel_edit())
        entry.bind("<FocusOut>", lambda ev: self.cancel_edit())
        return "break"

    def finish_edit(self, name):
        entry = self.editor
        if entry is None:
            return
        try:
            value = float(entry.get().strip().replace(",", "."))
        except ValueError:
            entry.config(bg="#ffe0e0")
            return "break"
        if value != value or value in (float("inf"), float("-inf")):
            entry.config(bg="#ffe0e0")
            return "break"
        if self.playing():
            self.game.send("var %s %r" % (name, value))
        self.cancel_edit()
        self.focus_game()
        return "break"

    def cancel_edit(self):
        if self.editor is not None:
            editor, self.editor = self.editor, None
            if editor.winfo_exists():
                editor.destroy()

    def watch_saves(self):
        """Start again when saved: a file of the game changed (saved here or in another editor) since it was built."""
        try:
            if self.again.get() and self.last_scene is not None and self.builder is None and self.winfo_ismapped():
                stamp = files_stamp(self.shell.project.root)
                if self.stamp is not None and stamp != self.stamp:
                    self.start(self.last_scene)
                    if self.builder is not None:
                        self.status.config(text="Saved: building again...", fg=MUTED)
        except (OSError, tk.TclError):
            pass
        finally:
            if self.winfo_exists():
                self.after(WATCH_SAVES_MS, self.watch_saves)
