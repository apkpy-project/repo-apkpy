package apkpygame.tests;

import apkpygame.core.Entity;
import apkpygame.core.Game;
import apkpygame.core.components.Health;
import apkpygame.core.components.Icons;
import apkpygame.core.components.Sprite;
import apkpygame.core.components.Talk;
import apkpygame.core.components.Text;
import apkpygame.testkit.HeadlessPlatform;

/**
 * Game systems with no code: health and damage, shooting, enemies that wake up, characters that talk,
 * checkpoints, high scores, icons for a variable, and a new game each time (seed 0).
 *     python tools/game/test_engine.py
 */
public final class SystemsTests {
    private static int passed, failed;

    public static void main(String[] args) {
        run("health: a hit, safe and blinking for a while, then the next; destroyed at 0", new Check() { public void run() { health(); } });
        run("health with var: the points are the variable; heal stops at max; var_add to 0 kills", new Check() { public void run() { healthVar(); } });
        run("shooter aims at the nearest tag, the bullet's damage kills, on_death runs", new Check() { public void run() { shooterAims(); } });
        run("shooter: range, a key that must be held, face turns with flip_x", new Check() { public void run() { shooterKeys(); } });
        run("follow with range: still far away, follows when close", new Check() { public void run() { followRange(); } });
        run("on_collide again: runs again while they keep touching", new Check() { public void run() { again(); } });
        run("talk near: box at the bottom, world paused, taps go through the lines, on_end once", new Check() { public void run() { talkNear(); } });
        run("talk: letters one by one; a tap shows the whole line first", new Check() { public void run() { talkLetters(); } });
        run("checkpoint: respawn goes back there", new Check() { public void run() { checkpoint(); } });
        run("store_max keeps the best", new Check() { public void run() { storeMax(); } });
        run("icons: one per unit, empty ones up to the most it had or max", new Check() { public void run() { icons(); } });
        run("seed 0: a new game each time, the seed in the journal brings it back", new Check() { public void run() { seedZero(); } });
        System.out.println();
        System.out.println(passed + " passed, " + failed + " failed");
        System.exit(failed == 0 ? 0 : 1);
    }

    interface Check {
        void run();
    }

    private static void run(String name, Check check) {
        try {
            check.run();
            passed++;
            System.out.println("  ok    " + name);
        } catch (Throwable t) {
            failed++;
            System.out.println("  FAIL  " + name + ": " + t);
        }
    }

    private static void ok(boolean c, String what) {
        if (!c) throw new AssertionError(what);
    }

    private static void near(double a, double b, double eps, String what) {
        if (Math.abs(a - b) > eps) throw new AssertionError(what + ": " + a + " != " + b);
    }

    static final String GAME = "{\"format\":1,\"size\":[320,240],\"vars\":{\"lives\":3,\"score\":0}}";

    static Game game(String gameJson, String entities) {
        HeadlessPlatform.MemoryAssets a = assets(gameJson, entities);
        Game g = Game.load(new HeadlessPlatform(a));
        g.start("main", "");
        g.viewport.update(320, 240);
        return g;
    }

    static Game game(String entities) {
        return game(GAME, entities);
    }

    static HeadlessPlatform.MemoryAssets assets(String gameJson, String entities) {
        return new HeadlessPlatform.MemoryAssets().put("game.json", gameJson)
                .put("s.png", GameplayTests.png(16, 16)).put("h.png", GameplayTests.png(24, 8))
                .put("scenes/main.json", "{\"format\":1,\"entities\":[" + entities + "]}");
    }

    static void steps(Game g, int n) {
        for (int i = 0; i < n; i++) g.step();
    }

    static void tap(Game g, double x, double y) {
        g.input.pointerDown(0, x, y);
        g.step();
        g.input.pointerUp(0, x, y);
        g.step();
    }

    // ── tests ────────────────────────────────────────────────────────────

