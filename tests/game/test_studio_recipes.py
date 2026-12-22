"""Ready behaviours in the Studio (apkpy_lib.game.studio.recipes and behaviours): each one writes what it needs into
the game's Python, the build still reads it, a second time adds nothing, the names it makes are never ApkPy's own,
and the window adds them with its buttons, as one step of undo."""
import os
import shutil
import subprocess
import sys

import pytest

from conftest import EXAMPLES, ROOT

from apkpy_lib.game.studio import check as studio_check
from apkpy_lib.game.studio import starter_art
from apkpy_lib.game.studio.code import GameCode, api_names
from apkpy_lib.game.studio.recipes import BY_KEY, RECIPES, Cook, and_list
from apkpy_lib.game.studio.source import WIDTH, Source, one_line, wrap_call
from apkpy_lib.game import cli

IGNORE = shutil.ignore_patterns("build", "__pycache__", ".studio_backups", "*.apk")


def blank(tmp_path):
    return cli.new(str(tmp_path / "blank"), "blank", "dev.apkpy.check.blank", say=lambda *a: None)


def platformer(tmp_path):
    folder = tmp_path / "meadow"
    shutil.copytree(os.path.join(EXAMPLES, "platformer"), str(folder), ignore=IGNORE)
    return str(folder)


def builds(folder):
    error = studio_check.check(folder)
    assert error is None, studio_check.problem_line(error)


def text_of(folder):
    with open(os.path.join(folder, "game", "main.py"), encoding="utf-8") as fh:
        return fh.read()


def test_every_ready_behaviour_makes_an_object_and_the_game_still_builds(tmp_path):
    folder = blank(tmp_path)
    code = GameCode(folder)
    cook = Cook(code)
    made = [cook.new_object(r.name, r) for r in RECIPES if r.listed]
    assert "checkpoint" not in made and "flag" in made, "never a name of ApkPy's own: checkpoint() would call itself"
    code.save()
    builds(folder)
    text = text_of(folder)
    assert all(len(line) <= WIDTH for line in text.splitlines()), [l for l in text.splitlines() if len(l) > WIDTH]
    assert 'vars={"lives": 3, "coins": 0, "keys": 0}' in text, "the variables the recipes count, on one line"
    for key in ("hero", "bat", "heart", "door"):
        assert os.path.isfile(os.path.join(folder, "assets", key + ".png")), key
    assert os.path.isfile(os.path.join(folder, "assets", "laser.wav"))
    assert "\n@prefab\ndef runner():\n    return Entity(\"runner\",\n                  Sprite(hero_img" in text, \
        "a new object: a component on each line, as the examples"
    assert "Shooter(bullet(), key=\"f\", direction=(1, 0), face=True, every=0.25, speed=260, sound=laser_sound,\n" \
           "                          volume=0.4)" in text, "a component too long for its line, broken at its arguments"


def test_a_second_time_adds_nothing_and_an_old_object_keeps_what_it_has(tmp_path):
    folder = blank(tmp_path)
    code = GameCode(folder)
    cook = Cook(code)
    added, kept = cook.apply("coin", BY_KEY["chaser"])
    assert added == ["Collider", "Body", "Follow", "Health", "OnCollide"] and kept == []
    assert "Sprite(star" in code.main.text and "bat_img" not in code.main.text, "it has a look: no new picture"
    before = code.main.text
    assert cook.apply("coin", BY_KEY["chaser"]) == ([], ["Collider", "Body", "Follow", "Health", "OnCollide"])
    assert code.main.text == before
    said = cook.summary("coin", [], ["Collider", "Body"])
    assert said.startswith("coin does all of it already")
    code.save()
    builds(folder)


