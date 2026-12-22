"""Ready behaviours: what an object does, in one click. Each recipe is the components that make it (a player
that runs and jumps, an enemy that chases you when you come close, a door that needs a key...), written into the
game's Python as the examples write them, so whoever opens main.py reads ordinary code.

A recipe adds only what the object lacks: a component it has already stays as it is (and so do its settings).
What a recipe needs and the game does not have yet comes with it: its pictures (starter_art.py) and sounds
(synth.py) in assets/, its variables in Game(vars=...), the bullet it fires, a button on the screen.

No Tk here: the Objects screen shows the recipes (behaviours.py), this file changes the code.
"""
import os
import re

from .. import synth
from . import starter_art
from .code import api_names, slug
from .source import WIDTH, Call, literal, prefab_text

GROUPS = ("Players", "Enemies", "Shooting", "Things", "Characters", "On the screen")


class Recipe:
    def __init__(self, key, group, title, doc, parts, look=None, tags=(), vars=None, needs=(), place=None,
                 listed=True, name=None, icon=None):
        self.key, self.group, self.title, self.doc = key, group, title, doc
        self.name = name or key           # what a new object made from it is called (never one of ApkPy's names)
        self.icon = icon or look          # the starter picture on its card
        self.parts = list(parts)
        self.look = look                  # a picture of starter_art, for an object that has none
        self.tags = list(tags)
        self.vars = dict(vars or {})      # game variables it uses, with their starting value
        self.needs = list(needs)          # other objects it uses: [(prefab name, recipe key, place)]
        self.place = place                # a new one goes in the start scene: "world", or ("ui", x, y)
        self.listed = listed              # shown in the chooser (False: only made for another recipe)

    @property
    def alone(self):
        """It makes an object of its own (it has a look, or a place on the screen); else it is only added to one."""
        return bool(self.look or self.place)


LOSE = 'exit_game({"result": "lose"})'