    static void health() {
        // hits itself every 0.1 s: one hit, then 0.5 s safe, then the next
        Game g = game("{\"name\":\"hero\",\"components\":[{\"type\":\"Sprite\",\"image\":\"s.png\"},"
                + "{\"type\":\"Health\",\"hp\":3,\"invulnerable\":0.5},{\"type\":\"Timer\",\"every\":0.1,"
                + "\"actions\":[{\"do\":\"damage\",\"target\":\"self\"}]}]}");
        Entity hero = g.scene().find("hero");
        Health h = hero.get(Health.class);
        Sprite s = hero.get(Sprite.class);
        steps(g, 7);
        near(h.current(), 2, 0, "the first hit");
        boolean hidden = false;
        for (int i = 0; i < 25; i++) {
            g.step();
            if (!s.visible) hidden = true;
        }
        ok(hidden, "it blinked while safe");
        near(h.current(), 2, 0, "no hit while safe");
        steps(g, 15);
        near(h.current(), 1, 0, "the next hit after the safe time");
        steps(g, 40);
        ok(g.scene().find("hero") == null, "destroyed at 0 (no on_death)");
    }

    static void healthVar() {
        Game g = game("{\"name\":\"hero\",\"components\":[{\"type\":\"Health\",\"hp\":3,\"var\":\"lives\",\"invulnerable\":0,"
                + "\"on_death\":[{\"do\":\"var_add\",\"var\":\"deaths\"}]}]}");
        Health h = g.scene().find("hero").get(Health.class);
        g.step();
        h.damage(1, null);
        near(g.var("lives"), 2, 0, "the variable is the points");
        h.heal(5);
        near(g.var("lives"), 3, 0, "heal stops at max (hp)");
        g.setVar("lives", 0);
        g.step();
        ok(h.isDead(), "the variable went to 0 another way: dead");
        near(g.var("deaths"), 1, 0, "on_death ran");
        ok(g.scene().find("hero") != null, "with on_death, not destroyed");
        h.damage(1, null);
        near(g.var("deaths"), 1, 0, "dead stays dead");
    }

    static final String BULLET = "{\"name\":\"bullet\",\"tags\":[\"bullet\"],\"components\":[{\"type\":\"Collider\",\"size\":[4,4],"
            + "\"trigger\":true},{\"type\":\"OnCollide\",\"tag\":\"enemy\",\"actions\":[{\"do\":\"damage\"},{\"do\":\"destroy\"}]},"
            + "{\"type\":\"Lifetime\",\"seconds\":2}]}";

    static String enemy(double x, double y) {
        return "{\"name\":\"enemy\",\"tags\":[\"enemy\"],\"transform\":{\"x\":" + x + ",\"y\":" + y + "},\"components\":["
                + "{\"type\":\"Collider\",\"size\":[16,16]},{\"type\":\"Health\",\"hp\":2,\"invulnerable\":0,"
                + "\"on_death\":[{\"do\":\"var_add\",\"var\":\"score\",\"amount\":10},{\"do\":\"destroy\"}]}]}";
    }

    static void shooterAims() {
        Game g = game("{\"name\":\"gun\",\"transform\":{\"x\":40,\"y\":40},\"components\":[{\"type\":\"Shooter\",\"bullet\":"
                + BULLET + ",\"every\":0.25,\"speed\":240,\"aim\":\"enemy\"}]}," + enemy(200, 160));
        steps(g, 10);
        ok(g.scene().count("bullet") >= 1, "fired");
        Entity b = g.scene().withTag("bullet").get(0);
        ok(b.transform.x > 40 && b.transform.y > 40, "towards the enemy (down and right)");
        steps(g, 120);
        ok(g.scene().find("enemy") == null, "two hits: dead");
        near(g.var("score"), 10, 0, "on_death ran once");
        int left = g.scene().count("bullet");
        steps(g, 30);
        ok(g.scene().count("bullet") <= left, "no target: no new shots");
    }

