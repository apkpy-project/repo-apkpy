"""virtual_collection(appear=, stagger=) on the phone.

``ApkpyItemMotion`` is the list's ItemAnimator: a row added arrives as
list_motion_rules says, a row removed fades and the others close the gap
(DefaultItemAnimator does those two, in the same order the Previewer plays
them). The first rows, which RecyclerView does not animate, arrive from a
pre-draw. Written into the project only when a list asks for it; with
Theme(motion="none") nothing is emitted at all.
"""

import ast

from ... import list_motion_rules as rules
from .. import unsupported


def parse(transpiler, call, comp):
    """Read appear= and stagger=, which have to be written out."""
    keywords = {k.arg: k.value for k in call.keywords if k.arg}
    line = getattr(call, 'lineno', 0)
    values = {}
    for name in ('appear', 'stagger'):
        node = keywords.get(name)
        if node is None:
            values[name] = None
        elif isinstance(node, ast.Constant):
            values[name] = node.value
        else:
            rules.animate_rules.refuse(
                "virtual_collection(%s=...) has to be written out: the phone "
                "sets the list up before any of your code runs." % name,
                "%s=%s" % (name, unsupported.describe(node)[:80]), line,
                suggestions=['virtual_collection(items, appear="rise", stagger=40)'])
    appear, stagger = rules.parse(values['appear'], values['stagger'], line)
    if appear:
        comp['appear'] = appear
        comp['stagger'] = stagger


def emit_setup(lines, indent, comp, preset):
    """Right after the adapter, in onCreate. A rotation does not replay it."""
    appear = comp.get('appear')
    arrive_ms, leave_ms, move_ms = rules.times(preset)
    if not appear or arrive_ms <= 0:
        return
    rise, size = rules.APPEARS[appear]
    lines.append(
        f"{indent}ApkpyItemMotion.attach({comp['_java_var']}, savedInstanceState == null, "
        f"{arrive_ms}L, {leave_ms}L, {move_ms}L, {int(comp.get('stagger', 0))}L, {rise!r}, {size!r});"
    )


def java_source(package):
    return (JAVA.replace('__PACKAGE__', package)
            .replace('__ROWS__', str(rules.STAGGERED_ROWS))
            .replace('__CURVE__', rules.ARRIVE_CURVE))


