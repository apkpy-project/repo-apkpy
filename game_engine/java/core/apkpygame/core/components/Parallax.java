package apkpygame.core.components;

import apkpygame.core.Component;
import apkpygame.core.Game;
import apkpygame.core.math.Mat3;
import apkpygame.core.render.Camera2D;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderQueue;
import apkpygame.core.render.Texture;

/**
 * A background that moves slower than the camera: {@code factor} 0 stays on the
 * screen (a sky), 1 moves with the world, 0.5 at half its pace (far hills). The
 * image's top-left corner is at the entity's position, as the world looks before
 * the camera moves, and it repeats along "x" (default), "y", "both" or "none" to
 * cover the screen. The entity's scale sizes the image. Behind the world by
 * default (layer -100); 2D scenes only.
 */
public final class Parallax extends Component {
    public Texture texture;
    public double factor = 0.5;
    public String repeat = "x";
    public int layer = -100, order;
    public double alpha = 1;
    public boolean smooth = true;
    private final Mat3 m = new Mat3();

    /** Most images drawn on one axis (a tiny image on a big screen stops there). */
    private static final int MOST = 64;

    public Parallax(Texture texture) {
        this.texture = texture;
    }

    @Override protected void render(RenderQueue queue, Mat3 world) {
        if (texture == null || alpha <= 0 || texture.width <= 0 || texture.height <= 0) return;
        Game g = game();
        Camera2D cam = scene().camera;
        double vw = g.viewport.width, vh = g.viewport.height, zoom = cam.zoom <= 0 ? 1 : cam.zoom;
        // the camera as this layer sees it: from where it starts (the middle of the design), at factor's pace
        double cx = g.viewport.designWidth / 2 + (cam.x - g.viewport.designWidth / 2) * factor;
        double cy = g.viewport.designHeight / 2 + (cam.y - g.viewport.designHeight / 2) * factor;
        double sx = entity().transform.scaleX, sy = entity().transform.scaleY;
        if (sx == 0 || sy == 0) return;
        double ex = entity().worldX(), ey = entity().worldY();
        m.set(g.worldScreen()).translate(vw / 2, vh / 2).scale(zoom, zoom).translate(ex - cx, ey - cy).scale(sx, sy);
        double w = texture.width, h = texture.height;
        // what the screen shows, in the image's units
        double left = ((-vw / 2) / zoom + cx - ex) / sx, right = ((vw / 2) / zoom + cx - ex) / sx;
        double top = ((-vh / 2) / zoom + cy - ey) / sy, bottom = ((vh / 2) / zoom + cy - ey) / sy;
        boolean alongX = repeat.equals("x") || repeat.equals("both"), alongY = repeat.equals("y") || repeat.equals("both");
        int i0 = 0, i1 = 0, j0 = 0, j1 = 0;
        if (alongX) {
            i0 = (int) Math.floor(Math.min(left, right) / w);
            i1 = Math.min(i0 + MOST, (int) Math.floor(Math.max(left, right) / w));
        }
        if (alongY) {
            j0 = (int) Math.floor(Math.min(top, bottom) / h);
            j1 = Math.min(j0 + MOST, (int) Math.floor(Math.max(top, bottom) / h));
        }
        for (int j = j0; j <= j1; j++) {
            for (int i = i0; i <= i1; i++) {
                DrawCommand c = queue.add(DrawCommand.Kind.SPRITE);
                c.layer = layer;
                c.order = order;
                c.matrix.set(m);
                c.texture = texture;
                c.srcW = texture.width;
                c.srcH = texture.height;
                c.x = i * w;
                c.y = j * h;
                c.w = w;
                c.h = h;
                c.alpha = alpha;
                c.smooth = smooth;
            }
        }
    }
}
