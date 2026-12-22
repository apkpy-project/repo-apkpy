"""Testing a game in the Studio's Play page (leva 4): pause, one step at a time, slower, the colliders drawn, the
variables seen and changed while it runs (the engine's embed mode says them on "watch on"), and the game started
again when its files are saved."""
import json
import os
import queue
import struct
import subprocess
import threading
import time

import pytest

from conftest import EXAMPLES
from test_studio_shell import copy_of, run

from apkpy_lib.game.embedded import _read_exactly
from apkpy_lib.game.studio import play

PLATFORMER = os.path.join(EXAMPLES, "platformer")


def test_a_variable_as_the_game_writes_it():
    assert play.number_text(3.0) == "3" and play.number_text(-2) == "-2" and play.number_text(0.5) == "0.5"
    assert play.number_text(1 / 3) == "0.3333" and play.number_text(-0.0) == "0"


def test_what_the_game_is_built_from_changes_when_it_is_saved(tmp_path):
    """Not the build, the Studio's copies, hidden folders or a made APK: the game's own saves are in build."""
    (tmp_path / "game").mkdir()
    (tmp_path / "game" / "main.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "apkpy.toml").write_text("[app]\n", encoding="utf-8")
    stamp = play.files_stamp(str(tmp_path))
    assert [os.path.basename(p) for p, _, _ in stamp] == ["apkpy.toml", "main.py"]
    for folder in ("build", ".studio_backups", "__pycache__"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "store.json").write_text("{}", encoding="utf-8")
    (tmp_path / "Game-debug.apk").write_bytes(b"PK")
    assert play.files_stamp(str(tmp_path)) == stamp
    (tmp_path / "game" / "main.py").write_text("x = 22\n", encoding="utf-8")
    assert play.files_stamp(str(tmp_path)) != stamp
    stamp = play.files_stamp(str(tmp_path))
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "hero.png").write_bytes(b"\x89PNG")
    assert play.files_stamp(str(tmp_path)) != stamp


class Engine:
    """The engine in its embed mode, as the Studio runs it: what it says comes in on a queue."""

    def __init__(self, command):
        self.proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        self.said = queue.Queue()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        f = self.proc.stdout
        try:
            while True:
                kind = _read_exactly(f, 1)
                if kind == b"F":
                    w, h = struct.unpack(">ii", _read_exactly(f, 8))
                    self.said.put(("F", _read_exactly(f, w * h * 3)))
                else:
                    (n,) = struct.unpack(">i", _read_exactly(f, 4))
                    text = _read_exactly(f, n).decode("utf-8")
                    self.said.put((kind.decode(), json.loads(text) if kind == b"V" else text))
        except EOFError:
            self.said.put(("end", None))

    def send(self, line):
        self.proc.stdin.write((line + "\n").encode())
        self.proc.stdin.flush()

    def until(self, kind, test=lambda m: True, seconds=20):
        """The next message of that kind that passes the test, and the frames that came before it."""
        frames, end = [], time.time() + seconds
        while time.time() < end:
            try:
                k, m = self.said.get(timeout=0.2)
            except queue.Empty:
                continue
            if k == kind and test(m):
                return m, frames
            if k == "F":
                frames.append(m)
            assert k != "end", "the engine ended"
        raise AssertionError("no %s message" % kind)

    def quiet(self, seconds):
        """Everything it says in that time."""
        got, end = [], time.time() + seconds
        while time.time() < end:
            try:
                got.append(self.said.get(timeout=0.05))
            except queue.Empty:
                pass
        return got

    def drain(self):
        """What it said and was not read yet."""
        got = []
        while True:
            try:
                got.append(self.said.get_nowait())
            except queue.Empty:
                return got

    def steps_per_second(self):
        self.drain()
        first, _ = self.until("V")
        t0 = time.time()
        time.sleep(1.2)
        last = [m for k, m in self.drain() if k == "V"][-1]
        return (last["step"] - first["step"]) / (time.time() - t0)


@pytest.mark.slow
def test_the_engine_pauses_steps_and_says_its_variables(tmp_path, monkeypatch):
    from apkpy_lib.game import desktop
    from apkpy_lib.game.project import Project
    folder = copy_of(PLATFORMER, tmp_path / "meadow")
    monkeypatch.setattr(desktop, "_config", {"bundle": None, "store": None, "project": Project(str(folder))})
    for env in ("APKPYGAME_AUTOEXIT_MS", "APKPYGAME_AUTOBACK_MS"):
        monkeypatch.delenv(env, raising=False)
    engine = Engine(desktop.command("", "{}") + ["--embed", "240x400"])
    try:
        engine.until("F")
        assert not [k for k, _ in engine.quiet(0.4) if k == "V"], "nothing said before watch on"
        engine.send("watch on")
        state, _ = engine.until("V")
        assert state["vars"] == {"coins": 0, "lives": 3} and state["paused"] is False and state["speed"] == 1
        assert state["scene"] and state["entities"] > 0

        engine.send("pause")
        state, _ = engine.until("V", lambda s: s["paused"])
        later = engine.quiet(0.6)
        assert later == [], "paused: no frames, nothing to say"

        engine.send("step 5")
        stepped, frames = engine.until("V")
        assert stepped["step"] == state["step"] + 5 and stepped["paused"] and len(frames) == 1, (stepped, len(frames))
        engine.send("step")
        one, frames = engine.until("V")
        assert one["step"] == stepped["step"] + 1 and len(frames) == 1

        engine.send("var coins 7")
        changed, frames = engine.until("V")
        assert changed["vars"]["coins"] == 7 and changed["step"] == one["step"] and len(frames) == 1, "drawn again"
        plain = frames[0]

        engine.send("colliders on")
        outlined, _ = engine.until("F")
        assert outlined != plain, "the colliders and the solid tiles drawn over the game"
        engine.send("colliders off")
        again, _ = engine.until("F")
        assert again == plain, "the same picture: nothing moved while paused"

        engine.send("play")
        running, _ = engine.until("V", lambda s: not s["paused"])
        _, frames = engine.until("V", lambda s: s["step"] > running["step"] + 20)
        assert len(frames) >= 5

        engine.send("speed 0.25")
        engine.until("V", lambda s: s["speed"] == 0.25)
        slow = engine.steps_per_second()
        engine.send("speed 1")
        engine.until("V", lambda s: s["speed"] == 1)
        normal = engine.steps_per_second()
        assert slow < 25 and normal > 35, (slow, normal)

        engine.send("watch off")
        engine.quiet(0.3)
        assert not [k for k, _ in engine.quiet(0.5) if k == "V"]
    finally:
        engine.send("quit")
        engine.proc.wait(timeout=10)


