"""The Layout of a scene in the Studio (leva 3): the scene as the engine draws it before its first step (its --layout
mode), which scene.add made each thing, and placing things with the mouse: scene.add(..., at=(x, y)), one Ctrl+Z."""
import json
import os
import queue
import time

import pytest

from conftest import EXAMPLES, new_game
from test_studio_shell import copy_of, run

from apkpy_lib.game.studio import layout
from apkpy_lib.game.studio.code import GameCode

MARBLE = os.path.join(EXAMPLES, "marble")

# a tall phone (360 x 800 units of a 360 x 640 game, scale="expand"), the camera on the marble at the bottom
TALL = {"viewport": {"width": 360, "height": 800, "scale": 0.75, "x": 0, "y": 0, "design": [360, 640]},
        "camera": {"x": 360, "y": 700, "zoom": 1}}


def test_where_things_are():
    assert layout.to_picture(TALL, 360, 700) == (135, 300)              # the camera is the middle of the picture
    assert layout.to_world(TALL, 0, 0) == (180, 300)
    zoomed = dict(TALL, camera={"x": 360, "y": 700, "zoom": 2})
    assert layout.to_world(zoomed, *layout.to_picture(zoomed, 400, 650)) == (400, 650)
    # an interface thing kept to the bottom-left corner: 160 units lower on this phone than on the game's size
    assert layout.to_screen(TALL, 52.5, 540, (0, 1)) == (70, 560)
    assert layout.corner_at(TALL, 10, 590) == (0, 1)
    assert layout.corner_at(TALL, 135, 300) == (0.5, 0.5)
    assert layout.corner_at(TALL, 260, 10) == (1, 0)
    assert layout.units_per_pixel(zoomed, {"ui": False}) == pytest.approx(1 / 1.5)
    assert layout.units_per_pixel(zoomed, {"ui": True}) == pytest.approx(1 / 0.75)      # the interface is not zoomed


def test_guides_line_up_the_nearest_edge_or_middle():
    # the moving box's middle (15) is 2 pixels from the other's bottom (13): it moves up 2; nothing near across
    assert layout.snap_to_guides((10, 10, 20, 20), [(0, 0, 100, 13)]) == (0, -2, [("y", 13)])
    assert layout.snap_to_guides((10, 10, 20, 20), [(200, 200, 300, 300)]) == (0, 0, [])
    # across: its middle (52) is 2 from the other's left edge (50), nearer than its edges are to any (3)
    assert layout.snap_to_guides((47, 90, 57, 100), [(50, 0, 60, 10)]) == (-2, 0, [("x", 50)])


def test_phone_shapes():
    assert layout.phone_size(0, [360, 640], False) == (1080, 2400)
    assert layout.phone_size(0, [640, 360], True) == (2400, 1080)
    assert layout.phone_size(2, [360, 640], False) == (1536, 2048)
    assert layout.phone_size(3, [320, 180], True) == (320, 180)        # the game's own size
    assert layout.fitted((1080, 2400), (672, 632)) == (270, 600)
    assert layout.number(400.0) == "400" and layout.number(2.5) == "2.5" and layout.number(-0.0) == "0"


def test_the_layout_reads_the_code_as_the_studio_has_it(tmp_path):
    """Not saved yet: the picture is of the code in the Studio. Each thing knows the line of the add that made it."""
    folder = copy_of(MARBLE, tmp_path / "marble")
    code = GameCode(str(folder))
    main = code.main
    gem = main.find("add", "garden")[9]
    main.set_arg(gem.call, "at", "(100, 200)")
    model, made = layout.snapshot(code, str(tmp_path / "out"))
    garden = json.loads((tmp_path / "out" / "scenes" / "garden.json").read_text(encoding="utf-8"))
    assert garden["entities"][9]["name"] == "gem" and garden["entities"][9]["transform"] == {"x": 100, "y": 200}
    lines = [main.lines.line_number(a.start) for a in main.find("add", "garden")]
    assert made["garden"] == [(n, False) for n in lines]
    assert "at=(100, 200)" not in (folder / "game" / "main.py").read_text(encoding="utf-8"), "nothing is saved"


def test_scripts_do_not_run_and_levels_come_from_their_map(tmp_path):
    """The picture is the scene before its first step: the game's own code is left out (it would run in the Studio).
    A level's objects are made by the add of its Tilemap: they move in Levels."""
    puzzle = tmp_path / "my_puzzle"
    assert new_game(puzzle, "puzzle").returncode == 0
    model, made = layout.snapshot(GameCode(str(puzzle)), str(tmp_path / "out"))
    scripts = {s.name for s in model.scripts}
    assert scripts
    for scene in model.scenes:
        doc = json.loads((tmp_path / "out" / "scenes" / (scene.name + ".json")).read_text(encoding="utf-8"))
        kinds = {c["type"] for e in doc["entities"] for c in e.get("components", [])}
        assert not kinds & scripts, scene.name

    platformer = tmp_path / "my_platformer"
    assert new_game(platformer, "platformer").returncode == 0
    code = GameCode(str(platformer))
    model, made = layout.snapshot(code, str(tmp_path / "out2"))
    first_add = code.main.lines.line_number(code.main.find("add", "main")[0].start)
    assert made["main"][0] == (first_add, False), "the map itself"
    level = [m for m in made["main"] if m[1]]
    assert level and all(line == first_add for line, _ in level), "its objects: the same add, from the level"
    assert len(made["main"]) == len(model.scenes[0].entities)


