"""Effects and controls (leva 2): shake, flash, slow_motion, vibrate; Parallax, Joystick, OnSwipe, tilt; anchors
on scene.add; what of the phone a game uses (game.json and the VIBRATE permission)."""
import json
import os
import re
import subprocess
import textwrap
import zipfile

import pytest

from apkpy_lib.game.compiler import bundle, pack
from apkpy_lib.game.project import Project

from test_reader import APP, HEADER, fails, project, read  # noqa: F401  (project is a fixture)

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "github-repo", "repo-apkpy", "examples", "games")


def built(project, body):
    """bundle_only on main.py: (game.json, the scene "main", the game AAR's manifest)."""
    from apkpy_lib.game.build import bundle_only
    (project / "writehere.py").write_text(APP, encoding="utf-8")
    (project / "game" / "main.py").write_text(HEADER + textwrap.dedent(body), encoding="utf-8")
    bundle_only(Project(str(project)))
    out = project / "build" / "apkpygame" / "bundle"
    game = json.loads((out / "game.json").read_text(encoding="utf-8"))
    scene = json.loads((out / "scenes" / "main.json").read_text(encoding="utf-8"))
    return game, scene, pack.manifest(Project(str(project)))


def test_the_new_pieces_reach_the_bundle(project):
    model = read(project, """
        star = assets.image("assets/star.png")
        s = game.scene("main")
        s.add(Entity("sky", Parallax(star, factor=0.25, repeat="both", filter="nearest")))
        s.add(Entity("hero", TopDownController(input="tilt"), OnSwipe("left", shake(6, 0.5), flash("#80ff0000"),
                                                                     slow_motion(0.5, 2), vibrate(30))))
        s.add(Entity("stick", Joystick(radius=40, dead_zone=0.2)), at=(60, 580), ui=True, anchor="bottom-left")
    """)
    bundle.write(model, Project(str(project)))
    scene = json.loads((project / "build" / "apkpygame" / "bundle" / "scenes" / "main.json").read_text())
    sky, hero, stick = scene["entities"]
    assert sky["components"][0] == {"type": "Parallax", "image": "assets/star.png", "factor": 0.25, "repeat": "both",
                                    "filter": "nearest"}
    assert hero["components"][0] == {"type": "TopDownController", "input": "tilt"}
    assert hero["components"][1] == {"type": "OnSwipe", "direction": "left", "actions": [
        {"do": "shake", "strength": 6, "seconds": 0.5}, {"do": "flash", "color": "#80ff0000"},
        {"do": "slow_motion", "factor": 0.5, "seconds": 2}, {"do": "vibrate", "ms": 30}]}
    assert stick["ui"] is True and stick["anchor"] == [0, 1] and stick["components"][0]["radius"] == 40


@pytest.mark.parametrize("body,line", [
    # a stick in the world would move with the camera and never get the thumb first
    ('s.add(Entity("stick", Joystick()), at=(60, 580))', 5),
    # a child of an interface entity is on the screen too: fine (no error) is checked below
    ('s.add(Entity("pad", Joystick()), at=(60, 580), anchor="bottom-left")', 5),
    ('s.add(Entity("sky", Parallax(assets.sheet("assets/star.png", frame=(8, 8)))))', 5),
])
def test_refusals(project, body, line):
    e = fails(project, 's = game.scene("main")\n\n' + body + "\n", "G1205", line)
    assert "Joystick" in str(e) or "anchor" in str(e) or "Parallax" in str(e)


def test_a_joystick_in_an_interface_entity_is_fine(project):
    read(project, """
        s = game.scene("main")
        s.add(Entity("hud", children=[Entity("stick", Joystick())]), ui=True)
    """)


def test_what_of_the_phone_the_game_uses(project):
    game, _, manifest = built(project, """
        s = game.scene("main")
        s.add(Entity("hero", TopDownController()))
    """)
    assert "vibrate" not in game and "tilt" not in game
    assert "uses-permission" not in manifest, "a game that does not vibrate asks for nothing"
    game, _, manifest = built(project, """
        s = game.scene("main")
        s.add(Entity("hero", TopDownController(input="tilt"), OnTap(vibrate(20))))
    """)
    assert game["vibrate"] is True and game["tilt"] is True
    assert '<uses-permission android:name="android.permission.VIBRATE" />' in manifest
    # a spawned thing counts too, and the rules
    game, _, _ = built(project, """
        @prefab
        def boom():
            return Entity("boom", Timer(0.1, vibrate()))

        s = game.scene("main", rules=[when("score >= 1", spawn(boom()))])
    """)
    assert game["vibrate"] is True and "tilt" not in game


