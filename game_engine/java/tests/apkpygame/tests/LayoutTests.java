package apkpygame.tests;

import apkpygame.core.Entity;
import apkpygame.core.Game;
import apkpygame.core.Scene;
import apkpygame.core.math.Mat3;
import apkpygame.core.physics2d.TileGrid;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderQueue;
import apkpygame.testkit.HeadlessPlatform;

import java.util.ArrayList;
import java.util.List;

/**
 * The Studio's scene editor: a scene laid out before its first step (Scene.layoutStart), and one root entity's
 * draw commands at a time (Scene.queueRoot), which it measures to pick things up and move them. And its Play page,
 * which tests a game: the colliders and the solid tiles drawn over it (Game.colliders).
 *     python tools/game/test_engine.py
 */
public final class LayoutTests {
    private static int passed, failed;

    public static void main(String[] args) {
        run("laid out: the components start and draw, nothing moves, no timer runs", new Check() { public void run() { still(); } });
        run("laid out: the camera is on what it follows, inside its bounds", new Check() { public void run() { camera(); } });
        run("one root's commands: the world through the camera, the interface at its corner", new Check() { public void run() { oneRoot(); } });
        run("testing: the colliders and the runs of solid tiles in sight, outlined", new Check() { public void run() { colliders(); } });
        run("testing: debug=True's line in the visible bottom left corner, on a dark band", new Check() { public void run() { debugLine(); } });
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

    private static Game game(String scale, String scene) {
        HeadlessPlatform.MemoryAssets assets = new HeadlessPlatform.MemoryAssets()
                .put("game.json", "{\"format\":1,\"size\":[320,240],\"scale\":\"" + scale + "\"}")
                .put("s.png", GameplayTests.png(16, 16))
                .put("scenes/main.json", scene);
        Game g = Game.load(new HeadlessPlatform(assets));
        g.start("main", "");
        return g;
    }

    private static RenderQueue queue(Game g, Entity e) {
        Mat3 screen = g.viewport.screenMatrix(new Mat3());
        Mat3 view = new Mat3();
        g.scene().camera.viewMatrix(g.viewport.width, g.viewport.height, view);
        view.set(new Mat3().set(screen).multiply(view));
        RenderQueue q = new RenderQueue();
        g.scene().queueRoot(e, q, view, screen);
        return q;
    }

    static void still() {
        Game g = game("fit", "{\"format\":1,\"entities\":["
                + "{\"name\":\"rock\",\"transform\":{\"x\":50,\"y\":40},\"components\":["
                + "{\"type\":\"Sprite\",\"image\":\"s.png\"},{\"type\":\"Collider\",\"size\":[16,16]},"
                + "{\"type\":\"Body\",\"gravity\":900}]},"
                + "{\"name\":\"clock\",\"components\":[{\"type\":\"Timer\",\"every\":0.001,\"actions\":["
                + "{\"do\":\"spawn\",\"entity\":{\"name\":\"made\"}}]}]}]}");
        g.viewport.update(320, 240);
        Scene s = g.scene();
        ok(queue(g, s.find("rock")).size() == 0, "before: a component that has not started draws nothing");
        s.layoutStart();
        RenderQueue q = queue(g, s.find("rock"));
        ok(q.size() == 1 && q.get(0).kind == DrawCommand.Kind.SPRITE, "started: the sprite is drawn");
        near(s.find("rock").transform.y, 40, 0, "the body did not fall");
        ok(s.find("made") == null && s.roots().size() == 2, "the timer did not run");
        ok(g.steps() == 0, "no step");
        g.step();
        ok(s.find("rock").transform.y > 40, "a real step: it falls");
    }

    static void camera() {
        Game g = game("fit", "{\"format\":1,\"camera\":{\"follow\":\"hero\",\"bounds\":[0,0,1000,500]},\"entities\":["
                + "{\"name\":\"hero\",\"transform\":{\"x\":600,\"y\":480}}]}");
        g.viewport.update(320, 240);
        g.scene().layoutStart();
        near(g.scene().camera.x, 600, 1e-9, "on the hero");
        near(g.scene().camera.y, 500 - 120, 1e-9, "the bounds keep the bottom edge on the screen");
    }

    static void oneRoot() {
        Game g = game("expand", "{\"format\":1,\"camera\":{\"x\":100,\"y\":0},\"entities\":["
                + "{\"name\":\"box\",\"transform\":{\"x\":200,\"y\":120},\"components\":["
                + "{\"type\":\"Shape\",\"size\":[20,10]}],\"children\":[{\"name\":\"kid\",\"transform\":{\"x\":5,\"y\":0},"
                + "\"components\":[{\"type\":\"Shape\",\"size\":[4,4]}]}]},"
                + "{\"name\":\"fire\",\"ui\":true,\"anchor\":[1,1],\"transform\":{\"x\":300,\"y\":220},\"components\":["
                + "{\"type\":\"Shape\",\"size\":[30,30]}]}]}");
        g.viewport.update(640, 240);                                // twice as wide: 320 more units to the right
        Scene s = g.scene();
        s.layoutStart();
        ok(s.roots().size() == 2, "the child is not a root: " + s.roots().size());
        RenderQueue world = queue(g, s.find("box"));
        ok(world.size() == 2, "the box and its child: " + world.size());
        // the camera at x 100 is the middle of 640 units: world x 200 is at 320 + 100
        near(world.get(0).matrix.tx, 420, 1e-9, "through the camera");
        RenderQueue ui = queue(g, s.find("fire"));
        ok(ui.size() == 1 && ui.get(0).ui, "an interface command");
        near(ui.get(0).matrix.tx, 300 + 320, 1e-9, "kept to the right edge");
        near(s.find("fire").lastDrawn().tx, 620, 1e-9, "where it was drawn");
    }

    static void colliders() {
        Game g = EffectsTests.game("{\"name\":\"box\",\"transform\":{\"x\":100,\"y\":50},\"components\":["
                + "{\"type\":\"Collider\",\"size\":[10,10]}]}");
        // row 0: three solid tiles, a gap, two more; row 1: one, and the same two under the two (one box, 2 rows
        // high); and one at x 624, far to the right of the screen
        boolean[] solid = new boolean[40 * 2];
        solid[0] = solid[1] = solid[2] = solid[4] = solid[5] = solid[40 + 1] = solid[40 + 4] = solid[40 + 5] = solid[39] = true;
        g.scene().physics.setTiles(new TileGrid(0, 100, 16, 16, 40, 2, solid));
        g.step();
        g.render(320, 240);
        ok(outlines().isEmpty(), "off: nothing over the game");
        g.colliders = true;
        g.render(320, 240);
        List<double[]> o = outlines();
        List<String> sizes = new ArrayList<String>();
        for (double[] d : o) sizes.add((int) d[4] + "x" + (int) d[5]);
        ok(o.size() == 4, "the box and three runs, not the tile out of sight: " + sizes);
        ok(sizes.contains("10x10") && sizes.contains("48x16") && sizes.contains("32x32") && sizes.contains("16x16"), "" + sizes);
        ok(g.steps() == 1, "drawing them runs no step");
        g.colliders = false;
        g.render(320, 240);
        ok(outlines().isEmpty(), "off again");
    }

    static void debugLine() {
        Game g = EffectsTests.game("{\"name\":\"box\",\"transform\":{\"x\":100,\"y\":50},\"components\":[]}");
        g.config.debug = true;
        g.step();
        g.render(320, 240);
        double[][] seen = debugDraws();
        double[] band = seen[0], line = seen[1];
        ok(band[8] > 0.3 && band[8] < 1, "a dark band one sees through: alpha " + band[8]);
        near(band[2], 0, 1e-9, "from the left edge");
        near(band[3] + band[5], 240, 1e-9, "on the bottom edge");
        ok(band[3] > 200, "under where a HUD goes, not over it: from y " + band[3]);
        ok(band[4] > 100 && band[4] < 320, "as wide as the line: " + band[4]);
        ok(line[2] > band[2] && line[3] > band[3] && line[3] < 240, "the line inside the band");

        // "fill" cuts the edges: the line goes in the corner one sees, not off the screen
        HeadlessPlatform.MemoryAssets assets = EffectsTests.assets("")
                .put("game.json", "{\"format\":1,\"size\":[320,240],\"scale\":\"fill\"}");
        EffectsTests.platform = new EffectsTests.Recording(assets);
        Game cut = Game.load(EffectsTests.platform);
        cut.start("main", "");
        cut.config.debug = true;
        cut.render(640, 240);
        band = debugDraws()[0];
        near(band[3] + band[5], 180, 1e-9, "on the bottom edge one sees (a 240 high world, 120 of it cut)");
    }

    /** debug=True's band and line (layer MAX_VALUE), from the last frame. */
    private static double[][] debugDraws() {
        List<double[]> band = new ArrayList<double[]>(), line = new ArrayList<double[]>();
        for (double[] d : EffectsTests.platform.of(DrawCommand.Kind.RECT)) if (d[1] == Integer.MAX_VALUE) band.add(d);
        for (double[] d : EffectsTests.platform.of(DrawCommand.Kind.TEXT)) if (d[1] == Integer.MAX_VALUE) line.add(d);
        ok(band.size() == 1 && line.size() == 1, "one band and one line: " + band.size() + ", " + line.size());
        return new double[][]{band.get(0), line.get(0)};
    }

    /** The outlines drawn over the game (layer MAX_VALUE - 2), from the last frame. */
    private static List<double[]> outlines() {
        List<double[]> out = new ArrayList<double[]>();
        for (double[] d : EffectsTests.platform.of(DrawCommand.Kind.RECT)) if (d[1] == Integer.MAX_VALUE - 2) out.add(d);
        for (double[] d : EffectsTests.platform.of(DrawCommand.Kind.CIRCLE)) if (d[1] == Integer.MAX_VALUE - 2) out.add(d);
        return out;
    }
}