def answer(engine, limit=40):
    t = time.time()
    while time.time() - t < limit:
        try:
            got = engine.answers.get(timeout=0.5)
        except queue.Empty:
            continue
        assert got is not None, "the engine stopped"
        return got
    raise AssertionError("no answer from the engine")


@pytest.mark.slow
def test_the_engine_draws_the_scene_and_says_where_things_are(tmp_path):
    folder = copy_of(MARBLE, tmp_path / "marble")
    out = str(tmp_path / "layout")
    layout.snapshot(GameCode(str(folder)), out)
    engine = layout.LayoutEngine(out)
    try:
        engine.ask({"scene": "garden", "width": 270, "height": 600})
        info, image = answer(engine)
        assert image.size == (270, 600) and info["kind"] == "2d"
        port = info["viewport"]
        assert (port["width"], port["height"], port["design"]) == (360, 800, [360, 640])
        things = info["entities"]
        assert len(things) == 24 and things[9]["name"] == "gem" and things[23]["name"] == "stick"
        x0, y0, x1, y1 = things[9]["box"]
        assert ((x0 + x1) / 2, (y0 + y1) / 2) == pytest.approx(layout.to_picture(info, 480, 980), abs=0.6)
        stick = things[23]
        assert stick["ui"] and stick["anchor"] == [0, 1]
        sx, sy = stick["origin"]
        assert (sx, sy) == pytest.approx((70 * 0.75, (560 + 160) * 0.75), abs=0.6), "kept to the bottom-left corner"
        r, g, b, a = image.getpixel((int(sx), int(sy)))
        assert a == 255 and r > 200 and g > 200, "the stick's knob is drawn there"

        engine.ask({"scene": "garden", "width": 270, "height": 600, "only": 9})
        info, alone = answer(engine)
        assert alone.getpixel((5, 5))[3] == 0, "only the gem, on a clear picture"
        cx, cy = layout.to_picture(info, 480, 980)
        assert alone.getpixel((int(cx), int(cy)))[3] > 0

        engine.ask({"scene": "garden", "width": 270, "height": 600, "hide": [9]})
        info, hidden = answer(engine)
        assert hidden.getpixel((int(cx), int(cy))) != image.getpixel((int(cx), int(cy))), "no gem there"
        assert info["entities"][9]["box"] is not None, "it is still measured, to be dragged"

        engine.ask({"scene": "garden", "width": 500, "height": 400, "world": True, "camera": [360, 550, 0.5]})
        info, _ = answer(engine)
        assert info["camera"] == {"x": 360, "y": 550, "zoom": 0.5}
        assert info["viewport"]["width"] == pytest.approx(500 / info["viewport"]["scale"])
        assert all(t["box"] is None for t in info["entities"] if t["ui"]), "the World has no interface"

        engine.ask({"scene": "nowhere", "width": 100, "height": 100})
        info, _ = answer(engine)
        assert "nowhere" in info["error"]["message"]
    finally:
        engine.close()
    assert engine.process is None


