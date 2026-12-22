package apkpygame.tests;

import apkpygame.core.Entity;
import apkpygame.core.Game;
import apkpygame.core.Platform;
import apkpygame.core.TiltReading;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderBackend;
import apkpygame.core.render.Texture;
import apkpygame.testkit.HeadlessPlatform;

import java.util.ArrayList;
import java.util.List;

/**
 * Effects and controls: shake, flash, slow motion, vibrate; the Joystick, the phone's tilt (and its journal),
 * swipes, and Parallax backgrounds.
 *     python tools/game/test_engine.py
 */
public final class EffectsTests {
    private static int passed, failed;

    public static void main(String[] args) {
        run("shake: the world moves, less and less, then still; the interface never; a weaker one waits", new Check() { public void run() { shake(); } });
        run("flash: a rectangle over everything, fading out", new Check() { public void run() { flash(); } });
        run("slow motion: time at the factor, for real seconds, then back; a new scene ends it", new Check() { public void run() { slowMotion(); } });
        run("vibrate: the platform's motor, not while a journal is played again", new Check() { public void run() { vibrate(); } });
        run("joystick: the thumb drags the knob, the controller runs at that speed, not to the finger", new Check() { public void run() { joystick(); } });
        run("tilt: the controller follows it; arrows stand in on a PC; it goes into the journal", new Check() { public void run() { tilt(); } });
        run("tilt read as angles: as far down as up, however upright the phone is held", new Check() { public void run() { tiltAngles(); } });
        run("swipe: once per touch, in its direction, fast enough; not from a button", new Check() { public void run() { swipe(); } });
        run("parallax: repeats to cover the screen, at the factor's pace", new Check() { public void run() { parallax(); } });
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

    static final String GAME = "{\"format\":1,\"size\":[320,240],\"vars\":{\"n\":0}}";

    /** A platform that keeps what it is asked to draw and how often it vibrates. */
    static final class Recording implements Platform {
        final HeadlessPlatform inner;
        final List<double[]> draws = new ArrayList<double[]>();       // kind, layer, x, y, w, h, tx, ty, alpha of colour
        final List<Integer> buzz = new ArrayList<Integer>();

        Recording(HeadlessPlatform.MemoryAssets assets) {
            inner = new HeadlessPlatform(assets);
        }

        private final RenderBackend renderer = new RenderBackend() {
            @Override public Texture loadTexture(String path, byte[] data) {
                return inner.renderer().loadTexture(path, data);
            }

            @Override public Object loadFont(String path, byte[] data) { return null; }
            @Override public void begin(int w, int h, int clear) { draws.clear(); }

            @Override public void draw(DrawCommand c) {
                draws.add(new double[]{c.kind.ordinal(), c.layer, c.x, c.y, c.w, c.h, c.matrix.tx, c.matrix.ty,
                        (c.color >>> 24) / 255.0, c.ui ? 1 : 0});
            }

            @Override public void end() { }
        };

        @Override public RenderBackend renderer() { return renderer; }
        @Override public AssetSource assets() { return inner.assets(); }
        @Override public KeyValueStore store() { return inner.store(); }
        @Override public SaveStore saves() { return inner.saves(); }
        @Override public Logger logger() { return inner.logger(); }
        @Override public AudioDevice audio() { return inner.audio(); }
        @Override public String language() { return "en"; }
        @Override public void vibrate(int milliseconds) { buzz.add(milliseconds); }

        List<double[]> of(DrawCommand.Kind kind) {
            List<double[]> out = new ArrayList<double[]>();
            for (double[] d : draws) if (d[0] == kind.ordinal()) out.add(d);
            return out;
        }
    }

    static HeadlessPlatform.MemoryAssets assets(String entities) {
        return new HeadlessPlatform.MemoryAssets().put("game.json", GAME)
                .put("s.png", GameplayTests.png(16, 16)).put("sky.png", GameplayTests.png(100, 50))
                .put("scenes/main.json", "{\"format\":1,\"entities\":[" + entities + "]}")
                .put("scenes/other.json", "{\"format\":1,\"entities\":[]}");
    }

    static Recording platform;

    static Game game(String entities) {
        platform = new Recording(assets(entities));
        Game g = Game.load(platform);
        g.start("main", "");
        g.viewport.update(320, 240);
        return g;
    }

    static void steps(Game g, int n) {
        for (int i = 0; i < n; i++) g.step();
    }

    static String act(String actionJson) {
        return "{\"name\":\"trigger\",\"components\":[{\"type\":\"Timer\",\"every\":0.05,\"repeat\":false,\"actions\":["
                + actionJson + "]}]}";
    }

    static final String BOX = "{\"name\":\"box\",\"transform\":{\"x\":100,\"y\":100},\"components\":[{\"type\":\"Sprite\",\"image\":\"s.png\"}]}";
    static final String HUD = "{\"name\":\"hud\",\"ui\":true,\"transform\":{\"x\":20,\"y\":20},\"components\":[{\"type\":\"Sprite\",\"image\":\"s.png\"}]}";

    /** Where the sprites were drawn (tx of their matrix, in surface pixels), world first then the interface. */
    static double[] spriteXs(Game g) {
        g.render(320, 240);
        List<double[]> s = platform.of(DrawCommand.Kind.SPRITE);
        double world = 0, ui = 0;
        for (double[] d : s) {
            if (d[9] == 1) ui = d[6] + d[2];
            else world = d[6] + d[2];
        }
        return new double[]{world, ui};
    }

    // ── tests ────────────────────────────────────────────────────────────

    static void shake() {
        Game g = game(BOX + "," + HUD + "," + act("{\"do\":\"shake\",\"strength\":6,\"seconds\":0.5}"));
        g.step();                                                       // components start on the first step
        double[] still = spriteXs(g);
        steps(g, 3);
        double most = 0;
        boolean hudMoved = false;
        double first = 0;
        for (int i = 0; i < 10; i++) {
            g.step();
            double[] now = spriteXs(g);
            double off = Math.hypot(g.shakeX(), g.shakeY());
            if (i == 0) first = off;
            most = Math.max(most, Math.abs(now[0] - still[0]));
            if (now[1] != still[1]) hudMoved = true;
            ok(off <= 6 + 1e-9, "never past the strength: " + off);
        }
        ok(most > 1, "the world moved: " + most);
        ok(!hudMoved, "the interface stayed still");
        g.shake(1, 1);                                                  // weaker than what is left: ignored
        steps(g, 25);                                                   // past the strong one's half second
        near(Math.hypot(g.shakeX(), g.shakeY()), 0, 1e-9, "the weak one did not take over");
        ok(first > 3, "strong at first: " + first);
        g.shake(2, 0.5);                                                // nothing left: this one shakes
        steps(g, 2);
        ok(Math.hypot(g.shakeX(), g.shakeY()) > 1, "a new shake after the last");
        steps(g, 60);
        near(g.shakeX(), 0, 1e-9, "still at the end (x)");
        near(g.shakeY(), 0, 1e-9, "still at the end (y)");
        double[] after = spriteXs(g);
        near(after[0], still[0], 1e-9, "back where it was");
    }

    static void flash() {
        Game g = game(BOX + "," + act("{\"do\":\"flash\",\"color\":\"#ff0000\",\"seconds\":0.5}"));
        g.render(320, 240);
        int before = platform.of(DrawCommand.Kind.RECT).size();
        steps(g, 4);
        g.render(320, 240);
        List<double[]> rects = platform.of(DrawCommand.Kind.RECT);
        ok(rects.size() == before + 1, "one more rectangle: " + rects.size() + " vs " + before);
        double[] f = rects.get(rects.size() - 1);
        near(f[4], 320, 1e-9, "the whole width");
        near(f[5], 240, 1e-9, "the whole height");
        double strong = f[8];
        steps(g, 15);
        g.render(320, 240);
        rects = platform.of(DrawCommand.Kind.RECT);
        double weaker = rects.get(rects.size() - 1)[8];
        ok(strong > 0.8 && weaker < strong, "it fades: " + strong + " then " + weaker);
        steps(g, 20);
        g.render(320, 240);
        ok(platform.of(DrawCommand.Kind.RECT).size() == before, "gone at the end");
        // a colour with its own alpha: half as strong
        Game h = game(act("{\"do\":\"flash\",\"color\":\"#80ffffff\",\"seconds\":1}"));
        steps(h, 4);
        h.render(320, 240);
        rects = platform.of(DrawCommand.Kind.RECT);
        ok(rects.get(rects.size() - 1)[8] < 0.52, "#80ffffff is a half flash: " + rects.get(rects.size() - 1)[8]);
    }

    static void slowMotion() {
        Game g = game("{\"name\":\"car\",\"components\":[{\"type\":\"Mover\",\"velocity\":[60,0]}]},"
                + act("{\"do\":\"slow_motion\",\"factor\":0.25,\"seconds\":1}"));
        Entity car = g.scene().find("car");
        steps(g, 4);                                                    // the timer fires on step 3
        double x0 = car.transform.x;
        steps(g, 30);                                                   // half a second, in slow motion
        near(car.transform.x - x0, 60 * 0.5 * 0.25, 1e-6, "a quarter of the way");
        near(g.timeScale(), 0.25, 0, "slow");
        steps(g, 40);                                                   // past the second
        near(g.timeScale(), 1, 0, "back to normal");
        double x1 = car.transform.x;
        steps(g, 30);
        near(car.transform.x - x1, 30, 1e-6, "full speed again");
        g.slowMotion(0, 5);
        near(g.timeScale(), 0.05, 0, "never stopped (0.05 at least)");
        g.gotoScene("other");
        steps(g, 2);
        near(g.timeScale(), 1, 0, "a new scene ends it");
    }

    static void vibrate() {
        HeadlessPlatform.MemoryAssets a = assets(act("{\"do\":\"vibrate\",\"ms\":30}") + ","
                + "{\"name\":\"door\",\"components\":[{\"type\":\"Timer\",\"every\":0.5,\"actions\":[{\"do\":\"open\",\"screen\":\"shop\"}]}]}");
        Recording live = new Recording(a);
        Game g = Game.load(live);
        g.start("main", "");
        g.viewport.update(320, 240);
        for (int i = 0; i < 100 && !g.isEnded(); i++) g.step();
        ok(live.buzz.size() == 1 && live.buzz.get(0) == 30, "one buzz of 30 ms: " + live.buzz);
        ok(g.isEnded(), "suspended by open_app");
        Recording again = new Recording(a);
        Game back = Game.restore(again, g.journalJson());
        ok(back.stateHash().equals(g.stateHash()), "the same game");
        ok(again.buzz.isEmpty(), "playing the journal again does not buzz: " + again.buzz);
        g.vibrate(99999);
        ok(live.buzz.get(live.buzz.size() - 1) == 5000, "5 s at most");
    }

    static final String STICK = "{\"name\":\"stick\",\"ui\":true,\"transform\":{\"x\":60,\"y\":180},"
            + "\"components\":[{\"type\":\"Joystick\",\"radius\":40,\"dead_zone\":0}]}";

    static void joystick() {
        Game g = game("{\"name\":\"hero\",\"transform\":{\"x\":160,\"y\":100},\"components\":[{\"type\":\"TopDownController\","
                + "\"speed\":100,\"clamp\":false}]}," + STICK);
        Entity hero = g.scene().find("hero");
        g.input.pointerDown(0, 62, 180);                                // just off the centre
        steps(g, 2);
        g.input.pointerMove(0, 100, 180);                               // all the way right
        steps(g, 2);
        double x0 = hero.transform.x, y0 = hero.transform.y;
        steps(g, 60);
        near(hero.transform.x - x0, 100, 1e-6, "a second at full speed to the right");
        near(hero.transform.y - y0, 0, 1e-6, "not towards the finger (it is the stick's)");
        g.input.pointerMove(0, 80, 180);                                // halfway
        steps(g, 2);
        x0 = hero.transform.x;
        steps(g, 60);
        near(hero.transform.x - x0, 50, 1e-6, "half the speed, half the way");
        g.input.pointerMove(0, 60, 100);                                // far above: still this thumb, clamped
        steps(g, 2);
        x0 = hero.transform.x;
        y0 = hero.transform.y;
        steps(g, 60);
        near(hero.transform.y - y0, -100, 1e-6, "up at full speed, the thumb outside the ring");
        near(hero.transform.x - x0, 0, 1e-6, "straight up");
        g.input.pointerUp(0, 60, 100);
        steps(g, 2);
        x0 = hero.transform.x;
        steps(g, 10);
        near(hero.transform.x, x0, 0, "let go: still");
        near(g.input.axisX(), 0, 0, "no axis");
        g.input.keyDown("left");
        steps(g, 2);
        near(g.input.axisX(), -1, 0, "the arrows still work");
        g.input.keyUp("left");
        // drawn: the ring, its inside and the knob
        g.render(320, 240);
        ok(platform.of(DrawCommand.Kind.CIRCLE).size() == 3, "three circles: " + platform.of(DrawCommand.Kind.CIRCLE).size());
    }

    static void tilt() {
        String hero = "{\"name\":\"hero\",\"transform\":{\"x\":160,\"y\":120},\"components\":[{\"type\":\"TopDownController\","
                + "\"speed\":100,\"clamp\":false,\"input\":\"tilt\"}]}";
        String door = "{\"name\":\"door\",\"components\":[{\"type\":\"Timer\",\"every\":3,\"actions\":[{\"do\":\"open\",\"screen\":\"shop\"}]}]}";
        HeadlessPlatform.MemoryAssets a = assets(hero + "," + door);
        Recording live = new Recording(a);
        Game g = Game.load(live);
        g.start("main", "");
        g.viewport.update(320, 240);
        Entity h = g.scene().find("hero");
        g.input.tilt(0.5, 0);
        steps(g, 2);
        double x0 = h.transform.x;
        steps(g, 60);
        near(h.transform.x - x0, 50, 1e-6, "half tilted: half the speed");
        g.input.pointerDown(0, 10, 10);                                 // a finger: not followed in tilt mode
        g.input.tilt(-0.25, 0.5);
        steps(g, 2);
        double y0 = h.transform.y;
        steps(g, 30);
        near(h.transform.y - y0, 25, 1e-6, "towards the bottom");
        g.input.pointerUp(0, 10, 10);
        g.input.tilt(0, 0);
        g.input.keyDown("right");                                       // a PC: the arrows
        steps(g, 2);
        x0 = h.transform.x;
        steps(g, 30);
        near(h.transform.x - x0, 50, 1e-6, "the arrow at full speed");
        g.input.keyUp("right");
        for (int i = 0; i < 300 && !g.isEnded(); i++) g.step();
        ok(g.isEnded(), "suspended");
        Game back = Game.restore(new Recording(a), g.journalJson());
        ok(g.journalJson().contains(" t 0.5 0.0"), "the tilt is in the journal");
        ok(back.stateHash().equals(g.stateHash()), "brought back the same: " + back.stateHash() + " vs " + g.stateHash());
    }

    /** Gravity on the screen's axes for a phone stood up `upright` degrees from flat, its right edge `right` down. */
    static double[] gravity(double upright, double right) {
        double u = Math.toRadians(upright), r = Math.toRadians(right);
        return new double[]{-Math.sin(r) * 9.81, Math.sin(u) * Math.cos(r) * 9.81, Math.cos(u) * Math.cos(r) * 9.81};
    }

    static TiltReading held(TiltReading t, double upright, double right) {
        double[] g = gravity(upright, right);
        for (int i = 0; i < 80; i++) t.read(g[0], g[1], g[2]);     // held still: past the smoothing
        return t;
    }

    static void tiltAngles() {
        // held up at 65 degrees, as in a hand: 25 more is all the way down. Read as gravity along the screen (the
        // sine), it was (sin 90 - sin 65) / 0.42 = 0.22: the marble hardly rolled down
        TiltReading t = held(new TiltReading(), 65, 0);
        near(t.x(), 0, 1e-9, "level where it was held");
        near(t.y(), 0, 1e-9, "level where it was held");
        near(held(t, 90, 0).y(), 1, 1e-6, "standing up: all the way down");
        near(held(t, 77.5, 0).y(), 0.5, 1e-6, "half of it: half");
        near(held(t, 40, 0).y(), -1, 1e-6, "25 degrees flatter: all the way up");
        near(held(t, 100, 0).y(), 1, 1e-9, "past standing up: still down");
        near(held(t, 65, 12.5).x(), 0.5, 1e-6, "the right edge 12.5 degrees down: half right");
        near(held(t, 65, -30).x(), -1, 1e-6, "the left edge down: all the way left");
        near(held(t, 65, -30).y(), 0, 1e-6, "leaning sideways is not down");
        // flat on a table it is the same both ways
        t = held(new TiltReading(), 0, 0);
        near(held(t, 12.5, 0).y(), 0.5, 1e-6, "from flat: down");
        near(held(t, -12.5, 0).y(), -0.5, 1e-6, "from flat: up");
        // past face down the angle goes on from 180 to -180: the shortest turn
        t = held(new TiltReading(), 170, 0);
        near(held(t, 190, 0).y(), 0.8, 1e-6, "across 180 degrees");
        t.reset();
        near(held(t, 30, 0).y(), 0, 1e-9, "reset: level again where it is held now");
    }

    static void swipe() {
        String counters = "{\"name\":\"swipes\",\"components\":["
                + "{\"type\":\"OnSwipe\",\"direction\":\"right\",\"actions\":[{\"do\":\"var_add\",\"var\":\"right\"}]},"
                + "{\"type\":\"OnSwipe\",\"direction\":\"up\",\"actions\":[{\"do\":\"var_add\",\"var\":\"up\"}]},"
                + "{\"type\":\"OnSwipe\",\"actions\":[{\"do\":\"var_add\",\"var\":\"any\"}]}]}";
        String button = "{\"name\":\"jump\",\"ui\":true,\"transform\":{\"x\":280,\"y\":200},\"components\":["
                + "{\"type\":\"TouchButton\",\"key\":\"jump\",\"radius\":30}]}";
        Game g = game(counters + "," + button);
        drag(g, 100, 100, 160, 100, 5);
        near(g.var("right"), 1, 0, "a swipe right");
        near(g.var("up"), 0, 0, "not up");
        near(g.var("any"), 1, 0, "any counts it");
        drag(g, 100, 150, 105, 80, 5);
        near(g.var("up"), 1, 0, "a swipe up");
        near(g.var("right"), 1, 0, "not right again");
        drag(g, 100, 100, 200, 100, 10);                                // far: still once per touch
        near(g.var("right"), 2, 0, "once per touch");
        drag(g, 100, 100, 140, 100, 60);                                // 30 units only after 0.75 s: a drag
        near(g.var("right"), 2, 0, "too slow");
        drag(g, 280, 200, 200, 120, 5);                                 // from the button
        near(g.var("any"), 3, 0, "a thumb on a button is not a swipe");
    }

    static void drag(Game g, double x1, double y1, double x2, double y2, int n) {
        g.input.pointerDown(0, x1, y1);
        g.step();
        for (int k = 1; k <= n; k++) {
            g.input.pointerMove(0, x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n);
            g.step();
        }
        g.input.pointerUp(0, x2, y2);
        steps(g, 2);
    }

    static void parallax() {
        Game g = game("{\"name\":\"sky\",\"transform\":{\"x\":0,\"y\":10},\"components\":[{\"type\":\"Parallax\",\"image\":\"sky.png\",\"factor\":0.5}]},"
                + "{\"name\":\"far\",\"transform\":{\"x\":0,\"y\":0},\"components\":[{\"type\":\"Parallax\",\"image\":\"sky.png\",\"factor\":0,\"repeat\":\"both\",\"layer\":-200}]}");
        g.step();                                                       // components start on the first step
        g.render(320, 240);
        List<double[]> s = platform.of(DrawCommand.Kind.SPRITE);
        int sky = 0, far = 0;
        double left = 1e9;
        for (double[] d : s) {
            if (d[1] == -100) {
                sky++;
                left = Math.min(left, d[6] + d[2]);
                near(d[7] + d[3], 10, 1e-9, "the strip stays at its y");
            }
            if (d[1] == -200) far++;
        }
        ok(sky == 4, "100 wide on 320: four images, " + sky);           // 0, 100, 200, 300
        ok(far == 4 * 5, "both ways: 4 x 5, " + far);
        near(left, 0, 1e-9, "the first at the entity");
        g.scene().camera.x += 100;                                      // the camera goes 100 right
        g.render(320, 240);
        left = 1e9;
        double farLeft = 1e9;
        for (double[] d : platform.of(DrawCommand.Kind.SPRITE)) {
            if (d[1] == -100) left = Math.min(left, d[6] + d[2]);
            if (d[1] == -200) farLeft = Math.min(farLeft, d[6] + d[2]);
        }
        near(left, -50, 1e-9, "half as far: 50 left");
        near(farLeft, 0, 1e-9, "factor 0 stays");
    }
}
