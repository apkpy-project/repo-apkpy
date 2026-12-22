"""Marble Garden: tilt the phone to roll a marble and pick up the gems. A stick on the screen works too, and the
arrow keys on a PC. Thorn bushes shake the screen, buzz the phone and send the marble back to the start.

Read by the build (apkpy game build / play / run), never run.
"""
from apkpy_lib.game import *

game = Game("Marble Garden", size=(360, 640), scale="expand", background="#3d6b3a", vars={"gems": 0})

marble_img = assets.image("assets/marble.png")
gem_img = assets.image("assets/gem.png")
grass = assets.image("assets/grass.png")
thorns_img = assets.image("assets/thorns.png")
clouds = assets.image("assets/clouds.png")
ding = assets.sound("assets/gem.wav")
bump = assets.sound("assets/bump.wav")
win = assets.sound("assets/win.wav")

WIDTH = 720
HEIGHT = 1100


@prefab
def marble():
    return Entity("marble",
                  Sprite(marble_img, filter="nearest"),
                  Collider(shape="circle", radius=7),
                  Body(),
                  TopDownController(speed=150, input="tilt", clamp=False),
                  tags=["marble"])


@prefab
def gem():
    return Entity("gem",
                  Sprite(gem_img, filter="nearest"),
                  Tween("scale", 1.25, 0.6),
                  Collider(size=(10, 10), trigger=True),
                  OnCollide("marble", var_add("gems"), sound(ding), vibrate(25), destroy()),
                  tags=["gem"])


@prefab
def thorns():
    return Entity("thorns",
                  Sprite(thorns_img, filter="nearest"),
                  Collider(shape="circle", radius=10, trigger=True),
                  OnCollide("marble", sound(bump), shake(5, 0.35), flash("#60e04040", 0.25), vibrate(90),
                            respawn("other")),
                  tags=["thorns"])


@prefab
def hedge(width=20, height=20):
    return Entity("hedge",
                  Shape(size=(width, height), color="#2c4f2a"),
                  Collider(size=(width, height), solid=True),
                  tags=["hedge"])


@prefab
def the_end():
    return Entity("the_end", Timer(0.5, exit_game({"result": "win"})))


title = game.scene("title", start=True, background="#2f5a2d")
title.add(Entity("grass", Parallax(grass, factor=0, repeat="both", filter="nearest")))
title.add(Entity("name", Text("Marble Garden", size=34, align="center")), at=(180, 200), ui=True, anchor="center")
title.add(Entity("how", Text("Tilt the phone to roll", size=16, align="center")), at=(180, 260), ui=True,
          anchor="center")
title.add(Entity("ball", Sprite(marble_img, filter="nearest"), Spin(90), OnTap(goto_scene("garden", fade=0.4))),
          at=(180, 360), scale=4, ui=True, anchor="center")
title.add(Entity("start", Text("Swipe up to start", size=18, align="center"),
                 OnSwipe("up", goto_scene("garden", fade=0.4))), at=(180, 470), ui=True, anchor="center")

garden = game.scene("garden", camera={"follow": "marble", "bounds": (0, 0, WIDTH, HEIGHT)},
                    rules=[when("count(gem) == 0", sound(win), slow_motion(0.3, 1.2), flash("#c0ffffff", 0.8),
                                spawn(the_end()))])
garden.add(Entity("grass", Parallax(grass, factor=1, repeat="both", filter="nearest")))
garden.add(Entity("clouds", Parallax(clouds, factor=1.3, repeat="both", layer=50, alpha=0.6)))

garden.add(hedge(WIDTH, 20), at=(WIDTH // 2, 10))
garden.add(hedge(WIDTH, 20), at=(WIDTH // 2, HEIGHT - 10))
garden.add(hedge(20, HEIGHT), at=(10, HEIGHT // 2))
garden.add(hedge(20, HEIGHT), at=(WIDTH - 10, HEIGHT // 2))
garden.add(hedge(260, 20), at=(220, 760))
garden.add(hedge(20, 240), at=(520, 420))

garden.add(marble(), at=(360, 980))
garden.add(gem(), at=(480, 980))
garden.add(gem(), at=(120, 900))
garden.add(gem(), at=(640, 840))
garden.add(gem(), at=(90, 560))
garden.add(gem(), at=(360, 420))
garden.add(gem(), at=(640, 160))
garden.add(gem(), at=(110, 120))
garden.add(gem(), at=(360, 220))

garden.add(thorns(), at=(250, 900))
garden.add(thorns(), at=(560, 700))
garden.add(thorns(), at=(300, 600))
garden.add(thorns(), at=(180, 300))
garden.add(thorns(), at=(450, 140))

garden.add(Entity("count", Text("Gems {gems} / 8", size=18)), at=(20, 36), ui=True)
garden.add(Entity("stick", Joystick(radius=44)), at=(70, 560), ui=True, anchor="bottom-left")
