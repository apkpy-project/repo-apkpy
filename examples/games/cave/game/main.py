"""Lantern Cave: three hearts, a key for the door, bats that wake up, a turret, spikes, a checkpoint and a friend
who talks. Components only: each object is a ready behaviour of the Studio.

Read by the build (apkpy game build / play / run), never run.
The level is levels/cave.tmj: open it in Tiled to change it (one tileset, CSV layers).
"""
from apkpy_lib.game import *

game = Game("Lantern Cave", size=(320, 180), scale="expand", orientation="landscape", background="#1d2238",
            vars={"coins": 0, "lives": 3, "keys": 0})

level = assets.tilemap("levels/cave.tmj")
hero = assets.sheet("assets/hero.png", frame=(16, 16))
slime_sheet = assets.sheet("assets/slime.png", frame=(16, 16))
coin_sheet = assets.sheet("assets/coin.png", frame=(12, 12))
heart = assets.sheet("assets/heart.png", frame=(8, 8))
bat_img = assets.image("assets/bat.png")
turret_img = assets.image("assets/turret.png")
spikes_img = assets.image("assets/spikes.png")
key_img = assets.image("assets/key.png")
door_img = assets.image("assets/door.png")
flag_img = assets.image("assets/checkpoint.png")
friend_img = assets.image("assets/friend.png")
star_img = assets.image("assets/star.png")
rocks = assets.image("assets/rocks.png")
bullet_img = assets.image("assets/bullet.png")
enemy_bullet_img = assets.image("assets/enemy_bullet.png")
left = assets.image("assets/left.png")
right = assets.image("assets/right.png")
up = assets.image("assets/jump.png")
ding = assets.sound("assets/coin.wav")
stomp = assets.sound("assets/stomp.wav")
hurt = assets.sound("assets/hurt.wav")
laser = assets.sound("assets/laser.wav")
power_up = assets.sound("assets/power_up.wav")
click = assets.sound("assets/click.wav")
win = assets.sound("assets/win.wav")
music = assets.music("assets/theme.wav")

LOSE = exit_game({"result": "lose", "coins": "{coins}"})


@prefab
def player():
    return Entity("player",
                  Sprite(hero, frame=0, filter="nearest"),
                  Collider(size=(10, 14), offset=(0, 1)),
                  Body(gravity=900, max_fall=420),
                  PlatformerController(speed=110, jump=360),
                  Animator({"idle": {"frames": [0, 1], "fps": 2}, "run": {"frames": [2, 3, 4, 5], "fps": 12},
                            "jump": {"frames": [6]}, "fall": {"frames": [7]}}),
                  Health(3, var="lives", on_hurt=[sound(hurt), shake(3), flash("#80d23c3c", 0.3), vibrate(60)],
                         on_death=[LOSE]),
                  Shooter(bullet(), key="f", direction=(1, 0), face=True, every=0.3, speed=260, sound=laser,
                          volume=0.4),
                  tags=["player"])


@prefab
def bullet():
    return Entity("bullet",
                  Sprite(bullet_img, filter="nearest"),
                  Collider(size=(6, 6), trigger=True),
                  OnCollide("enemy", damage(), destroy()),
                  Lifetime(1.2),
                  tags=["bullet"])


@prefab
def friend():
    return Entity("friend",
                  Sprite(friend_img, filter="nearest"),
                  Talk(["You came in after the lantern too?",
                        "Bats wake up when you get close. F, or the red button, fires.",
                        "The door at the end needs a key. A bat keeps it: shoot first."],
                       start="near", again=False),
                  tags=["friend"])


@prefab
def coin():
    return Entity("coin",
                  Sprite(coin_sheet, frame=0, filter="nearest"),
                  Animator({"spin": {"frames": [0, 1, 2, 3, 2, 1], "fps": 8}}),
                  Collider(size=(10, 12), trigger=True),
                  OnCollide("player", var_add("coins"), sound(ding), destroy()),
                  tags=["coin"])


@prefab
def spikes():
    return Entity("spikes",
                  Sprite(spikes_img, filter="nearest"),
                  Collider(size=(12, 6), offset=(0, 1), trigger=True),
                  OnCollide("player", damage(), again=0.6),
                  tags=["danger"])


@prefab
def bat():
    return Entity("bat",
                  Sprite(bat_img, filter="nearest"),
                  Collider(size=(12, 8)),
                  Body(gravity=0, collide=False),
                  Follow(tag="player", speed=45, range=100),
                  Health(2, invulnerable=0.2, on_death=[shake(2, 0.15), destroy()]),
                  OnCollide("player", damage()),
                  tags=["enemy"])


