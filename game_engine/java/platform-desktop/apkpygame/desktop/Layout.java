package apkpygame.desktop;

import apkpygame.core.Entity;
import apkpygame.core.Game;
import apkpygame.core.GameException;
import apkpygame.core.Scene;
import apkpygame.core.json.Json;
import apkpygame.core.math.Mat3;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderQueue;

import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * The Studio's scene editor: a scene as it is laid out (before its first step), drawn by this engine, and where
 * each of its things is, so the Studio can pick one up and move it. Nothing runs: the components start, the
 * camera goes to what it follows, and that is drawn.
 *
 * <pre>
 * stdin, one request per line:
 *   {"id": 1, "scene": "garden", "width": 640, "height": 1386}       the screen, as a phone of that shape shows it
 *   ... "world": true, "camera": [x, y, zoom]                         the world around (x, y), without the interface
 *   ... "hide": [3, 4]                                                without the root entities 3 and 4
 *   ... "only": 3                                                     root entity 3 alone, on a clear picture
 *   quit
 * stdout, one answer per request:
 *   'L' int n, n bytes (UTF-8 JSON), int w, int h, w*h*4 bytes (RGBA)
 * </pre>
 * The JSON: the viewport (the virtual size seen, its scale and offset in pixels), the camera, and for each root
 * entity in the scene's order its name, ui, position, anchor, origin and box on the picture ([x0, y0, x1, y1],
 * or none when it draws nothing); or an error.
 */
final class Layout {
    private Layout() {
    }

    static void run(File bundle) throws IOException {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        DataOutputStream out = new DataOutputStream(new BufferedOutputStream(System.out, 1 << 20));
        String line;
        while ((line = in.readLine()) != null) {
            line = line.trim();
            if (line.isEmpty()) continue;
            if (line.equals("quit")) break;
            Map<String, Object> request;
            try {
                request = Json.parseObject(line);
            } catch (RuntimeException e) {
                request = new LinkedHashMap<String, Object>();
                request.put("bad", e.getMessage());
            }
            answer(bundle, request, out);
        }
        out.flush();
    }

    private static void answer(File bundle, Map<String, Object> request, DataOutputStream out) throws IOException {
        Map<String, Object> info = new LinkedHashMap<String, Object>();
        info.put("id", request.get("id"));
        int w = Math.max(1, (int) Json.num(request, "width", 360));
        int h = Math.max(1, (int) Json.num(request, "height", 640));
        BufferedImage image = new BufferedImage(w, h, BufferedImage.TYPE_INT_ARGB);
        try {
            if (request.containsKey("bad")) throw new IllegalArgumentException("not a request: " + request.get("bad"));
            draw(bundle, request, w, h, image, info);
        } catch (GameException e) {
            info.put("error", problem(e.getMessage()));
        } catch (RuntimeException e) {
            info.put("error", problem(e.toString()));
        }
        byte[] json = Json.stringify(info).getBytes("UTF-8");
        out.writeByte('L');
        out.writeInt(json.length);
        out.write(json);
        out.writeInt(w);
        out.writeInt(h);
        int[] argb = image.getRGB(0, 0, w, h, null, 0, w);
        byte[] rgba = new byte[argb.length * 4];
        for (int i = 0, j = 0; i < argb.length; i++, j += 4) {
            int p = argb[i];
            rgba[j] = (byte) (p >> 16);
            rgba[j + 1] = (byte) (p >> 8);
            rgba[j + 2] = (byte) p;
            rgba[j + 3] = (byte) (p >>> 24);
        }
        out.write(rgba);
        out.flush();
    }

    private static Map<String, Object> problem(String message) {
        Map<String, Object> p = new LinkedHashMap<String, Object>();
        p.put("message", message == null ? "" : message);
        return p;
    }