DRAG = r"""
import time
import types
from apkpy_lib.game.studio.ui import make_root
from apkpy_lib.game.studio.shell import Shell
from apkpy_lib.game.compiler import reader

root = make_root("Studio")
root.geometry("1280x800")
st = Shell(root, ".")
main = st.code.main


def settle(n=10):
    for _ in range(n):
        root.update()
        time.sleep(0.01)


def wait(view):
    t = time.time()
    while time.time() - t < 60:
        root.update()
        if view.info is not None and not view.want and view.pending is None:
            return
        assert not view.problem, view.problem
        time.sleep(0.02)
    raise SystemExit("no picture")


def drag(view, i, dx, dy):
    b = view.box(view.things[i])
    x, y = int((b[0] + b[2]) / 2), int((b[1] + b[3]) / 2)
    c = view.canvas
    c.event_generate("<ButtonPress-1>", x=x, y=y)
    for k in range(1, 6):
        c.event_generate("<B1-Motion>", x=x + dx * k // 5, y=y + dy * k // 5, state=0x100)
        settle(2)
    c.event_generate("<ButtonRelease-1>", x=x + dx, y=y + dy)
    settle()
    wait(view)


page = st.go("scenes", "garden")
view = page.layout
wait(view)
view.grid.set("off")
before = main.text
gem = view.things[9]
assert gem["add"].text == "garden.add(gem(), at=(480, 980))"
per = 1 / view.info["viewport"]["scale"]
drag(view, 9, -60, -90)
moved = main.piece_of(("add", "garden", 9)).text
x, y = [int(v) for v in moved.split("at=(")[1].rstrip(")").split(", ")]
assert abs(x - (480 - 60 * per)) <= 8 and abs(y - (980 - 90 * per)) <= 8, moved
assert view.code.dirty and "scenes" in st.dirty_sections()
page.do_undo()
settle()
assert main.text == before, "one Ctrl+Z puts it back"

# the arrow keys: one unit each, all of them one Ctrl+Z. Pressed faster than the picture comes back: each one
# reads the at= of the code as it is now, not of the last picture (it moved once for three)
view.selected = ("add", "garden", 9)
right = types.SimpleNamespace(state=0)
for _ in range(3):
    view.nudge(1, 0, right)
assert "garden.add(gem(), at=(483, 980))" in main.text, main.piece_of(("add", "garden", 9)).text
view.nudge(0, 1, types.SimpleNamespace(state=1))            # Shift: a square of the grid (off: 10)
assert "garden.add(gem(), at=(483, 990))" in main.text
page.do_undo()
assert main.text == before

# at= worked out in the code: not overwritten by a drag
wait(view)
drag(view, 2, 40, 40)
assert main.text == before and "worked out in the code" in view.status.cget("text")

# from the list: dropped in the world, or on the screen kept to its corner
wait(view)
view.on_screen.set(False)
view.objects.selection_set(1)                       # gem
view.add_here(None)
settle()
assert main.text.replace("\r\n", "\n").endswith(
    'garden.add(Entity("stick", Joystick(radius=44)), at=(70, 560), ui=True, anchor="bottom-left")\n'
    "garden.add(gem(), at=(360, 700))\n"), main.text[-200:]
wait(view)
view.on_screen.set(True)
port = view.info["viewport"]
ox, oy = view.origin()
view.add_here((ox + 340 * port["scale"], oy + 780 * port["scale"]), 1)
settle()
assert main.text.rstrip().endswith('garden.add(gem(), at=(340, 620), ui=True, anchor="bottom-right")'), main.text[-120:]

# another corner: the text stays where it is on this phone
wait(view)
count = next(t for t in view.things if t["e"]["name"] == "count")
view.set_corner(count, "bottom-left")
settle()
assert 'garden.add(Entity("count", Text("Gems {gems} / 8", size=18)), at=(20, -124), ui=True, anchor="bottom-left")' in main.text
page.do_undo()
assert 'at=(20, 36), ui=True)' in main.text, "one Ctrl+Z for both"

# its settings: the Settings tab, at its card
wait(view)
page.open_settings(("add", "garden", 9))
settle()
assert page.tab.get() == "settings" and page.detail.winfo_ismapped() and not view.winfo_ismapped()
assert ("add", "garden", 9) in page.cards

st.save_all()
reader.read("game/main.py", ".")                  # what the Studio wrote reads
st.close_screens()
assert not view.engine.running()
root.destroy()
print("fine")
"""


@pytest.mark.slow
def test_dragging_adding_and_corners_write_the_scene(tmp_path):
    folder = copy_of(MARBLE, tmp_path / "marble")
    r = run(folder, DRAG)
    assert r.returncode == 0 and "fine" in r.stdout, r.stdout[-1500:] + r.stderr[-3000:]
    text = (folder / "game" / "main.py").read_text(encoding="utf-8")
    assert 'garden.add(gem(), at=(340, 620), ui=True, anchor="bottom-right")' in text


def test_a_shape_shows_the_colour_the_engine_draws():
    """#aarrggbb is the alpha first: a see-through red is red, over the background."""
    from apkpy_lib.game.studio.objects import engine_colour, shape_picture
    from apkpy_lib.game.studio.source import Source
    assert engine_colour("#60e04040") == (0xe0, 0x40, 0x40, 0x60)
    assert engine_colour("#e04040") == (0xe0, 0x40, 0x40, 255)
    assert engine_colour("#f80") == (255, 0x88, 0, 255)
    assert engine_colour("red") == (255, 255, 255, 255) and engine_colour("#12345") == (255, 255, 255, 255)
    source = Source(text='Shape(size=(20, 20), color="#80e04040")\n')
    call = source.value(source.tree.body[0].value, ("shape",))
    r, g, b, a = shape_picture(call, 40, (255, 255, 255, 255)).getpixel((20, 20))
    assert a == 255 and r > 230 and 140 < g < 170 and 140 < b < 170, (r, g, b, a)     # half red over white