def test_what_a_recipe_needs_comes_with_it_and_is_said(tmp_path):
    folder = platformer(tmp_path)
    code = GameCode(folder)
    cook = Cook(code)
    added, kept = cook.apply("player", BY_KEY["shoots_button"])
    assert added == ["Shooter"] and cook.made == ["bullet", "fire_button"]
    said = cook.summary("player", added, kept)
    assert said.startswith("Added Shooter to player. Made bullet() and fire_button() too. New in assets: bullet.png "
                           "and laser.wav.")
    assert "The object enemy has no Health, so damage() does not hurt it yet" in said.split("\n")[1], said
    text = code.main.text
    assert "meadow.add(pad(up, \"jump\"), at=(292, 152), ui=True)" in text
    # not on top of the jump button; put from the bottom right, it keeps to that corner on a longer phone
    assert 'meadow.add(fire_button(), at=(290, 106), ui=True, anchor="bottom-right")' in text, text
    code.save()
    builds(folder)


def test_names_the_studio_makes_are_never_apkpys(tmp_path):
    code = GameCode(blank(tmp_path))
    cook = Cook(code)
    for name in ("checkpoint", "damage", "heal", "sound", "spawn"):
        assert name in api_names()
        assert cook.free_name(name) == name + "_2"
    assert cook.free_name("flag") == "flag"
    assert code.declare(code.main, "assets/heal.png", "image") == "heal_2"


def test_new_components_start_with_something_to_see(tmp_path):
    folder = platformer(tmp_path)
    code = GameCode(folder)
    assert code.new_component(code.main, "Health") == ("Health(3)", "")
    assert code.new_component(code.main, "Talk") == ('Talk(["Hello!", "Tap to go on."])', "")
    assert code.new_component(code.main, "Icons")[0].startswith('Icons("lives", ')
    Cook(code).new_object("enemy_bullet", BY_KEY["enemy_bullet"], put=False)
    Cook(code).new_object("bullet", BY_KEY["bullet"], put=False)
    assert code.new_component(code.main, "Shooter") == ("Shooter(bullet())", ""), "the player's bullet first"


def test_one_step_undoes_a_whole_recipe_and_a_failure_changes_nothing(tmp_path):
    folder = blank(tmp_path)
    code = GameCode(folder)
    main = code.main
    before, steps = main.text, len(main.undo_stack)
    with main.one_step():
        Cook(code).new_object("door", BY_KEY["door"])
    assert len(main.undo_stack) == steps + 1 and code.history[-1] is main
    code.undo()
    assert main.text == before
    with pytest.raises(KeyError):
        with main.one_step():
            Cook(code).new_object("thing", BY_KEY["coin"])
            raise KeyError("half way")
    assert main.text == before and len(main.undo_stack) == steps


def test_long_calls_are_broken_to_fit():
    short = 'Sprite(hero, filter="nearest")'
    assert wrap_call(short, 18) == short
    long = 'OnCollide("player", only_if("keys >= 1", var_add("keys", -1), sound(power_up_sound), destroy()))'
    assert len(long) + 18 > WIDTH - 60 and wrap_call(long, 18) == long, "it fits: as it is"
    longer = ('OnCollide("player", sound(win_sound), store_max("best", "coins"), '
              'exit_game({"result": "win", "score": "{coins}"}))')
    wrapped = wrap_call(longer, 18, 1)
    assert wrapped.split("\n")[1].startswith(" " * 28 + "exit_game(") and all(
        len(line) + (18 if n == 0 else 0) <= WIDTH for n, line in enumerate(wrapped.split("\n")))
    assert wrap_call("tags=[1, 2]", 200) == "tags=[1, 2]", "not a call: as it is"
    assert one_line('f(1,\n  "a b",\n  x=[2,\n     3])') == 'f(1, "a b", x=[2, 3])'
    assert one_line('f("""a\nb""")') is None, "a text over lines cannot be put on one"