RECIPES = [
    Recipe("runner", "Players", "Runs and jumps",
           "Arrows or buttons to run, space or a tap on the jump button to jump. Three lives: a hit sends it back to "
           "the last checkpoint.",
           ["Collider(size=<size>)", "Body(gravity=900, max_fall=420)", "PlatformerController(speed=110, jump=300)",
            'Health(3, var="lives", on_hurt=[respawn()], on_death=[%s])' % LOSE],
           look="hero", tags=["player"], vars={"lives": 3}, place="world"),
    Recipe("walker", "Players", "Walks, seen from above",
           "Goes where the finger is, or with the arrows. Walls stop it. Three lives.",
           ["Collider(size=<size>)", "Body(gravity=0)", "TopDownController(speed=90)",
            'Health(3, var="lives", on_death=[%s])' % LOSE],
           look="hero", tags=["player"], vars={"lives": 3}, place="world"),
    Recipe("stomper", "Enemies", "Walks back and forth",
           "Turns at walls and edges. Jump on it to beat it; touching it from the side hurts.",
           ["Collider(size=<size>)", "Body(gravity=900)", "Patrol(speed=30, distance=48)",
            'OnCollide("player", destroy(), impulse((0, -230), "other", keep_x=True), side="top")',
            'OnCollide("player", damage(), side="sides")'],
           look="slime", tags=["enemy"], place="world"),
    Recipe("chaser", "Enemies", "Chases you when you come close",
           "Wakes up when the player is near and flies at it, through walls. Two hits beat it.",
           ["Collider(size=<size>)", "Body(gravity=0, collide=False)", 'Follow(tag="player", speed=55, range=110)',
            "Health(2, invulnerable=0.2)", 'OnCollide("player", damage())'],
           look="bat", tags=["enemy"], place="world"),
    Recipe("turret", "Enemies", "Shoots at you",
           "Stays where it is and fires at the player when it comes in range. Three hits beat it.",
           ["Collider(size=<size>, solid=True)",
            'Shooter(<prefab:enemy_bullet>, aim="player", range=150, every=1.4, speed=110, sound=<sound:laser>, '
            'volume=0.4)',
            "Health(3, invulnerable=0.2)"],
           look="turret", tags=["enemy"], needs=[("enemy_bullet", "enemy_bullet", None)], place="world"),
    Recipe("shoots", "Shooting", "Shoots by itself",
           "Fires up every moment, like a ship. Its bullets hurt what is tagged enemy.",
           ["Shooter(<prefab:bullet>, every=0.35, speed=260, direction=(0, -1), sound=<sound:laser>, volume=0.4)"],
           needs=[("bullet", "bullet", None)], icon="bullet"),
    Recipe("shoots_button", "Shooting", "Shoots with a button",
           "Fires the way it looks while F, or the round button on the screen, is held.",
           ['Shooter(<prefab:bullet>, key="f", direction=(1, 0), face=True, every=0.25, speed=260, '
            "sound=<sound:laser>, volume=0.4)"],
           needs=[("bullet", "bullet", None), ("fire_button", "fire_button", ("ui", -30, -30))], icon="bullet"),
    Recipe("bullet", "Shooting", "A bullet",
           "Flies until it hits something tagged enemy, and hurts it.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("enemy", damage(), destroy())', "Lifetime(1.5)"],
           look="bullet", tags=["bullet"]),
    Recipe("enemy_bullet", "Shooting", "An enemy's bullet",
           "Flies until it hits the player, and hurts it.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("player", damage(), destroy())', "Lifetime(3)"],
           look="enemy_bullet", tags=["enemy_bullet"]),
    Recipe("coin", "Things", "A coin to pick up",
           "Adds one to coins, with a sound.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("player", var_add("coins"), sound(<sound:coin>), destroy())'],
           look="coin", tags=["coin"], vars={"coins": 0}, place="world"),
    Recipe("life", "Things", "A life to pick up",
           "Gives the player back a life, up to what it started with.",
           ["Collider(size=<size>, trigger=True)",
            'OnCollide("player", heal(), sound(<sound:power up>), destroy())'],
           look="heart", tags=["life"], place="world"),
    Recipe("spikes", "Things", "Hurts when touched",
           "Spikes, lava, fire: takes a life now and then while the player stays on it.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("player", damage(), again=0.6)'],
           look="spikes", tags=["danger"], place="world"),
    Recipe("key", "Things", "A key",
           "Adds one to keys. Doors take one to open.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("player", var_add("keys"), sound(<sound:coin>), destroy())'],
           look="key", tags=["key"], vars={"keys": 0}, place="world"),
    Recipe("door", "Things", "A door that needs a key",
           "Closed until the player touches it with a key; then it opens and the key is spent.",
           ["Collider(size=<size>, solid=True)",
            'OnCollide("player", only_if("keys >= 1", var_add("keys", -1), sound(<sound:power up>), destroy()))'],
           look="door", tags=["door"], vars={"keys": 0}, place="world"),
    Recipe("checkpoint", "Things", "A checkpoint",
           "After touching it, a player that is hurt comes back here.",
           ["Collider(size=<size>, trigger=True)", 'OnCollide("player", checkpoint(), sound(<sound:click>))'],
           look="flag", tags=["checkpoint"], place="world", name="flag"),
    Recipe("goal", "Things", "The end of the level",
           "Touch it to win. The best number of coins is kept as best.",
           ["Collider(size=<size>, trigger=True)",
            'OnCollide("player", sound(<sound:win>), store_max("best", "coins"), '
            'exit_game({"result": "win", "score": "{coins}"}))'],
           look="star", tags=["goal"], vars={"coins": 0}, place="world"),
    Recipe("talker", "Characters", "Talks to you",
           "Tap it (close by) and it says its lines in a box at the bottom; the game waits meanwhile.",
           ['Talk(["Hi! Nice to see someone new.", "There is more to find further on."])'],
           look="friend", tags=["friend"], place="world"),
    Recipe("welcome", "Characters", "Says something when the level starts",
           "A box with a few lines as the scene starts: a welcome, how to play.",
           ['Talk(["Welcome!", "Tap to go on."], start="scene", who="")'],
           place=("ui", 0, 0), icon="friend"),
    Recipe("hearts", "On the screen", "Hearts for the lives",
           "One heart for each life; the lost ones show empty.",
           ['Icons("lives", <art:heart>, frame=0, empty=<art:heart>, empty_frame=1)'],
           vars={"lives": 3}, place=("ui", 8, 12), icon="heart"),
    Recipe("coins_text", "On the screen", "How many coins",
           "A text that shows the coins as they change.",
           ['Text("Coins: {coins}", size=<text>)'],
           vars={"coins": 0}, place=("ui", 8, 30), icon="coin"),
    Recipe("fire_button", "On the screen", "A fire button",
           "A round button that holds F while it is pressed.",
           ['Shape(shape="circle", radius=18, color="#e04a4a", alpha=0.7)', 'TouchButton("f", radius=18)'],
           place=("ui", -30, -30), listed=False),
]