    static void shooterKeys() {
        Game far = game("{\"name\":\"gun\",\"transform\":{\"x\":40,\"y\":40},\"components\":[{\"type\":\"Shooter\",\"bullet\":"
                + BULLET + ",\"aim\":\"enemy\",\"range\":50}]}," + enemy(200, 160));
        steps(far, 60);
        ok(far.scene().count("bullet") == 0, "out of range: no shot");

        Game g = game("{\"name\":\"hero\",\"transform\":{\"x\":100,\"y\":100},\"components\":[{\"type\":\"Sprite\",\"image\":\"s.png\"},"
                + "{\"type\":\"Shooter\",\"bullet\":" + BULLET + ",\"key\":\"space\",\"direction\":[1,0],\"face\":true,"
                + "\"every\":0.2,\"offset\":[8,0]}]}");
        steps(g, 30);
        ok(g.scene().count("bullet") == 0, "no key: no shot");
        g.input.keyDown("space");
        g.step();
        ok(g.scene().count("bullet") == 1, "held: the first shot at once");
        Entity right = g.scene().withTag("bullet").get(0);
        near(right.transform.x, 108, 1e-9, "from the offset");
        steps(g, 5);
        ok(right.transform.x > 108, "going right");
        g.input.keyUp("space");
        steps(g, 20);
        g.scene().find("hero").get(Sprite.class).flipX = true;
        int before = g.scene().count("bullet");
        g.input.keyDown("space");
        steps(g, 2);
        ok(g.scene().count("bullet") == before + 1, "shot again");
        Entity left = null;
        for (Entity e : g.scene().withTag("bullet")) if (e != right && (left == null || e.id() > left.id())) left = e;
        ok(left != null && left.transform.x < 100, "flip_x: shoots left, from the other side: " + (left == null ? "-" : left.transform.x));
    }

    static void followRange() {
        Game g = game("{\"name\":\"p\",\"tags\":[\"player\"],\"transform\":{\"x\":20,\"y\":100}},"
                + "{\"name\":\"bat\",\"transform\":{\"x\":200,\"y\":100},\"components\":[{\"type\":\"Follow\",\"tag\":\"player\","
                + "\"speed\":60,\"range\":80}]}");
        steps(g, 60);
        near(g.scene().find("bat").transform.x, 200, 0, "asleep far away");
        g.scene().find("p").transform.x = 150;
        steps(g, 30);
        ok(g.scene().find("bat").transform.x < 200, "awake and coming: " + g.scene().find("bat").transform.x);
    }

    static void again() {
        String player = "{\"name\":\"p\",\"tags\":[\"player\"],\"transform\":{\"x\":100,\"y\":100},\"components\":["
                + "{\"type\":\"Collider\",\"size\":[10,10]}]}";
        Game g = game(player + ",{\"name\":\"lava\",\"transform\":{\"x\":100,\"y\":100},\"components\":[{\"type\":\"Collider\","
                + "\"size\":[40,10],\"trigger\":true},{\"type\":\"OnCollide\",\"tag\":\"player\",\"again\":0.25,"
                + "\"actions\":[{\"do\":\"var_add\",\"var\":\"burns\"}]}]}");
        steps(g, 10);
        near(g.var("burns"), 1, 0, "touching for a moment: once");
        steps(g, 51);
        near(g.var("burns"), 5, 0, "at 0, 0.25, 0.5, 0.75 and 1 s");
        g.scene().find("p").transform.x = 300;
        steps(g, 60);
        near(g.var("burns"), 5, 0, "gone: no more");
        Game once = game(player + ",{\"name\":\"lava\",\"transform\":{\"x\":100,\"y\":100},\"components\":[{\"type\":\"Collider\","
                + "\"size\":[40,10],\"trigger\":true},{\"type\":\"OnCollide\",\"tag\":\"player\","
                + "\"actions\":[{\"do\":\"var_add\",\"var\":\"burns\"}]}]}");
        steps(once, 61);
        near(once.var("burns"), 1, 0, "without again: once");
    }