def test_a_call_written_again_keeps_a_comment_as_it_is(tmp_path):
    path = tmp_path / "main.py"
    head = "@prefab\ndef a():\n    return "
    path.write_text(head + 'Entity("a", Sprite(i),  # the look\n                  Body())\n', encoding="utf-8")
    s = Source(str(path))
    s.tidy_call(s.first("prefab", "a").entity)
    assert "# the look" in s.text and not s.dirty
    path.write_text(head + 'Entity("a", Sprite(i), Body())\n', encoding="utf-8")
    s = Source(str(path))
    s.tidy_call(s.first("prefab", "a").entity)
    assert s.text.replace("\r\n", "\n") == head + 'Entity("a",\n                  Sprite(i),\n                  Body())\n'


def test_the_starter_pictures_are_whole():
    for key, (rows, frames) in starter_art.ART.items():
        assert len({len(r) for r in rows}) == 1, key
        assert len(rows[0]) % frames == 0, key
        img = starter_art.image(key)
        assert img.getbbox() is not None, key
    assert and_list(["a", "b", "c"]) == "a, b and c" and and_list(["a"]) == "a"


WINDOW = r"""
import time, tkinter as tk
from apkpy_lib.game.studio.ui import make_root
from apkpy_lib.game.studio.shell import Shell
from apkpy_lib.game.studio.objects import EntityEditor
from apkpy_lib.game.studio.behaviours import Behaviours
try:
    root = make_root("Studio")
except tk.TclError:
    print("no screen")
    raise SystemExit
root.withdraw()
st = Shell(root, ".")

def inside(widget, cls):
    out = []
    for child in widget.winfo_children():
        if isinstance(child, cls):
            out.append(child)
        out.extend(inside(child, cls))
    return out

def dialog():
    box = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
    box.withdraw()
    return box, inside(box, Behaviours)[0]

for _ in range(20):
    root.update()
objects = st.show("objects")
objects.go_to("player")
root.update()
inside(objects, EntityEditor)[0].ready()
box, b = dialog()
assert set(b.cards) >= {"runner", "chaser", "shoots", "hearts"}, "to an object: every card"
b.choose("shoots_button")
b.go()
root.update()
assert not box.winfo_exists()
text = st.code.main.text
assert 'Shooter(bullet(), key="f"' in text and "def fire_button():" in text
assert [n for n, _ in [(p.name, 0) for _, p in st.code.prefabs()]][-2:] == ["bullet", "fire_button"]
assert objects.items.get(0, "end")[-2:] == ("bullet", "fire_button"), "the list shows what came with it"
said = [w.cget("text") for w in inside(objects, tk.Label) if w.cget("text").startswith("Added Shooter to player")]
assert said, "what it did is said on the page"

objects.new_ready()
box, b = dialog()
assert "shoots" not in b.cards and "chaser" in b.cards, "a new object: only the ones that make one"
b.choose("checkpoint")
assert b.name.get() == "flag_2", "flag is the name of a picture in this game"
b.name.set("damage")
b.go()
assert "a name ApkPy uses itself" in b.problem.cget("text")
b.name.set("save point")
b.put.set(True)
b.go()
root.update()
assert objects.chosen == "save_point" and "def save_point():" in st.code.main.text
assert "meadow.add(save_point(), at=(160, 90))" in st.code.main.text
objects.do_undo()
assert "save_point" not in st.code.main.text, "one Ctrl+Z takes the whole of it back"
objects.do_redo()
st.save_all()
st.close_screens()
root.destroy()
print("fine")
"""


@pytest.mark.slow
def test_the_window_adds_ready_behaviours_with_its_buttons(tmp_path):
    folder = platformer(tmp_path)
    env = dict(os.environ, PYTHONPATH=ROOT, APKPY_RELOAD="0", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", WINDOW], cwd=folder, capture_output=True, text=True, timeout=280,
                       env=env)
    assert r.returncode == 0 and ("fine" in r.stdout or "no screen" in r.stdout), r.stdout + r.stderr
    if "fine" in r.stdout:
        builds(folder)
        assert "def save_point():" in text_of(folder)
