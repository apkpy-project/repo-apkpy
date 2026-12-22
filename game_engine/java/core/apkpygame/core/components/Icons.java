package apkpygame.core.components;

import apkpygame.core.Component;
import apkpygame.core.math.Color;
import apkpygame.core.math.Mat3;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderQueue;
import apkpygame.core.render.Texture;

/**
 * One picture per unit of a game variable, in a row: hearts for lives, keys picked up, bullets left.
 * With {@code empty}, the units it no longer has show that picture instead, up to {@code max} (0: the
 * most the variable has had). The row starts at the entity's position ({@code pivot} (0, 0.5)).
 */
public final class Icons extends Component {
    public String var = "";
    public Texture texture, empty;
    public int srcX, srcY, srcW, srcH;
    public int emptyX, emptyY, emptyW, emptyH;
    public int max;
    public double gap = 2;
    public double pivotX = 0, pivotY = 0.5;
    public int tint = Color.WHITE;
    public double alpha = 1;
    public int layer, order;
    public boolean smooth;
    public boolean visible = true;

    private int most;

    public void setImage(Texture t, int[] region) {
        texture = t;
        if (region != null) {
            srcX = region[0];
            srcY = region[1];
            srcW = region[2];
            srcH = region[3];
        } else {
            srcX = srcY = 0;
            srcW = t == null ? 0 : t.width;
            srcH = t == null ? 0 : t.height;
        }
    }

    public void setEmpty(Texture t, int[] region) {
        empty = t;
        if (region != null) {
            emptyX = region[0];
            emptyY = region[1];
            emptyW = region[2];
            emptyH = region[3];
        } else {
            emptyX = emptyY = 0;
            emptyW = t == null ? 0 : t.width;
            emptyH = t == null ? 0 : t.height;
        }
    }

    /** How many it shows full now. */
    public int full() {
        double v = game().var(var);
        return v <= 0 ? 0 : (int) Math.floor(v);
    }

    /** How many places the row has (full and empty). */
    public int places() {
        int have = full();
        if (max > 0) return empty == null ? Math.min(have, max) : max;
        return empty == null ? have : Math.max(have, most);
    }

    @Override protected void start() {
        most = full();
    }

    @Override protected void update(double dt) {
        int have = full();
        if (have > most) most = have;
    }

    @Override protected void render(RenderQueue queue, Mat3 world) {
        if (!visible || texture == null || alpha <= 0) return;
        int have = full(), n = places();
        double step = srcW + gap, total = n * srcW + Math.max(0, n - 1) * gap;
        for (int i = 0; i < n; i++) {
            boolean on = i < have;
            Texture t = on ? texture : empty;
            if (t == null) continue;
            DrawCommand c = queue.add(DrawCommand.Kind.SPRITE);
            c.layer = layer;
            c.order = order;
            c.matrix.set(world);
            c.texture = t;
            c.srcX = on ? srcX : emptyX;
            c.srcY = on ? srcY : emptyY;
            c.srcW = on ? srcW : emptyW;
            c.srcH = on ? srcH : emptyH;
            c.x = -pivotX * total + i * step;
            c.y = -pivotY * srcH;
            c.w = srcW;
            c.h = srcH;
            c.color = tint;
            c.alpha = alpha;
            c.smooth = smooth;
        }
    }
}