PLAY = r"""
import os, re, sys, time, tkinter as tk
from types import SimpleNamespace
from apkpy_lib.game.studio.ui import make_root
from apkpy_lib.game.studio.shell import Shell
try:
    root = make_root("Studio")
except tk.TclError:
    print("no screen")
    raise SystemExit
root.geometry("1000x700+40+40")
st = Shell(root, ".")

def wait(test, what, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        if test():
            return
        time.sleep(0.02)
    raise SystemExit("never: " + what + " | " + screen.status.cget("text") + " | " + screen.now.cget("text"))

def idle(seconds):
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.02)

def value(name):
    row = screen.rows.get(name)
    return screen.tree.set(row, "value") if row else None

def step_shown():
    found = re.search(r"[Ss]tep (\d+)", screen.now.cget("text"))
    return int(found.group(1)) if found else -1

screen = st.show("play")
root.update()
assert str(screen.pause_button["state"]) == "disabled" and str(screen.step_button["state"]) == "disabled"
screen.again.set(True)
screen.play_from_start()
wait(lambda: screen.game is not None and screen.game.shown > 3 and value("lives") == "3", "the game and its variables")
assert value("coins") == "0" and screen.now.cget("text").startswith("Scene: ")
assert str(screen.pause_button["state"]) == "normal"

screen.toggle_pause()
assert screen.pause_button.cget("text") == "Resume"
wait(lambda: screen.now.cget("text").split("\n")[1].startswith("Paused at step"), "paused")
at, shown = step_shown(), screen.game.shown
idle(0.5)
assert screen.game.shown == shown, "no frames while paused"
screen.step()
wait(lambda: step_shown() == at + 1, "one step")
wait(lambda: screen.game.shown == shown + 1, "one frame for it")

# a value changed in the list goes to the game
screen.tree.focus(screen.rows["coins"])
screen.edit_value(SimpleNamespace(type=tk.EventType.KeyPress, y=0))
assert screen.editor is not None and screen.editor.get() == "0"
screen.editor.delete(0, "end")
screen.editor.insert(0, "many")
screen.finish_edit("coins")
assert screen.editor is not None, "not a number: it stays open"
screen.editor.delete(0, "end")
screen.editor.insert(0, "12")
screen.finish_edit("coins")
assert screen.editor is None
wait(lambda: value("coins") == "12", "the new value")
assert step_shown() == at + 1, "changing it runs no step"
assert screen.tree.item(screen.rows["coins"], "tags") == ("new",), "in colour: it changed"

shown = screen.game.shown
screen.colliders.set(True)
screen.show_colliders()
wait(lambda: screen.game.shown == shown + 1, "drawn again with the colliders")
screen.speed_box.set("1/2")
screen.set_speed()

screen.toggle_pause()
assert screen.pause_button.cget("text") == "Pause"
wait(lambda: step_shown() > at + 30, "running again")

# saved in another editor: the game starts again (once), with what was saved
old = screen.game
with open("game/main.py", encoding="utf-8") as fh:
    text = fh.read()
assert '"lives": 3' in text
with open("game/main.py", "w", encoding="utf-8") as fh:
    fh.write(text.replace('"lives": 3', '"lives": 5'))
wait(lambda: screen.game is not None and screen.game is not old and value("lives") == "5", "started again")
assert screen.colliders.get() and screen.speed_box.get() == "1/2", "the testing choices stay"
again = screen.game
idle(2)
assert screen.game is again and screen.game.alive(), "only once: building writes nothing it watches"

screen.stop_pressed()
assert screen.game is None and str(screen.pause_button["state"]) == "disabled"
assert screen.now.cget("text").endswith("Not playing.")
with open("game/main.py", "w", encoding="utf-8") as fh:
    fh.write(text)
idle(1.5)
assert screen.game is None and screen.builder is None, "stopped by hand: a save does not start it"
st.close_screens()
root.destroy()
print("fine")
"""


@pytest.mark.slow
def test_the_play_page_pauses_steps_changes_a_variable_and_starts_again_when_saved(tmp_path):
    folder = copy_of(PLATFORMER, tmp_path / "meadow")
    done = run(folder, PLAY)
    if "no screen" in done.stdout:
        pytest.skip("no screen")
    assert done.returncode == 0 and "fine" in done.stdout, done.stdout + done.stderr