    static String npc(String extra) {
        return "{\"name\":\"ana\",\"transform\":{\"x\":100,\"y\":100},\"components\":[{\"type\":\"Shape\",\"size\":[12,16]},"
                + "{\"type\":\"Talk\",\"lines\":[\"Hello there!\",\"Take this key.\"],\"start\":\"near\",\"range\":30,"
                + extra + "\"on_end\":[{\"do\":\"var_add\",\"var\":\"keys\"}]}]}";
    }

    static void talkNear() {
        Game g = game(npc("\"speed\":0,\"again\":false,") + ",{\"name\":\"p\",\"tags\":[\"player\"],\"transform\":{\"x\":20,\"y\":100},"
                + "\"components\":[{\"type\":\"Mover\",\"velocity\":[0,0]}]}");
        steps(g, 10);
        ok(g.scene().find("talk") == null, "far: silent");
        g.scene().find("p").transform.x = 80;
        steps(g, 2);
        Entity box = g.scene().find("talk");
        ok(box != null && box.ui, "near: the box opens, on the screen");
        ok(box.transform.y > 180, "at the bottom: " + box.transform.y);
        ok(g.scene().isPaused("world"), "the world waits");
        Text t = box.child("talk-text").get(Text.class);
        ok(t.text.equals("Hello there!"), t.text);
        tap(g, 160, 220);
        ok(t.text.equals("Take this key."), "a tap: the next line");
        near(g.var("keys"), 0, 0, "not yet");
        tap(g, 160, 220);
        ok(g.scene().find("talk") == null, "the last tap closes it");
        ok(!g.scene().isPaused("world"), "the world goes on");
        near(g.var("keys"), 1, 0, "on_end ran");
        g.scene().find("p").transform.x = 0;
        steps(g, 3);
        g.scene().find("p").transform.x = 90;
        steps(g, 3);
        ok(g.scene().find("talk") == null, "again=False: only once");
    }

    static void talkLetters() {
        Game g = game(npc("\"speed\":30,\"start\":\"scene\",\"who\":\"\",") .replace("\"start\":\"near\",", ""));
        steps(g, 2);
        Entity box = g.scene().find("talk");
        ok(box != null, "start=scene: open at once");
        Text t = box.child("talk-text").get(Text.class);
        ok(t.visibleChars >= 0 && t.visibleChars < 3, "letter by letter: " + t.visibleChars);
        steps(g, 10);
        ok(t.visibleChars > 2, "more letters: " + t.visibleChars);
        tap(g, 160, 220);
        ok(t.visibleChars == -1 && t.text.equals("Hello there!"), "a tap shows the whole line first");
        tap(g, 160, 220);
        ok(t.text.equals("Take this key."), "then the next");
        g.input.keyDown("jump");
        steps(g, 1);
        g.input.keyUp("jump");
        ok(t.visibleChars == -1, "the jump button moves it on too, as a tap");
    }

    static void checkpoint() {
        Game g = game("{\"name\":\"p\",\"tags\":[\"player\"],\"transform\":{\"x\":20,\"y\":100},\"components\":["
                + "{\"type\":\"Collider\",\"size\":[10,10]}]},"
                + "{\"name\":\"flag\",\"transform\":{\"x\":150,\"y\":100},\"components\":[{\"type\":\"Collider\",\"size\":[10,30],"
                + "\"trigger\":true},{\"type\":\"OnCollide\",\"tag\":\"player\",\"actions\":[{\"do\":\"checkpoint\"}]}]},"
                + "{\"name\":\"pit\",\"transform\":{\"x\":250,\"y\":100},\"components\":[{\"type\":\"Collider\",\"size\":[10,30],"
                + "\"trigger\":true},{\"type\":\"OnCollide\",\"tag\":\"player\",\"actions\":[{\"do\":\"respawn\",\"target\":\"other\"}]}]}");
        Entity p = g.scene().find("p");
        steps(g, 2);
        p.transform.x = 150;
        steps(g, 2);
        p.transform.x = 250;
        steps(g, 2);
        near(p.transform.x, 150, 1e-9, "back at the checkpoint, not the start");
    }