def test_scripts_that_vibrate_and_read_the_tilt(project):
    game, _, manifest = built(project, """
        class Roll(Script):
            def update(self, dt: float):
                self.x += input.tilt_x() * 100 * dt
                if input.tilt_y() > 0.9:
                    game.vibrate(50)
                    game.shake(2)
                    game.flash("#ffffff", 0.1)
                    game.slow_motion(0.5)

        s = game.scene("main")
        s.add(Entity("ball", Roll()))
    """)
    assert game["vibrate"] is True and game["tilt"] is True
    assert "android.permission.VIBRATE" in manifest


def test_the_studio_offers_them():
    from apkpy_lib.game.studio.code import ADD_FIELDS, GROUPS
    offered = {name for _, names in GROUPS for name in names}
    assert {"Parallax", "Joystick", "OnSwipe"} <= offered
    assert "bottom-right" in ADD_FIELDS["anchor"]["values"]


def _desktop(bundle_dir, scene, script, steps, trace=""):
    from apkpy_lib.game import engine
    from apkpy_lib.game._host import toolchain
    cmd = [toolchain().java, "-cp", engine.desktop_jar(), "apkpygame.desktop.Main", "--bundle", bundle_dir,
           "--scene", scene, "--replay", script, "--steps", str(steps)]
    if trace:
        cmd += ["--trace", trace]
    return subprocess.run(cmd, capture_output=True, text=True).stdout


@pytest.mark.slow
def test_marble_garden_swipe_to_start_then_tilt_to_a_gem():
    """The example: a swipe up on the title opens the garden; tilting right rolls the marble to the first gem."""
    from apkpy_lib.game.build import build
    project = Project(os.path.join(EXAMPLES, "marble"))
    build(project, log=lambda _: None)
    game = json.loads(open(os.path.join(project.bundle_dir, "game.json"), encoding="utf-8").read())
    assert game["tilt"] is True and game["vibrate"] is True and game["scale"] == "expand"
    with zipfile.ZipFile(os.path.join(project.build_dir, pack.AAR)) as z:
        assert "android.permission.VIBRATE" in z.read("AndroidManifest.xml").decode()
    out = _desktop(project.bundle_dir, "title", "10:drag:180:520:180:420:6", 90, trace="marble")
    scenes = re.findall(r"APKPYGAME_TRACE \d+ (\w+)", out)
    assert scenes and scenes[0] == "title" and scenes[-1] == "garden", "the swipe up starts the game"
    out = _desktop(project.bundle_dir, "garden", "5:tilt:1:0", 90)
    gems = [json.loads(v)["gems"] for v in re.findall(r"APKPYGAME_EVENT step=\d+ vars=(.*)", out)]
    assert gems and max(gems) == 1, out[-500:]
    out = _desktop(project.bundle_dir, "garden", "5:tilt:-1:0", 90)
    gems = [json.loads(v)["gems"] for v in re.findall(r"APKPYGAME_EVENT step=\d+ vars=(.*)", out)]
    assert not gems or max(gems) == 0, "left, there is no gem"


def test_the_schema_shows_the_colour_the_engine_draws():
    """Colours are "#aarrggbb": the ScrollList bar's default was shown as "#ffffff80", a pale yellow."""
    from apkpy_lib.game import schema
    java = os.path.join(os.path.dirname(EXAMPLES), "..", "..", "..", "game_engine", "java", "core", "apkpygame",
                        "core", "components", "ScrollList.java")
    engine_default = re.search(r"barColor = 0x([0-9A-Fa-f]{8})", open(java, encoding="utf-8").read()).group(1)
    assert schema.component("ScrollList")["fields"]["bar_color"]["default"] == "#" + engine_default.lower()


def test_the_studio_swatch_shows_the_colour_the_engine_draws():
    """"#60e04040" is a red at about a third (alpha first); the swatch showed "#60e040", a green."""
    from apkpy_lib.game.studio.fields import CallForm as Form
    assert Form.shown_color("#60e04040") == "#e04040"
    assert Form.shown_color("#c0ffffff") == "#ffffff"
    assert Form.shown_color("#e04040") == "#e04040" and Form.shown_color("#f00") == "#ff0000"
