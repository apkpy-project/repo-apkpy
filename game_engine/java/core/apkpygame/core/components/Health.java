package apkpygame.core.components;

import apkpygame.core.Actions;
import apkpygame.core.Component;
import apkpygame.core.Entity;

import java.util.ArrayList;
import java.util.List;

/**
 * Hit points. The actions damage() and heal() change them. For {@code invulnerable} seconds after a
 * hit more damage is ignored, and with {@code blink} the entity's Sprite or Billboard blinks meanwhile.
 * With {@code var} the points ARE that game variable: lives that go from level to level, a HUD that
 * shows {lives}, rules on "lives <= 0". When they reach 0, the on_death actions run (other: who hit
 * last); with none, the entity is destroyed.
 */
public final class Health extends Component {
    public double hp = 3, max;
    public String var = "";
    public double invulnerable = 0.5;
    public boolean blink = true;
    public final List<Actions.Action> onHurt = new ArrayList<Actions.Action>();
    public final List<Actions.Action> onDeath = new ArrayList<Actions.Action>();

    private double safe;
    private boolean ready, dead, alive;

    @Override protected void start() {
        ready();
    }

    /** max and the variable, once: on start, or on a hit that comes first (in the step it was spawned). */
    private void ready() {
        if (ready) return;
        ready = true;
        if (max <= 0) max = hp;
        if (!var.isEmpty() && !game().vars().containsKey(var)) game().setVar(var, hp);
        alive = current() > 0;
    }

    /** The points now (the variable's, with var). */
    public double current() {
        return var.isEmpty() ? hp : game().var(var);
    }

    private void set(double value) {
        if (var.isEmpty()) hp = value;
        else game().setVar(var, value);
    }

    public boolean isDead() {
        return dead;
    }

    /** Seconds of invulnerability left. */
    public double safeFor() {
        return safe;
    }

    /** Takes {@code amount} points, unless still invulnerable from the last hit. {@code from}: the attacker. */
    public void damage(double amount, Entity from) {
        ready();
        if (dead || amount <= 0 || safe > 0) return;
        double now = Math.max(0, current() - amount);
        set(now);
        if (now <= 0) {
            die(from);
            return;
        }
        safe = invulnerable;
        Actions.runAll(onHurt, game(), entity(), from);
    }

    public void heal(double amount) {
        ready();
        if (dead || amount <= 0) return;
        set(Math.min(max, current() + amount));
    }

    private void die(Entity from) {
        dead = true;
        safe = 0;
        show(true);
        if (onDeath.isEmpty()) entity().destroy();
        else Actions.runAll(onDeath, game(), entity(), from);
    }

    @Override protected void update(double dt) {
        if (!dead) {
            double now = current();
            if (now > 0) alive = true;
            else if (alive) {                      // the variable went to 0 some other way (var_add)
                die(null);
                return;
            }
        }
        if (safe <= 0) return;
        safe -= dt;
        if (!blink) return;
        // on for 0.08 s, off for 0.08 s, and always on at the end (whole steps: the same on every platform)
        show(safe <= 0 || ((int) Math.floor(safe / 0.08)) % 2 == 0);
    }

    private void show(boolean visible) {
        Sprite s = entity().get(Sprite.class);
        if (s != null) s.visible = visible;
        Billboard b = entity().get(Billboard.class);
        if (b != null) b.visible = visible;
    }
}