    static void storeMax() {
        Game g = game("{\"name\":\"t\",\"components\":[{\"type\":\"Timer\",\"every\":0.1,\"actions\":["
                + "{\"do\":\"store_max\",\"key\":\"best\",\"var\":\"score\"}]}]}");
        g.setVar("score", 5);
        steps(g, 7);
        ok(g.platform.store().get("best").equals("5"), "empty: written " + g.platform.store().get("best"));
        g.setVar("score", 3);
        steps(g, 7);
        ok(g.platform.store().get("best").equals("5"), "lower: kept");
        g.setVar("score", 8);
        steps(g, 7);
        ok(g.platform.store().get("best").equals("8"), "higher: written");
    }

    static void icons() {
        Game g = game("{\"name\":\"hearts\",\"ui\":true,\"components\":[{\"type\":\"Icons\",\"var\":\"lives\",\"image\":\"h.png\","
                + "\"region\":[0,0,8,8],\"empty\":\"h.png\",\"empty_region\":[8,0,8,8]}]},"
                + "{\"name\":\"keys\",\"ui\":true,\"components\":[{\"type\":\"Icons\",\"var\":\"keys\",\"image\":\"s.png\",\"max\":4,"
                + "\"empty\":\"s.png\"}]}");
        steps(g, 1);
        Icons hearts = g.scene().find("hearts").get(Icons.class), keys = g.scene().find("keys").get(Icons.class);
        ok(hearts.full() == 3 && hearts.places() == 3, "3 lives");
        ok(hearts.srcW == 8 && hearts.emptyX == 8, "a frame of the sheet for each");
        g.setVar("lives", 1);
        steps(g, 1);
        ok(hearts.full() == 1 && hearts.places() == 3, "1 full of the 3 it had");
        ok(keys.full() == 0 && keys.places() == 4, "max 4: four empty places");
        g.setVar("keys", 6);
        steps(g, 1);
        ok(keys.full() == 6 && keys.places() == 4, "never more than max places");
    }

    static void seedZero() {
        String zero = "{\"format\":1,\"size\":[320,240],\"seed\":0}";
        String spawner = "{\"name\":\"s\",\"components\":[{\"type\":\"Spawner\",\"every\":0.2,\"area\":[0,0,300,200],"
                + "\"entity\":{\"name\":\"rock\",\"tags\":[\"rock\"],\"components\":[]}}]},"
                + "{\"name\":\"t\",\"components\":[{\"type\":\"Timer\",\"every\":1,\"repeat\":false,"
                + "\"actions\":[{\"do\":\"open\",\"screen\":\"pause_menu\"}]}]}";
        HeadlessPlatform.MemoryAssets a = assets(zero, spawner);
        Game one = Game.load(new HeadlessPlatform(a)), two = Game.load(new HeadlessPlatform(a));
        ok(one.seed != two.seed, "two games, two seeds: " + one.seed + " " + two.seed);
        ok(one.seed > 0 && one.seed < (1L << 31), "fits a JSON number");
        one.start("main", "");
        one.viewport.update(320, 240);
        steps(one, 80);
        ok(one.isEnded() && one.endJson().contains("pause_menu"), "suspended");
        String saved = one.journalJson();
        ok(saved.contains("\"seed\":" + one.seed), "the seed is in the journal");
        Game back = Game.restore(new HeadlessPlatform(a), saved);
        ok(back.stateHash().equals(one.stateHash()), "brought back with its seed: " + back.stateHash() + " vs " + one.stateHash());
        Game.seedForZero = 1;
        try {
            ok(Game.load(new HeadlessPlatform(a)).seed == 1, "replays and pictures: seed 1");
        } finally {
            Game.seedForZero = 0;
        }
        Game fixed = Game.load(new HeadlessPlatform(assets(GAME, spawner)));
        ok(fixed.seed == 1, "a game without seed keeps 1");
    }
}