JAVA = r'''package __PACKAGE__;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.view.View;
import android.view.ViewTreeObserver;
import androidx.recyclerview.widget.DefaultItemAnimator;
import androidx.recyclerview.widget.RecyclerView;
import java.util.ArrayList;
import java.util.Collections;

/**
 * How the rows of a list arrive and leave (list_motion_rules.py, the module
 * the Previewer reads): what leaves, then what moves, then what arrives.
 */
public final class ApkpyItemMotion extends DefaultItemAnimator {

    private static final int STAGGERED = __ROWS__;

    private final long arriveMs;
    private final long stagger;
    private final float rise;
    private final float size;
    private final ApkpyEase ease = ApkpyEase.named("__CURVE__");
    private final ArrayList<RecyclerView.ViewHolder> waiting = new ArrayList<>();
    private final ArrayList<RecyclerView.ViewHolder> arriving = new ArrayList<>();
    private boolean leaving;
    private boolean moving;

    private ApkpyItemMotion(long arriveMs, long leaveMs, long moveMs, long stagger,
                            float rise, float size) {
        this.arriveMs = arriveMs;
        this.stagger = stagger;
        this.rise = rise;
        this.size = size;
        setAddDuration(arriveMs);
        setRemoveDuration(leaveMs);
        setMoveDuration(moveMs);
        setChangeDuration(0L);
        // A row whose text changes (a message being typed) stays still.
        setSupportsChangeAnimations(false);
    }

    public static void attach(final RecyclerView list, final boolean first, long arriveMs, long leaveMs,
                              long moveMs, long stagger, double riseDp, double size) {
        float density = list.getResources().getDisplayMetrics().density;
        final ApkpyItemMotion motion = new ApkpyItemMotion(arriveMs, leaveMs, moveMs, stagger,
                (float) (riseDp * density), (float) size);
        list.setItemAnimator(motion);
        final RecyclerView.Adapter<?> adapter = list.getAdapter();
        if (adapter == null) return;
        if (first && adapter.getItemCount() > 0) motion.enter(list);
        adapter.registerAdapterDataObserver(new RecyclerView.AdapterDataObserver() {
            private int known = adapter.getItemCount();
            // A rotation hands the rows back once: they are not arriving.
            private boolean handedBack = !first;

            // set_items() on a list that was empty: its first rows.
            @Override public void onChanged() {
                int now = adapter.getItemCount();
                if (known == 0 && now > 0 && !handedBack) motion.enter(list);
                handedBack = false;
                known = now;
            }

            @Override public void onItemRangeInserted(int start, int count) {
                known = adapter.getItemCount();
            }

            @Override public void onItemRangeRemoved(int start, int count) {
                known = adapter.getItemCount();
            }
        });
    }

    private void enter(final RecyclerView list) {
        list.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener() {
            @Override public boolean onPreDraw() {
                int count = list.getChildCount();
                if (count == 0) return true;
                list.getViewTreeObserver().removeOnPreDrawListener(this);
                for (int i = 0; i < count; i++) {
                    final View row = list.getChildAt(i);
                    hide(row);
                    row.animate().alpha(1f).translationY(0f).scaleX(1f).scaleY(1f)
                            .setDuration(arriveMs)
                            .setStartDelay(Math.min(i, STAGGERED - 1) * stagger)
                            .setInterpolator(ease)
                            .setListener(new AnimatorListenerAdapter() {
                                @Override public void onAnimationEnd(Animator animation) {
                                    rest(row);
                                }
                            }).start();
                }
                return true;
            }
        });
    }

    private void hide(View row) {
        row.setAlpha(0f);
        row.setTranslationY(rise);
        row.setScaleX(size);
        row.setScaleY(size);
    }

    private static void rest(View row) {
        row.animate().setListener(null).setStartDelay(0L);
        row.setAlpha(1f);
        row.setTranslationY(0f);
        row.setScaleX(1f);
        row.setScaleY(1f);
    }

    @Override public boolean animateAdd(RecyclerView.ViewHolder holder) {
        endAnimation(holder);
        hide(holder.itemView);
        waiting.add(holder);
        return true;
    }

    @Override public boolean animateRemove(RecyclerView.ViewHolder holder) {
        leaving = true;
        return super.animateRemove(holder);
    }

    @Override public boolean animateMove(RecyclerView.ViewHolder holder, int fromX, int fromY,
                                         int toX, int toY) {
        boolean moves = super.animateMove(holder, fromX, fromY, toX, toY);
        moving |= moves;
        return moves;
    }

    @Override public void runPendingAnimations() {
        long wait = (leaving ? getRemoveDuration() : 0L) + (moving ? getMoveDuration() : 0L);
        leaving = false;
        moving = false;
        super.runPendingAnimations();
        if (waiting.isEmpty()) return;
        ArrayList<RecyclerView.ViewHolder> rows = new ArrayList<>(waiting);
        waiting.clear();
        Collections.sort(rows, (a, b) -> a.getLayoutPosition() - b.getLayoutPosition());
        for (int i = 0; i < rows.size(); i++) {
            arrive(rows.get(i), wait + Math.min(i, STAGGERED - 1) * stagger);
        }
    }

    private void arrive(final RecyclerView.ViewHolder holder, long delay) {
        arriving.add(holder);
        dispatchAddStarting(holder);
        holder.itemView.animate().alpha(1f).translationY(0f).scaleX(1f).scaleY(1f)
                .setDuration(arriveMs).setStartDelay(delay).setInterpolator(ease)
                .setListener(new AnimatorListenerAdapter() {
                    @Override public void onAnimationEnd(Animator animation) {
                        arrived(holder);
                    }
                }).start();
    }

    private void arrived(RecyclerView.ViewHolder holder) {
        rest(holder.itemView);
        if (arriving.remove(holder)) {
            dispatchAddFinished(holder);
            if (!isRunning()) dispatchAnimationsFinished();
        }
    }

    @Override public void endAnimation(RecyclerView.ViewHolder holder) {
        if (waiting.remove(holder)) {
            rest(holder.itemView);
            dispatchAddFinished(holder);
        }
        if (arriving.contains(holder)) {
            holder.itemView.animate().cancel();
            arrived(holder);
        }
        super.endAnimation(holder);
    }

    @Override public void endAnimations() {
        for (RecyclerView.ViewHolder holder : new ArrayList<>(waiting)) {
            rest(holder.itemView);
            dispatchAddFinished(holder);
        }
        waiting.clear();
        for (RecyclerView.ViewHolder holder : new ArrayList<>(arriving)) {
            holder.itemView.animate().cancel();
            arrived(holder);
        }
        super.endAnimations();
    }

    @Override public boolean isRunning() {
        return !waiting.isEmpty() || !arriving.isEmpty() || super.isRunning();
    }
}
'''
