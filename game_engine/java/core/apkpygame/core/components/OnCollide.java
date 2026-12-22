package apkpygame.core.components;

import apkpygame.core.Actions;
import apkpygame.core.Component;
import apkpygame.core.Entity;

import java.util.ArrayList;
import java.util.List;

/**
 * Runs actions when this entity's Collider starts touching another one with
 * {@code tag} ("" = any), coming from {@code side}: "top" (the other came from
 * above: a stomp), "bottom", "sides", or "any". In the actions, target="other"
 * is the entity touched. With {@code again} (seconds, not 0) the actions run again every that many
 * seconds while they keep touching: lava, a fire, a healing spring.
 */
public final class OnCollide extends Component {
    public String tag = "";
    public String side = "any";
    public double again;
    private final java.util.Map<Integer, Long> last = new java.util.HashMap<Integer, Long>();
    public final List<Actions.Action> actions = new ArrayList<Actions.Action>();

    /** Called by the physics. */
    public void contact(Entity other, String from) {
        if (!entity().active) return;
        if (!tag.isEmpty() && !other.hasTag(tag)) return;
        if (!side.equals("any") && !side.equals(from)) return;
        if (again > 0) last.put(other.id(), game().steps());
        Actions.runAll(actions, game(), entity(), other);
    }

    /** Called by the physics on each step two colliders keep touching (only when again is set). */
    public void touching(Entity other) {
        if (again <= 0 || !entity().active) return;
        if (!tag.isEmpty() && !other.hasTag(tag)) return;
        Long from = last.get(other.id());
        long now = game().steps();
        if (from != null && (now - from) * game().stepSeconds < again - 1e-9) return;
        last.put(other.id(), now);
        Actions.runAll(actions, game(), entity(), other);
    }
}
