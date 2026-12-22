package apkpygame.core.components;

import apkpygame.core.Actions;
import apkpygame.core.Component;
import apkpygame.core.Entity;
import apkpygame.core.Input;
import apkpygame.core.math.Color;

import java.util.ArrayList;
import java.util.List;

/**
 * A character that talks: its lines appear one by one in a box at the bottom of the screen, letter by
 * letter ({@code speed} letters a second; 0: at once). A tap (or space/enter) shows the whole line, then
 * the next one; after the last the box closes and the on_end actions run. It starts when {@code start} says:
 * "tap" (the character is tapped), "near" (an entity tagged {@code who} comes within {@code range}) or
 * "scene" (as the scene starts: a welcome, a tutorial). With {@code pause}, the world stops meanwhile.
 * With {@code again} False it talks only once.
 */
public final class Talk extends Component {
    public final List<String> lines = new ArrayList<String>();
    public String start = "tap", who = "player";
    public double range = 32, size = 10, speed = 40;
    public int color = Color.WHITE, box = 0xFF20242C, line = 0xFFE8E8E8;
    public boolean again = true, pause = true;
    public int layer = 50;
    public final List<Actions.Action> onEnd = new ArrayList<Actions.Action>();

    private final Area area = new Area();
    private Entity open;
    private boolean near, done, pausedWorld;

    /** Talking now (the box is open). */
    public boolean isTalking() {
        return open != null && !open.isDestroyed();
    }

    @Override protected void start() {
        if ("scene".equals(start)) begin();
    }

    @Override protected void update(double dt) {
        if (isTalking() || (done && !again) || lines.isEmpty()) return;
        if ("near".equals(start)) {
            boolean in = whoWithin();
            if (in && !near) begin();
            near = in;
        } else if ("tap".equals(start)) {
            for (Input.Pointer p : game().input.pointers()) {
                if (p.pressed && p.isFor(entity()) && area.hit(entity(), p) && whoWithin()) {
                    begin();
                    return;
                }
            }
        }
    }

    @Override protected boolean takesPress(double x, double y) {
        return "tap".equals(start) && area.hit(entity(), x, y);
    }

    /** Is an entity tagged who within range? (always, when there is none to wait for) */
    private boolean whoWithin() {
        if (who.isEmpty()) return !"near".equals(start);
        List<Entity> found = scene().withTag(who);
        if (found.isEmpty()) return !"near".equals(start);
        if (range <= 0) return true;
        double x = entity().worldX(), y = entity().worldY();
        for (int i = 0; i < found.size(); i++) {
            Entity e = found.get(i);
            if (e == entity() || e.isDestroyed()) continue;
            double dx = e.worldX() - x, dy = e.worldY() - y;
            if (dx * dx + dy * dy <= range * range) return true;
        }
        return false;
    }

    /** Opens the box with the first line. */
    public void begin() {
        if (isTalking() || lines.isEmpty()) return;
        double w = game().viewport.designWidth, h = game().viewport.designHeight;
        double lineHeight = size * 1.25;
        double boxW = Math.max(40, w - 12), boxH = Math.round(lineHeight * 3 + 14);
        Entity e = new Entity("talk");
        e.ui = true;
        e.anchorY = 1;                                   // at the bottom of a taller screen too
        e.transform.set(w / 2, h - boxH / 2 - 6);
        Panel p = new Panel();
        p.width = boxW;
        p.height = boxH;
        p.color = box;
        p.line = line;
        p.modal = true;
        p.layer = layer;
        e.add(p);
        Entity words = new Entity("talk-text");
        words.transform.set(-boxW / 2 + 8, -boxH / 2 + 7 + size);
        Text t = new Text("");
        t.size = size;
        t.color = color;
        t.layer = layer + 1;
        t.maxWidth = boxW - 16;
        t.maxLines = 3;
        words.add(t);
        e.addChild(words);
        e.add(new Box(this, t));
        open = scene().spawn(e);
        if (pause && !scene().isPaused("world")) {
            scene().pause("world");
            pausedWorld = true;
        }
    }

    private void finished(Entity boxEntity) {
        boxEntity.destroy();
        open = null;
        done = true;
        if (pausedWorld) {
            scene().resume("world");
            pausedWorld = false;
        }
        Actions.runAll(onEnd, game(), entity(), null);
    }

    /** The open box: shows the lines and takes the taps (it is ui, so it runs while the world is paused). */
    static final class Box extends Component {
        private final Talk talk;
        private final Text text;
        private int index;
        private double letters;

        Box(Talk talk, Text text) {
            this.talk = talk;
            this.text = text;
        }

        @Override protected void start() {
            show(0);
        }

        private void show(int i) {
            index = i;
            text.text = talk.lines.get(i);
            text.page = 0;
            restart();
        }

        private void restart() {
            letters = 0;
            text.visibleChars = talk.speed > 0 ? 0 : -1;
        }

        @Override protected void update(double dt) {
            if (text.visibleChars >= 0) {
                letters += talk.speed * dt;
                int n = (int) Math.floor(letters);
                text.visibleChars = n >= text.pageChars() ? -1 : n;
            }
            if (!pressed()) return;
            if (text.visibleChars >= 0) {
                text.visibleChars = -1;                  // the whole line first
            } else if (text.page < text.pages() - 1) {
                text.page++;
                restart();
            } else if (index < talk.lines.size() - 1) {
                show(index + 1);
            } else {
                talk.finished(entity());
            }
        }

        private boolean pressed() {
            Input in = game().input;
            // the jump button too: in a platformer it is where the thumb is
            if (in.wasKeyPressed("space") || in.wasKeyPressed("enter") || in.wasKeyPressed("jump")) return true;
            for (Input.Pointer p : in.pointers()) if (p.pressed && p.isFor(entity())) return true;
            return false;
        }
    }
}