BY_KEY = {r.key: r for r in RECIPES}
LOOKS = ("Sprite", "Shape", "Text", "Billboard", "Canvas", "Panel", "Icons", "Block", "Plane")
SOUND_NAMES = {"power up": "power_up"}


def listed():
    """{group: [recipe]} in the order of GROUPS."""
    out = {g: [] for g in GROUPS}
    for r in RECIPES:
        if r.listed:
            out[r.group].append(r)
    return out


class Cook:
    """Applies recipes to the game's code (GameCode): what it adds, it writes into game/main.py."""

    def __init__(self, code):
        self.code = code
        self.main = code.main
        self.files = []          # files it wrote into assets/
        self.made = []           # objects it made for a recipe that needs them (a bullet, a button)
        self.warnings = []       # what it could not do, for the person to do
        self.parts, self.put_in = [], None

    # ── the assets a recipe brings ──

    def art(self, key):
        """The name of the starter picture key in main.py: declared now (and written into assets/) if needed."""
        there = os.path.exists(os.path.join(self.code.root, "assets", key + ".png"))
        rel = starter_art.write(self.code.root, key)
        if not there:
            self.files.append(rel)
        for name, kind, path in self.main.assets():
            if path == rel:
                return name
        w, h = starter_art.frame_size(key)
        frames = starter_art.ART[key][1]
        name = self.free_name(key + ("_sheet" if frames > 1 else "_img"))
        if frames > 1:
            line = "%s = assets.sheet(%s, frame=(%d, %d))" % (name, literal(rel), w, h)
        else:
            line = "%s = assets.image(%s)" % (name, literal(rel))
        self.declare(line)
        return name

    def sound(self, kind):
        file = SOUND_NAMES.get(kind, kind)
        rel = "assets/%s.wav" % file
        path = os.path.join(self.code.root, "assets", file + ".wav")
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            synth.write_wav(path, synth.make_sound(kind))
            self.files.append(rel)
        for name, _, used in self.main.assets():
            if used == rel:
                return name
        name = self.free_name(file + "_sound")
        self.declare("%s = assets.sound(%s)" % (name, literal(rel)))
        return name

    def declare(self, line):
        main = self.main
        last = main.find("asset") or main.find("game") or main.find("import")
        main.add_statement(line, after=last[-1] if last else None, blank_lines=0 if main.find("asset") else 1)

    def free_name(self, word):
        taken = {p.name for s in self.code.files() for p in s.pieces if p.name} | api_names()
        if word not in taken:
            return word
        return next("%s_%d" % (word, n) for n in range(2, 999) if "%s_%d" % (word, n) not in taken)

    # ── what it writes ──

    def fill(self, text, size):
        """The placeholders of a part: <size>, <text>, <art:x>, <sound:x>, <prefab:x>."""
        w, h = self.code.game_size()

        def one(m):
            kind, _, what = m.group(1).partition(":")
            if kind == "size":
                return "(%d, %d)" % size
            if kind == "text":
                return str(max(10, int(round(h / 28.0))))
            if kind == "art":
                return self.art(what)
            if kind == "sound":
                return self.sound(what)
            if kind == "prefab":
                return self.prefab(what, BY_KEY[what]) + "()"
            raise ValueError(m.group(0))
        return re.sub(r"<([a-z_]+(?::[a-z _]+)?)>", one, text)

    def prefab(self, name, recipe, place=None):
        """The name of the object a recipe needs: the one called name, or a new one made now from recipe."""
        source, piece = self.code.prefab(name)
        if piece is not None:
            return name
        word = self.new_object(name, recipe, place=place)
        self.made.append(word)
        return word

    def new_object(self, name, recipe, place=None, put=True):
        """A new @prefab from a recipe (None: an object with a star and a collider), put in the start scene when
        put. Returns its name; its components are in self.parts, and the scene it went into in self.put_in."""
        main = self.main
        word = self.free_name(slug(name))
        look_key = recipe.look if recipe is not None else "star"
        parts = [self.sprite(look_key)] if look_key else []
        if recipe is None:
            parts.append("Collider(size=(12, 12))")
        tags = recipe.tags if recipe is not None else [word]
        text = prefab_text(word, word, parts, tags=tags)
        anchor = (main.find("prefab") or main.find("script") or main.find("function") or main.find("asset")
                  or main.find("constant") or main.find("game") or main.find("import"))
        main.add_statement(text, after=anchor[-1] if anchor else None)
        added = ["Sprite"] if look_key else []
        if recipe is not None:
            added += self.apply(word, recipe, tidy=True)[0]
        where = place if place is not None else (recipe.place if recipe is not None else "world")
        scene = self.put(word, where, recipe) if put and where else None
        self.parts, self.put_in = added, scene
        return word

    def sprite(self, key):
        image = self.art(key)
        if starter_art.ART[key][1] > 1:
            return 'Sprite(%s, frame=0, filter="nearest")' % image
        return 'Sprite(%s, filter="nearest")' % image

    def put(self, word, where, recipe=None):
        """word() into the start scene: in the middle of the world, or on the screen at (x, y) (from the right or
        the bottom when negative)."""
        scene = self.start_scene()
        if scene is None:
            return None
        w, h = self.code.game_size()
        corner = ""
        if where == "world":
            at, ui = (w // 2, h // 2), False
        else:
            x, y = where[1], where[2]
            at, ui = self.free_spot(scene, (w + x if x < 0 else x, h + y if y < 0 else y), h), True
            # from the right or the bottom: it keeps to that corner when a longer phone shows more (scale="expand")
            if x < 0 or y < 0:
                corner = ', anchor="%s-%s"' % ("bottom" if y < 0 else "top", "right" if x < 0 else "left")
        scale = ""
        if ui and recipe is not None and recipe.key == "hearts":
            scale = ", scale=%d" % (3 if h >= 400 else 2)          # 8 pixels: too small on any screen
        text = "%s.add(%s(), at=(%d, %d)%s%s%s)" % (scene.name, word, at[0], at[1], ", ui=True" if ui else "", corner,
                                                   scale)
        adds = self.main.find("add", scene.name)
        self.main.add_statement(text, after=adds[-1] if adds else scene, blank_lines=0 if adds else 1)
        return scene.name

    def free_spot(self, scene, at, h):
        """at, or the nearest place above it (in the bottom half of the screen) or under it (in the top half) where
        nothing else on the screen is: a fire button not on the jump button, hearts not on the text of the coins."""
        taken = []
        for piece in self.main.find("add", scene.name):
            ui, where = piece.call.get("ui"), piece.call.get("at")
            on_screen = ui is not None and ui.kind == "literal" and ui.value is True
            if on_screen and where is not None and where.kind == "literal" and len(where.value) == 2:
                taken.append(tuple(where.value))
        x, y = at
        up = y > h / 2
        for _ in range(12):
            if all(abs(x - tx) >= 40 or abs(y - ty) >= (40 if up else 16) for tx, ty in taken):
                break
            y += -44 if up else 18
        return (x, y)

    def start_scene(self):
        scenes = self.code.scenes()
        for s in scenes:
            start = s.call.get("start")
            if start is not None and start.kind == "literal" and start.value is True:
                return s
        return scenes[0] if scenes else None

    def apply(self, name, recipe, tidy=False):
        """Adds the recipe to the object called name. Returns (added, kept): the components written and those it
        had already. tidy: write the object again a component on each line (a new one; an old one only when a line
        got too long)."""
        source, piece = self.code.prefab(name)
        if piece is None or piece.entity is None:
            raise ValueError("%s is written as code: the Studio cannot add to it" % name)
        return self.apply_at(source, piece.entity.path, recipe, tidy)

    def apply_at(self, source, path, recipe, tidy=False):
        """apply() on the Entity(...) at path in source: an object's, or one written into a scene."""
        for needed, key, place in recipe.needs:
            self.prefab(needed, BY_KEY[key], place=place)
        entity = source.at(path)
        had = [v for v in entity.args[1:] if isinstance(v, Call)]
        names = [v.func for v in had]
        tags_on_collide = {self.first_text(v) for v in had if v.func == "OnCollide"}
        added, kept = [], []
        if recipe.look and not any(n in LOOKS for n in names):
            source.insert(source.at(path), self.sprite(recipe.look), index=1)
            added.append("Sprite")
        size = self.collider_size(source, source.at(path))
        for part in recipe.parts:
            func = part.split("(", 1)[0]
            if func == "OnCollide":
                tag = re.match(r'OnCollide\("([^"]*)"', part)
                if tag and tag.group(1) in tags_on_collide:
                    kept.append(func)
                    continue
            elif func in names:
                kept.append(func)
                continue
            source.insert(source.at(path), self.fill(part, size))
            added.append(func)
        self.add_tags(source, path, recipe.tags)
        self.add_vars(recipe.vars)
        self.check_damage(recipe)
        entity = source.at(path)
        lines = source.text[source.lines.line_start(entity.start):source.lines.line_end(entity.end)].splitlines()
        if added and (tidy or any(len(line) > WIDTH for line in lines)):
            source.tidy_call(entity)
        return added, kept

    def check_damage(self, recipe):
        """damage() only hurts what has a Health: says which objects with the tag it hurts have none."""
        for part in recipe.parts:
            m = re.match(r'OnCollide\("([^"]+)".*\bdamage\(\)', part)
            if not m:
                continue
            tag = m.group(1)
            tagged, healthy = [], False
            for _, piece in self.code.prefabs():
                if piece.entity is None or tag not in self.tags_of(piece.entity):
                    continue
                tagged.append(piece.name)
                healthy = healthy or any(isinstance(v, Call) and v.func == "Health" for v in piece.entity.args[1:])
            if tagged and not healthy:
                one = len(tagged) == 1
                self.warnings.append("The object%s %s %s no Health, so damage() does not hurt %s yet: add one (Add "
                                     "a component, Play, Health)." % ("" if one else "s", and_list(tagged),
                                                                      "has" if one else "have", "it" if one else "them"))

    @staticmethod
    def tags_of(entity):
        tags = entity.get("tags")
        return list(tags.value) if tags is not None and tags.kind == "literal" else []

    @staticmethod
    def first_text(call):
        first = call.get(0)
        return first.value if first is not None and first.kind == "literal" else None

    def collider_size(self, source, entity):
        """A box a little smaller than the picture (feet and head that touch, not the air around them)."""
        for v in entity.args[1:]:
            if not isinstance(v, Call) or v.func != "Sprite":
                continue
            image = v.get(0) if v.get(0) is not None else v.get("image")
            if image is None or image.kind != "name":
                continue
            frame = self.code.sheet_frame(source, image.name)
            if frame is None:
                _, rel = self.code.asset_path(source, image.name)
                frame = self.code.picture_size(rel) if rel else None
            if frame:
                w, h = frame
                return (max(4, w - 4 if w > 8 else w), max(4, h - 2 if h > 8 else h))
        return (12, 12)

    def add_tags(self, source, path, tags):
        if not tags:
            return
        entity = source.at(path)
        here = entity.get("tags")
        if here is None:
            source.insert(entity, "tags=%s" % literal(list(tags)), len(entity.items))
            return
        if here.kind != "literal":
            return
        merged = list(here.value) + [t for t in tags if t not in here.value]
        if merged != list(here.value):
            source.set(here, literal(merged))

    def add_vars(self, wanted):
        if not wanted:
            return
        main = self.main
        call = self.code.game_call()
        if call is None:
            return
        one_line = "\n" not in call.text
        here = call.get("vars")
        if here is None:
            main.insert(call, "vars=%s" % literal(dict(wanted)), len(call.items))
        elif here.kind != "literal":
            self.warnings.append("Add the variables %s to Game(vars=...): they are written as code there."
                                 % ", ".join(wanted))
            return
        else:
            merged = dict(here.value)
            for k, v in wanted.items():
                merged.setdefault(k, v)
            if merged == here.value:
                return
            main.set(here, literal(merged))
        if one_line:
            main.refit(main.at(call.path))

    # ── what it says ──

    def summary(self, what, added, kept, scene=None):
        """What a recipe did, in a few sentences: what is the object ("coin"); scene, the scene a new one was put
        in (a new object is said as made, an old one as added to). What the person still has to do comes after a
        line break."""
        out = []
        if kept is None:
            out.append("Made %s: %s." % (what, and_list(unique(added))))
            if scene:
                out.append("One is in the scene %s; put more there from Scenes." % scene)
        elif added:
            out.append("Added %s to %s." % (and_list(unique(added)), what))
            if kept:
                out.append("It had %s already: kept as it was." % and_list(unique(kept)))
        else:
            out.append("%s does all of it already: nothing changed." % what)
        if self.made:
            out.append("Made %s too." % and_list(["%s()" % m for m in self.made]))
        if self.files:
            out.append("New in assets: %s." % and_list([os.path.basename(f) for f in self.files]))
        return " ".join(out) + ("\n" + " ".join(self.warnings) if self.warnings else "")


def unique(items):
    return [x for n, x in enumerate(items) if x not in items[:n]]


def and_list(items):
    """a, b and c."""
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]
