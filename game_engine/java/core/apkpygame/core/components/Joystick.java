package apkpygame.core.components;

import apkpygame.core.Component;
import apkpygame.core.Input;
import apkpygame.core.math.Color;
import apkpygame.core.math.Mat3;
import apkpygame.core.render.DrawCommand;
import apkpygame.core.render.RenderQueue;

/**
 * An analog stick on the screen (a ui=True entity, at its centre). The thumb goes
 * down on it and drags the knob; the controllers read it as the arrow keys, with
 * every speed in between: TopDownController, the run of PlatformerController,
 * game.axis_x() / axis_y() in scripts. It takes the finger from a little outside
 * its ring, and keeps it wherever the thumb slides. Draws itself.
 */
public final class Joystick extends Component {
    public double radius = 48;
    public int color = Color.WHITE;
    public double alpha = 0.5;
    /** The middle part that counts as still (0..1 of the radius). */
    public double deadZone = 0.15;
    public int layer, order;

    private int finger = -1;
    private double knobX, knobY;          // -1..1, where the knob is drawn
    private final Mat3 inverse = new Mat3();

    @Override protected boolean takesPress(double x, double y) {
        double[] p = local(x, y);
        return p[0] * p[0] + p[1] * p[1] <= radius * radius * 1.5625;     // 1.25 x the radius
    }

    private final double[] out = new double[2];

    private double[] local(double x, double y) {
        entity().worldMatrix(inverse).invert();
        out[0] = inverse.mapX(x, y);
        out[1] = inverse.mapY(x, y);
        return out;
    }

    /** Where the stick is pushed: -1..1 (right), as the controllers read it. */
    public double valueX() {
        return value(knobX, knobY, knobX);
    }

    public double valueY() {
        return value(knobX, knobY, knobY);
    }

    private double value(double x, double y, double part) {
        double length = Math.sqrt(x * x + y * y);
        if (length <= deadZone || length == 0) return 0;
        return part / length * Math.min(1, (length - deadZone) / (1 - deadZone));
    }

    @Override protected void update(double dt) {
        Input in = game().input;
        Input.Pointer held = null;
        for (Input.Pointer p : in.pointers()) {
            if (finger < 0 && p.pressed && p.owner == entity()) finger = p.id;
            if (p.id == finger) held = p;
        }
        if (held == null || !held.down) {
            finger = -1;
            knobX = knobY = 0;
            return;
        }
        double[] at = local(held.x, held.y);
        double x = at[0] / radius, y = at[1] / radius, length = Math.sqrt(x * x + y * y);
        if (length > 1) {
            x /= length;
            y /= length;
        }
        knobX = x;
        knobY = y;
        double vx = valueX(), vy = valueY();
        if (vx != 0 || vy != 0) in.holdAxis(vx, vy);
    }

    @Override protected void render(RenderQueue queue, Mat3 world) {
        if (alpha <= 0) return;
        circle(queue, world, 0, 0, radius, Color.withAlpha(color, alpha * 0.35), true, 0);
        circle(queue, world, 0, 0, radius, Color.withAlpha(color, alpha), false, Math.max(1.5, radius / 18));
        double knob = radius * 0.42;
        circle(queue, world, knobX * (radius - knob * 0.5), knobY * (radius - knob * 0.5), knob,
                Color.withAlpha(color, Math.min(1, alpha * 1.6)), true, 0);
    }

    private void circle(RenderQueue queue, Mat3 world, double x, double y, double r, int argb, boolean filled, double stroke) {
        DrawCommand c = queue.add(DrawCommand.Kind.CIRCLE);
        c.layer = layer;
        c.order = order;
        c.matrix.set(world);
        c.x = x - r;
        c.y = y - r;
        c.w = r * 2;
        c.h = r * 2;
        c.color = argb;
        c.filled = filled;
        c.stroke = stroke;
    }
}
