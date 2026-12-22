package apkpygame.core.components;

import apkpygame.core.Actions;
import apkpygame.core.Component;
import apkpygame.core.Input;

import java.util.ArrayList;
import java.util.List;

/**
 * Runs actions when a finger swipes across the screen: "left", "right", "up",
 * "down" or "any". A swipe is the finger travelling {@code distance} units (of
 * the virtual screen) within {@code time} seconds; it counts once per touch, as
 * soon as it gets that far. Fingers that went down on the interface (buttons, a
 * joystick) are not swipes. Any entity can carry it (the screen is the area).
 */
public final class OnSwipe extends Component {
    public String direction = "any";
    public double distance = 30, time = 0.5;
    public final List<Actions.Action> actions = new ArrayList<Actions.Action>();

    private int finger = -1;
    private double startX, startY, age;

    @Override protected void update(double dt) {
        Input in = game().input;
        Input.Pointer held = null;
        for (Input.Pointer p : in.pointers()) {
            if (p.pressed && p.owner == null && finger < 0) {
                finger = p.id;
                startX = p.x;
                startY = p.y;
                age = 0;
                return;                                   // it starts here; it moves from the next step
            }
            if (p.id == finger) held = p;
        }
        if (held == null) {
            finger = -1;
            return;
        }
        age += game().stepSeconds;                        // real time: a slow_motion does not slow the thumb
        double dx = held.x - startX, dy = held.y - startY;
        if (dx * dx + dy * dy >= distance * distance) {
            finger = -1;
            String way = Math.abs(dx) >= Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
            if (age <= time + 1e-9 && (direction.equals("any") || direction.equals(way))) {
                Actions.runAll(actions, game(), entity(), null);
            }
        } else if (!held.down || age > time + 1e-9) {
            finger = -1;
        }
    }
}