@prefab
def turret():
    return Entity("turret",
                  Sprite(turret_img, filter="nearest"),
                  Collider(size=(12, 12), offset=(0, 2), solid=True),
                  Shooter(enemy_bullet(), aim="player", range=140, every=1.6, speed=100, sound=laser, volume=0.3),
                  Health(3, invulnerable=0.2),
                  tags=["enemy"])


@prefab
def enemy_bullet():
    return Entity("enemy_bullet",
                  Sprite(enemy_bullet_img, filter="nearest"),
                  Collider(size=(6, 6), trigger=True),
                  OnCollide("player", damage(), destroy()),
                  Lifetime(2.5),
                  tags=["enemy_bullet"])


@prefab
def slime():
    return Entity("slime",
                  Sprite(slime_sheet, frame=0, filter="nearest"),
                  Animator({"walk": {"frames": [0, 1], "fps": 4}}, play="walk", auto=False),
                  Collider(size=(12, 9), offset=(0, 3)),
                  Body(gravity=900),
                  Patrol(speed=30),
                  OnCollide("player", destroy(), sound(stomp), impulse((0, -230), "other", keep_x=True), side="top"),
                  OnCollide("player", damage(), side="sides"),
                  Health(1),
                  tags=["enemy"])


@prefab
def life():
    return Entity("life",
                  Sprite(heart, frame=0, filter="nearest"),
                  Collider(size=(8, 8), trigger=True),
                  OnCollide("player", heal(), sound(power_up), destroy()),
                  tags=["life"])


@prefab
def checkpoint_flag():
    return Entity("checkpoint",
                  Sprite(flag_img, filter="nearest"),
                  Collider(size=(8, 18), trigger=True),
                  OnCollide("player", checkpoint(), sound(click)),
                  tags=["checkpoint"])


@prefab
def key():
    return Entity("key",
                  Sprite(key_img, filter="nearest"),
                  Collider(size=(10, 6), offset=(0, -1), trigger=True),
                  OnCollide("player", var_add("keys"), sound(power_up), destroy()),
                  tags=["key"])


@prefab
def door():
    return Entity("door",
                  Sprite(door_img, filter="nearest"),
                  Collider(size=(12, 22), solid=True),
                  OnCollide("player", only_if("keys >= 1", var_add("keys", -1), sound(click), destroy())),
                  tags=["door"])


@prefab
def lantern():
    return Entity("lantern",
                  Sprite(star_img, filter="nearest"),
                  Collider(size=(12, 12), trigger=True),
                  OnCollide("player", sound(win), store_max("best", "coins"), store_add("coins", var="coins"),
                            exit_game({"result": "win", "coins": "{coins}"})),
                  tags=["goal"])


@prefab
def pad(image=left, key: str = "left"):
    return Entity("pad-" + key,
                  Sprite(image, alpha=0.8, layer=30),
                  TouchButton(key, radius=22))


@prefab
def fire_button():
    return Entity("fire",
                  Shape(shape="circle", radius=16, color="#e04a4a", alpha=0.7, layer=30),
                  TouchButton("f", radius=20))


cave = game.scene("main", start=True, music=music, music_volume=0.4, on_back=open_app("pause_menu"),
                  camera={"follow": "player", "bounds": "map"})

cave.add(Entity("far_wall", Parallax(rocks, factor=0.4, filter="nearest")), at=(0, -10))
cave.add(Entity("map", Tilemap(level, solid=["ground"],
                               objects={"player": player(), "friend": friend(), "coin": coin(), "spikes": spikes(),
                                        "bat": bat(), "turret": turret(), "slime": slime(), "life": life(),
                                        "checkpoint": checkpoint_flag(), "key": key(), "door": door(),
                                        "star": lantern()})))
cave.add(Entity("pit", Collider(size=(48, 16), trigger=True),
                OnCollide("player", damage(), respawn("other"))), at=(504, 236))

cave.add(Entity("hearts", Icons("lives", heart, frame=0, empty=heart, empty_frame=1)), at=(10, 12), ui=True, scale=2)
cave.add(Entity("coins", Text("Coins {coins}", size=11, color="#e8e2c8", layer=30)), at=(76, 12), ui=True)
cave.add(pad(left, "left"), at=(28, 152), ui=True, anchor="bottom-left")
cave.add(pad(right, "right"), at=(76, 152), ui=True, anchor="bottom-left")
cave.add(fire_button(), at=(244, 152), ui=True, anchor="bottom-right")
cave.add(pad(up, "jump"), at=(292, 152), ui=True, anchor="bottom-right")
