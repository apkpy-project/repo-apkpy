package apkpygame.core.components;

import apkpygame.core.Component;
import apkpygame.core.Entity;
import apkpygame.core.physics2d.Body;

import java.util.Map;

/**
 * Fires copies of an entity (a bullet) every {@code every} seconds, at {@code speed} units per second.
 * Where to: {@code direction} (x, y), or at the nearest entity tagged {@code aim} (only within
 * {@code range}, when range is not 0). With {@code key} it fires only while that key (or a
 * TouchButton with it) is held; with {@code face}, it shoots the way the Sprite looks (flip_x turns it).
 * The bullet moves by its Body if it has one (with no gravity), else by a Mover; with {@code turn} it is
 * rotated to point the way it goes (draw it pointing right).
 */
public final class Shooter extends Component {
    public Map<String, Object> template;
    public double every = 0.5, speed = 200, dirX = 0, dirY = -1, range, delay;
    public double offsetX, offsetY;
    public String aim = "", key = "";
    public boolean face, turn;
    public String sound;
    public double volume = 1;

    private double wait;

    @Override protected void start() {
        wait = delay;
    }

    @Override protected void update(double dt) {
        if (template == null) return;
        if (wait > 0) wait -= dt;
        if (wait > 0) return;
        wait = 0;                                   // ready: fires as soon as the key is held or a target is near
        if (!key.isEmpty() && !game().input.isKeyDown(key)) return;
        double x = entity().worldX(), y = entity().worldY();
        boolean back = face && looksLeft();
        double ox = back ? -offsetX : offsetX;
        double dx = back ? -dirX : dirX, dy = dirY;
        if (!aim.isEmpty()) {
            Entity target = nearest(x, y);
            if (target == null) return;
            dx = target.worldX() - (x + ox);
            dy = target.worldY() - (y + offsetY);
            if (range > 0 && dx * dx + dy * dy > range * range) return;
        }
        double length = Math.sqrt(dx * dx + dy * dy);
        if (length == 0) return;
        dx /= length;
        dy /= length;
        Entity bullet = scene().spawnTemplate(template, x + ox, y + offsetY);
        Body body = bullet.get(Body.class);
        Mover mover = bullet.get(Mover.class);
        if (body != null) {
            body.vx = dx * speed;
            body.vy = dy * speed;
        } else if (mover != null) {
            mover.vx = dx * speed;
            mover.vy = dy * speed;
        } else {
            bullet.add(new Mover(dx * speed, dy * speed, false));
        }
        if (turn) {
            bullet.transform.rotation = StrictMath.toDegrees(StrictMath.atan2(dy, dx));
            bullet.transform.snap();
        }
        if (sound != null && !sound.isEmpty()) game().playSound(sound, volume);
        wait = every;
    }

    private boolean looksLeft() {
        Sprite s = entity().get(Sprite.class);
        return s != null && s.flipX;
    }

    private Entity nearest(double x, double y) {
        Entity best = null;
        double bestD = Double.MAX_VALUE;
        for (Entity e : scene().withTag(aim)) {
            if (e == entity() || e.isDestroyed()) continue;
            double dx = e.worldX() - x, dy = e.worldY() - y, d = dx * dx + dy * dy;
            if (d < bestD) {
                bestD = d;
                best = e;
            }
        }
        return best;
    }
}