    private static void draw(File bundle, Map<String, Object> request, int w, int h, BufferedImage image,
                             Map<String, Object> info) {
        boolean world = Json.bool(request, "world", false);
        DesktopPlatform platform = new DesktopPlatform(bundle, new File(bundle, "layout-store.json"), false,
                (int) Json.num(request, "phone", Embed.PHONE_SHORT_SIDE));
        platform.scale = world ? "expand" : null;           // the world: as much of it as the picture holds
        Game.seedForZero = 1;
        Game game = Game.load(platform);
        game.start(Json.str(request, "scene", ""), "{}");
        game.viewport.update(w, h);
        Scene scene = game.scene();
        scene.layoutStart();
        List<Object> camera = Json.list(request, "camera");
        if (world && camera.size() == 3) {
            scene.camera.x = ((Number) camera.get(0)).doubleValue();
            scene.camera.y = ((Number) camera.get(1)).doubleValue();
            scene.camera.zoom = ((Number) camera.get(2)).doubleValue();
        }
        List<Entity> roots = new ArrayList<Entity>(scene.roots());
        Set<Integer> hidden = new HashSet<Integer>();
        for (Object o : Json.list(request, "hide")) hidden.add(((Number) o).intValue());
        int only = request.get("only") instanceof Number ? ((Number) request.get("only")).intValue() : -1;
        Mat3 screen = game.viewport.screenMatrix(new Mat3());
        Mat3 view = new Mat3();
        scene.camera.viewMatrix(game.viewport.width, game.viewport.height, view);
        view.set(new Mat3().set(screen).multiply(view));

        Graphics2D g = image.createGraphics();
        platform.renderer.setGraphics(g);
        boolean[] was = new boolean[roots.size()];
        for (int i = 0; i < roots.size(); i++) {
            Entity e = roots.get(i);
            was[i] = e.active;
            if (hidden.contains(i) || (world && e.ui) || (only >= 0 && i != only)) e.active = false;
        }
        if (only >= 0 && only < roots.size()) {
            platform.renderer.begin(w, h, 0);               // a clear picture: only the thing itself
            RenderQueue alone = new RenderQueue();
            scene.queueRoot(roots.get(only), alone, view, screen);
            alone.clip(w, h);
            alone.flush(platform.renderer);
            platform.renderer.end();
        } else {
            game.render(w, h);
        }
        for (int i = 0; i < roots.size(); i++) roots.get(i).active = was[i];

        List<Object> things = new ArrayList<Object>();
        platform.renderer.setGraphics(g);                   // render() let it go: the letters are measured with it
        for (int i = 0; i < roots.size(); i++) things.add(thing(scene, roots.get(i), i, view, screen, platform, world));
        g.dispose();

        Map<String, Object> port = new LinkedHashMap<String, Object>();
        port.put("width", game.viewport.width);
        port.put("height", game.viewport.height);
        port.put("scale", game.viewport.scale);
        port.put("x", game.viewport.offsetX);
        port.put("y", game.viewport.offsetY);
        port.put("design", list(game.viewport.designWidth, game.viewport.designHeight));
        info.put("viewport", port);
        Map<String, Object> cam = new LinkedHashMap<String, Object>();
        cam.put("x", scene.camera.x);
        cam.put("y", scene.camera.y);
        cam.put("zoom", scene.camera.zoom);
        info.put("camera", cam);
        info.put("kind", scene.is25d() ? "2.5d" : "2d");
        info.put("entities", things);
    }

    private static Map<String, Object> thing(Scene scene, Entity e, int i, Mat3 view, Mat3 screen,
                                             DesktopPlatform platform, boolean world) {
        Map<String, Object> t = new LinkedHashMap<String, Object>();
        t.put("i", i);
        t.put("name", e.name);
        t.put("ui", e.ui);
        t.put("x", e.transform.x);
        t.put("y", e.transform.y);
        t.put("anchor", list(e.anchorX, e.anchorY));
        t.put("active", e.active);
        boolean flat = (e.ui || !scene.is25d()) && !(world && e.ui);      // the World has no interface
        double[] box = null;
        if (flat && e.active) {
            RenderQueue queue = new RenderQueue();
            scene.queueRoot(e, queue, view, screen);
            for (int k = 0; k < queue.size(); k++) box = union(box, bounds(queue.get(k), platform.renderer));
            t.put("origin", list(e.lastDrawn().tx, e.lastDrawn().ty));
        } else if (flat) {
            Mat3 m = e.ui ? screen : view;
            t.put("origin", list(m.mapX(e.transform.x, e.transform.y), m.mapY(e.transform.x, e.transform.y)));
        }
        t.put("box", box == null ? null : list(box[0], box[1], box[2], box[3]));
        return t;
    }

    /** Where a draw command's pixels are on the picture: {x0, y0, x1, y1}. */
    static double[] bounds(DrawCommand c, Java2DBackend renderer) {
        double x0, y0, x1, y1;
        switch (c.kind) {
            case SPRITE:
            case RECT:
            case CIRCLE:
                x0 = c.x;
                y0 = c.y;
                x1 = c.x + c.w;
                y1 = c.y + c.h;
                break;
            case TEXT: {
                double[] t = renderer.textBox(c);
                x0 = t[0];
                y0 = t[1];
                x1 = t[2];
                y1 = t[3];
                break;
            }
            default:
                return null;
        }
        Mat3 m = c.matrix;
        double[] out = null;
        double[][] corners = {{x0, y0}, {x1, y0}, {x0, y1}, {x1, y1}};
        for (double[] p : corners) {
            double x = m.mapX(p[0], p[1]), y = m.mapY(p[0], p[1]);
            out = union(out, new double[]{x, y, x, y});
        }
        return out;
    }

    private static double[] union(double[] a, double[] b) {
        if (b == null) return a;
        if (a == null) return b.clone();
        return new double[]{Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])};
    }

    private static List<Object> list(double... values) {
        List<Object> out = new ArrayList<Object>();
        for (double v : values) out.add(v);
        return out;
    }
}
