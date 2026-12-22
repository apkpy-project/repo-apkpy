# -*- coding: utf-8 -*-
"""Motion on the phone: ApkpyEase, the curves of apkpy_lib/easing.py in Java.

ApkpyEase is written from easing.CURVES and solves a curve with the same steps
as easing.value -- Newton from t = x for up to 8 steps, then halving -- so
tests/features/test_motion_curves.py can run the Java and the Python side by
side. Android's PathInterpolator draws the same curves, but by its own
approximation; this way the two runtimes agree to the sixth decimal.

The class is written only for an app that animates with a named curve, as
ApkpyGradient is only written for an app with a gradient.
"""

from ... import easing

_KIND = {"linear": 0, "path": 1, "bounce": 2, "spring": 3}

_JAVA = r'''package __PACKAGE__;

import android.view.animation.Interpolator;

/** A curve of apkpy_lib/easing.py, solved the same way. */
public final class ApkpyEase implements Interpolator {
    private final int kind;
    private final double[] numbers;

    public ApkpyEase(int kind, double... numbers) {
        this.kind = kind;
        this.numbers = numbers;
    }

    public static ApkpyEase named(String name) {
        switch (name) {
__CASES__
            default: return new ApkpyEase(1, __DEFAULT__);
        }
    }

    @Override
    public float getInterpolation(float input) {
        return (float) value(input);
    }

    public double value(double x) {
        if (x <= 0.0) return 0.0;
        if (x >= 1.0) return 1.0;
        switch (kind) {
            case 0: return x;
            case 1: return path(x, numbers);
            case 2: return bounce(x);
            case 3: return spring(x, numbers[0]);
            default: return x;
        }
    }

    private static double cubic(double t, double a, double b, double c, double d) {
        double u = 1.0 - t;
        return u * u * u * a + 3.0 * u * u * t * b + 3.0 * u * t * t * c + t * t * t * d;
    }

    private static double cubicSlope(double t, double a, double b, double c, double d) {
        double u = 1.0 - t;
        return 3.0 * u * u * (b - a) + 6.0 * u * t * (c - b) + 3.0 * t * t * (d - c);
    }

    private static double solve(double x, double x0, double x1, double x2, double x3) {
        double span = x3 - x0;
        double t = span > 0 ? (x - x0) / span : 0.0;
        for (int i = 0; i < 8; i++) {
            double error = cubic(t, x0, x1, x2, x3) - x;
            if (Math.abs(error) < 1e-9) return t;
            double slope = cubicSlope(t, x0, x1, x2, x3);
            if (Math.abs(slope) < 1e-9) break;
            t -= error / slope;
            if (t < 0.0 || t > 1.0) break;
        }
        double low = 0.0, high = 1.0;
        t = 0.5;
        for (int i = 0; i < 60; i++) {
            t = (low + high) / 2.0;
            if (cubic(t, x0, x1, x2, x3) < x) low = t; else high = t;
        }
        return t;
    }

    private static double path(double x, double[] n) {
        double x0 = 0.0, y0 = 0.0;
        for (int s = 0; s < n.length; s += 6) {
            if (x <= n[s + 4] || s + 6 >= n.length) {
                double t = solve(x, x0, n[s], n[s + 2], n[s + 4]);
                return cubic(t, y0, n[s + 1], n[s + 3], n[s + 5]);
            }
            x0 = n[s + 4];
            y0 = n[s + 5];
        }
        return 1.0;
    }

    private static double bounce(double x) {
        double n = 7.5625, d = 2.75;
        if (x < 1.0 / d) return n * x * x;
        if (x < 2.0 / d) { x -= 1.5 / d; return n * x * x + 0.75; }
        if (x < 2.5 / d) { x -= 2.25 / d; return n * x * x + 0.9375; }
        x -= 2.625 / d;
        return n * x * x + 0.984375;
    }

    private static double spring(double x, double zeta) {
        double omega = Math.log(1000.0) / zeta;
        double damped = omega * Math.sqrt(1.0 - zeta * zeta);
        double envelope = Math.exp(-zeta * omega * x);
        return 1.0 - envelope * (Math.cos(damped * x) + (zeta * omega / damped) * Math.sin(damped * x));
    }
}
'''


_MOTION_JAVA = r'''package __PACKAGE__;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ArgbEvaluator;
import android.animation.ValueAnimator;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.view.View;
import android.view.animation.Interpolator;
import android.widget.TextView;

import java.util.WeakHashMap;

/**
 * comp.animate(...) on the phone: a view moved, scaled, turned, faded or
 * recoloured from where it is to where it is told.
 *
 * One ValueAnimator from 0 to 1 per call, eased by ApkpyEase, reading each
 * property where it stands when the movement begins -- as the Previewer's
 * Track does -- so a second animate() picks up from the middle of the first.
 * Android's "Animator duration scale" applies on its own: at 0 the movement
 * lands at once, the way somebody who turned animations off asked.
 */
public final class ApkpyMotion {
    public static final int OPACITY = 0, X = 1, Y = 2, SCALE = 3, ROTATE = 4,
            BACKGROUND = 5, COLOR = 6;

    private static final WeakHashMap<View, ValueAnimator> RUNNING = new WeakHashMap<>();
    // What a view wore before animate() changed its colours: set_state(None)
    // puts these back, as the Previewer drops the colours animate() left.
    private static final WeakHashMap<View, Drawable> ORIGINAL = new WeakHashMap<>();
    private static final WeakHashMap<View, android.content.res.ColorStateList> ORIGINAL_TEXT =
            new WeakHashMap<>();
    // label.count_to(): apart from RUNNING, so a label can count and pop().
    private static final WeakHashMap<View, ValueAnimator> COUNTING = new WeakHashMap<>();
    // set_value(animate=): {the change still to make or null, opacity, y, scale}.
    private static final WeakHashMap<View, Object[]> SWAPS = new WeakHashMap<>();

    private ApkpyMotion() {}

    public static Drawable original(View view) {
        return ORIGINAL.containsKey(view) ? ORIGINAL.get(view) : view.getBackground();
    }

    public static android.content.res.ColorStateList originalText(View view) {
        if (ORIGINAL_TEXT.containsKey(view)) return ORIGINAL_TEXT.get(view);
        return view instanceof TextView ? ((TextView) view).getTextColors() : null;
    }

    /** Before the first colour change: keep what it wore, and paint a copy. */
    private static void keepOriginal(View view, boolean background, boolean text) {
        if (background && !ORIGINAL.containsKey(view)) {
            Drawable d = view.getBackground();
            ORIGINAL.put(view, d);
            if (d != null && d.getConstantState() != null) {
                view.setBackground(d.getConstantState().newDrawable().mutate());
            }
        }
        if (text && view instanceof TextView && !ORIGINAL_TEXT.containsKey(view)) {
            ORIGINAL_TEXT.put(view, ((TextView) view).getTextColors());
        }
    }

    /** stop_animation(): the movement and the counting. */
    public static void stop(View view) {
        if (view == null) return;
        stopMoving(view);
        ValueAnimator counting = COUNTING.remove(view);
        if (counting != null) counting.cancel();
    }

    /** set_state(): the movement only; a number counting goes on counting. */
    public static void stopMoving(View view) {
        if (view == null) return;
        ValueAnimator old = RUNNING.remove(view);
        if (old != null) old.cancel();
        // Stopped while one content was replacing another: the new one is
        // there, with the view back where it was.
        Object[] swap = SWAPS.remove(view);
        if (swap != null) {
            float density = view.getResources().getDisplayMetrics().density;
            view.setAlpha(((Double) swap[1]).floatValue());
            view.setTranslationY((float) ((Double) swap[2] * density));
            view.setScaleX(((Double) swap[3]).floatValue());
            view.setScaleY(((Double) swap[3]).floatValue());
            if (swap[0] != null) ((Runnable) swap[0]).run();
        }
    }

    /**
     * set_value(animate=) / set_src(animate=): the old content leaves in the
     * first `share` of the time, `change` puts the new one in, and it arrives
     * in the rest (animate_rules.SWITCHES, motion_layer.swap).
     */
    public static void swap(final View view, final long ms, double share, double yOut,
                            final double yIn, final double scale, final Runnable change) {
        if (view == null) return;
        stopMoving(view);
        if (ms <= 0) {
            change.run();
            return;
        }
        final float density = view.getResources().getDisplayMetrics().density;
        final double alpha = view.getAlpha();
        final double y = view.getTranslationY() / density;
        final double size = view.getScaleX();
        final Object[] record = {change, alpha, y, size};
        final long outMs = (long) (ms * share);
        to(view, outMs, 0L, ApkpyEase.named("__SWITCH_OUT__"), false, false, () -> {
            record[0] = null;
            SWAPS.remove(view);
            change.run();
            put(view, OPACITY, 0.0, Y, y + yIn, SCALE, size * scale);
            to(view, ms - outMs, 0L, ApkpyEase.named("__SWITCH_IN__"), false, false,
                    () -> SWAPS.remove(view), OPACITY, alpha, Y, y, SCALE, size);
            if (RUNNING.containsKey(view)) SWAPS.put(view, record);
        }, OPACITY, 0.0, Y, y + yOut, SCALE, size * scale);
        if (record[0] != null) SWAPS.put(view, record);
    }

    /** The values at once, with nothing moving: where fade_in() starts from. */
    public static void put(View view, double... pairs) {
        if (view == null) return;
        stopMoving(view);
        float density = view.getResources().getDisplayMetrics().density;
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            keepOriginal(view, (int) pairs[i] == BACKGROUND, (int) pairs[i] == COLOR);
        }
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            int what = (int) pairs[i];
            if (what != OPACITY && what != BACKGROUND && what != COLOR) unclip(view);
            set(view, what, pairs[i + 1], density);
        }
    }

    /**
     * A view moved, turned or grown paints past its parents, as a CSS transform
     * does, up to the first parent that scrolls (that one clips, as overflow
     * does in CSS). Android clips a child to its parent's padding: a
     * full-width card grown to 1.1 lost its round corners and its padding.
     */
    static void unclip(View view) {
        android.view.ViewParent parent = view.getParent();
        while (parent instanceof android.view.ViewGroup) {
            android.view.ViewGroup group = (android.view.ViewGroup) parent;
            String kind = group.getClass().getName();
            if (group.getId() == android.R.id.content
                    || group instanceof android.widget.ScrollView
                    || group instanceof android.widget.HorizontalScrollView
                    || group instanceof android.widget.AbsListView
                    || kind.endsWith("RecyclerView") || kind.endsWith("NestedScrollView")
                    || kind.endsWith("ViewPager") || kind.endsWith("ViewPager2")) {
                return;
            }
            group.setClipChildren(false);
            group.setClipToPadding(false);
            parent = group.getParent();
        }
    }

    /**
     * pairs: property, value, property, value... X and Y in dp; BACKGROUND and
     * COLOR as 0xAARRGGBB.
     */
    public static void to(final View view, long ms, long delay, Interpolator ease,
                          boolean loop, boolean reverse, final Runnable then,
                          final double... pairs) {
        if (view == null) return;
        stopMoving(view);
        final float density = view.getResources().getDisplayMetrics().density;
        final int count = pairs.length / 2;
        final int[] what = new int[count];
        final double[] from = new double[count];
        final double[] target = new double[count];
        boolean background = false, text = false;
        for (int i = 0; i < count; i++) {
            background |= (int) pairs[2 * i] == BACKGROUND;
            text |= (int) pairs[2 * i] == COLOR;
        }
        keepOriginal(view, background, text);
        for (int i = 0; i < count; i++) {
            what[i] = (int) pairs[2 * i];
            target[i] = pairs[2 * i + 1];
            from[i] = current(view, what[i], density);
            if (what[i] != OPACITY && what[i] != BACKGROUND && what[i] != COLOR) unclip(view);
        }
        final ArgbEvaluator colours = new ArgbEvaluator();
        ValueAnimator animator = ValueAnimator.ofFloat(0f, 1f);
        animator.setDuration(Math.max(0L, ms));
        animator.setStartDelay(Math.max(0L, delay));
        if (ease != null) animator.setInterpolator(ease);
        if (loop) {
            animator.setRepeatCount(ValueAnimator.INFINITE);
            animator.setRepeatMode(reverse ? ValueAnimator.REVERSE : ValueAnimator.RESTART);
        } else if (reverse) {
            // reverse alone: there and back once (motion_layer.Track does the same).
            animator.setRepeatCount(1);
            animator.setRepeatMode(ValueAnimator.REVERSE);
        }
        animator.addUpdateListener(a -> {
            float f = (float) a.getAnimatedValue();
            for (int i = 0; i < count; i++) {
                if (what[i] == BACKGROUND || what[i] == COLOR) {
                    int c = (Integer) colours.evaluate(Math.max(0f, Math.min(1f, f)),
                            (int) (long) from[i], (int) (long) target[i]);
                    set(view, what[i], c, density);
                } else {
                    set(view, what[i], from[i] + (target[i] - from[i]) * f, density);
                }
            }
        });
        animator.addListener(new AnimatorListenerAdapter() {
            private boolean cancelled;
            @Override public void onAnimationCancel(Animator a) { cancelled = true; }
            @Override public void onAnimationEnd(Animator a) {
                if (RUNNING.get(view) == a) RUNNING.remove(view);
                if (!cancelled && then != null) then.run();
            }
        });
        RUNNING.put(view, animator);
        animator.start();
    }

    /**
     * label.count_to(): the number the label shows counting to `to`, written
     * with as many decimals as `to` has (animate_rules.count_*, one for one).
     */
    public static void count(final View view, final double to, long ms, Interpolator ease,
                             final String prefix, final String suffix, final Runnable then) {
        if (!(view instanceof TextView)) return;
        ValueAnimator old = COUNTING.remove(view);
        if (old != null) old.cancel();
        final TextView label = (TextView) view;
        final int decimals = countDecimals(to);
        final double from = countStart(label.getText(), prefix, suffix);
        if (ms <= 0) {
            label.setText(prefix + countNumber(to, decimals) + suffix);
            if (then != null) then.run();
            return;
        }
        ValueAnimator animator = ValueAnimator.ofFloat(0f, 1f);
        animator.setDuration(ms);
        if (ease != null) animator.setInterpolator(ease);
        animator.addUpdateListener(a -> label.setText(
                prefix + countNumber(from + (to - from) * (float) a.getAnimatedValue(), decimals) + suffix));
        animator.addListener(new AnimatorListenerAdapter() {
            private boolean cancelled;
            @Override public void onAnimationCancel(Animator a) { cancelled = true; }
            @Override public void onAnimationEnd(Animator a) {
                if (COUNTING.get(view) == a) COUNTING.remove(view);
                if (!cancelled && then != null) then.run();
            }
        });
        COUNTING.put(view, animator);
        animator.start();
    }

    static int countDecimals(double value) {
        String text = String.valueOf(value).toLowerCase(java.util.Locale.ROOT);
        if (text.contains("e") || text.contains("n")) return 0;
        int dot = text.indexOf('.');
        if (dot < 0) return 0;
        int end = text.length();
        while (end > dot + 1 && text.charAt(end - 1) == '0') end--;
        return Math.min(6, end - dot - 1);
    }

    static double countStart(CharSequence shown, String prefix, String suffix) {
        String text = shown == null ? "" : shown.toString();
        if (!prefix.isEmpty() && text.startsWith(prefix)) text = text.substring(prefix.length());
        if (!suffix.isEmpty() && text.endsWith(suffix)) {
            text = text.substring(0, text.length() - suffix.length());
        }
        java.util.regex.Matcher found =
                java.util.regex.Pattern.compile("-?[0-9]+(?:\\.[0-9]+)?").matcher(text);
        return found.find() ? Double.parseDouble(found.group()) : 0.0;
    }

    static String countNumber(double value, int decimals) {
        long scaled = (long) Math.floor(value * Math.pow(10, decimals) + 0.5);
        String digits = Long.toString(Math.abs(scaled));
        if (decimals > 0) {
            StringBuilder padded = new StringBuilder(digits);
            while (padded.length() < decimals + 1) padded.insert(0, '0');
            digits = padded.substring(0, padded.length() - decimals) + "."
                    + padded.substring(padded.length() - decimals);
        }
        return (scaled < 0 ? "-" : "") + digits;
    }

    /**
     * set_state() with a transition: the drawable the view wore fades out over
     * the one it wears now, through the curve -- the Previewer blends a picture
     * of the box before and after the same way.
     */
    public static void crossfade(final View view, Drawable before, long ms, ApkpyEase ease) {
        if (view == null || before == null || ms <= 0) return;
        final Drawable after = view.getBackground();
        if (after == before) return;
        final Drawable old = before.getConstantState() != null
                ? before.getConstantState().newDrawable().mutate() : before;
        android.graphics.drawable.LayerDrawable both = new android.graphics.drawable.LayerDrawable(
                after == null ? new Drawable[]{old} : new Drawable[]{after, old});
        // A new background brings its own padding; the view keeps its own.
        final int l = view.getPaddingLeft(), t = view.getPaddingTop(),
                r = view.getPaddingRight(), b = view.getPaddingBottom();
        view.setBackground(both);
        view.setPadding(l, t, r, b);
        ValueAnimator fade = ValueAnimator.ofFloat(0f, 1f);
        fade.setDuration(ms);
        if (ease != null) fade.setInterpolator(ease);
        fade.addUpdateListener(a -> old.setAlpha(Math.max(0, Math.min(255,
                Math.round(255f * (1f - (float) a.getAnimatedValue()))))));
        fade.addListener(new AnimatorListenerAdapter() {
            @Override public void onAnimationEnd(Animator a) {
                if (view.getBackground() == both) {
                    view.setBackground(after);
                    view.setPadding(l, t, r, b);
                }
            }
        });
        fade.start();
    }

    /**
     * A @keyframes animation, as keyframes_rules.py plays it: tracks is
     * property, count, offset, value, offset, value... for each property; the
     * curve eases each stretch between two stops. iterations -1 is for ever;
     * direction 0 normal, 1 reverse, 2 alternate, 3 alternate-reverse; fill
     * 0 none, 1 forwards, 2 backwards, 3 both.
     */
    public static void keyframes(final View view, long ms, long delay, final ApkpyEase ease,
                                 int iterations, final int direction, final int fill,
                                 final double... tracks) {
        if (view == null) return;
        stopMoving(view);
        final float density = view.getResources().getDisplayMetrics().density;
        boolean background = false, text = false;
        for (int i = 0; i < tracks.length; i += 2 + 2 * (int) tracks[i + 1]) {
            background |= (int) tracks[i] == BACKGROUND;
            text |= (int) tracks[i] == COLOR;
        }
        keepOriginal(view, background, text);
        unclip(view);
        final ArgbEvaluator colours = new ArgbEvaluator();
        final int[] pass = {0};
        if (fill == 2 || fill == 3) {
            frame(view, tracks, ease, direction == 1 || direction == 3 ? 1.0 : 0.0, colours, density);
        }
        ValueAnimator animator = ValueAnimator.ofFloat(0f, 1f);
        animator.setInterpolator(new android.view.animation.LinearInterpolator());
        animator.setDuration(Math.max(0L, ms));
        animator.setStartDelay(Math.max(0L, delay));
        animator.setRepeatCount(iterations < 0 ? ValueAnimator.INFINITE : Math.max(0, iterations - 1));
        animator.setRepeatMode(ValueAnimator.RESTART);
        animator.addUpdateListener(a -> {
            double f = (float) a.getAnimatedValue();
            boolean back = direction == 1 || (direction == 2 && pass[0] % 2 == 1)
                    || (direction == 3 && pass[0] % 2 == 0);
            frame(view, tracks, ease, back ? 1.0 - f : f, colours, density);
        });
        animator.addListener(new AnimatorListenerAdapter() {
            private boolean cancelled;
            @Override public void onAnimationRepeat(Animator a) { pass[0]++; }
            @Override public void onAnimationCancel(Animator a) { cancelled = true; }
            @Override public void onAnimationEnd(Animator a) {
                if (RUNNING.get(view) == a) RUNNING.remove(view);
                if (cancelled) return;
                if (fill == 0 || fill == 2) {
                    // As CSS: with no fill, the component goes back to its own.
                    view.setAlpha(1f); view.setTranslationX(0f); view.setTranslationY(0f);
                    view.setScaleX(1f); view.setScaleY(1f); view.setRotation(0f);
                    if (ORIGINAL.containsKey(view)) view.setBackground(ORIGINAL.remove(view));
                    if (ORIGINAL_TEXT.containsKey(view) && view instanceof TextView) {
                        ((TextView) view).setTextColor(ORIGINAL_TEXT.remove(view));
                    }
                }
            }
        });
        RUNNING.put(view, animator);
        animator.start();
    }

    private static void frame(View view, double[] tracks, ApkpyEase ease, double progress,
                              ArgbEvaluator colours, float density) {
        for (int i = 0; i < tracks.length; i += 2 + 2 * (int) tracks[i + 1]) {
            int what = (int) tracks[i];
            int count = (int) tracks[i + 1];
            int first = i + 2;
            double value;
            if (progress <= tracks[first]) {
                value = tracks[first + 1];
            } else if (progress >= tracks[first + 2 * (count - 1)]) {
                value = tracks[first + 2 * (count - 1) + 1];
            } else {
                value = tracks[first + 1];
                for (int s = 0; s < count - 1; s++) {
                    double o1 = tracks[first + 2 * s], v1 = tracks[first + 2 * s + 1];
                    double o2 = tracks[first + 2 * s + 2], v2 = tracks[first + 2 * s + 3];
                    if (o1 <= progress && progress <= o2) {
                        double local = o2 > o1 ? (progress - o1) / (o2 - o1) : 1.0;
                        double eased = ease.value(local);
                        if (what == BACKGROUND || what == COLOR) {
                            set(view, what, ((Integer) colours.evaluate(
                                    (float) Math.max(0, Math.min(1, eased)),
                                    (int) (long) v1, (int) (long) v2)) & 0xFFFFFFFFL, density);
                            value = Double.NaN;
                        } else {
                            value = v1 + (v2 - v1) * eased;
                        }
                        break;
                    }
                }
            }
            if (!Double.isNaN(value)) set(view, what, value, density);
        }
    }

    private static double current(View view, int what, float density) {
        switch (what) {
            case OPACITY: return view.getAlpha();
            case X: return view.getTranslationX() / density;
            case Y: return view.getTranslationY() / density;
            case SCALE: return view.getScaleX();
            case ROTATE: return view.getRotation();
            case BACKGROUND: return backgroundColour(view) & 0xFFFFFFFFL;
            case COLOR: return (view instanceof TextView
                    ? ((TextView) view).getCurrentTextColor() : 0xFF000000) & 0xFFFFFFFFL;
            default: return 0;
        }
    }

    private static void set(View view, int what, double value, float density) {
        switch (what) {
            case OPACITY: view.setAlpha((float) Math.max(0, Math.min(1, value))); break;
            case X: view.setTranslationX((float) (value * density)); break;
            case Y: view.setTranslationY((float) (value * density)); break;
            case SCALE: view.setScaleX((float) value); view.setScaleY((float) value); break;
            case ROTATE: view.setRotation((float) value); break;
            case BACKGROUND: setBackground(view, (int) (long) value); break;
            case COLOR: if (view instanceof TextView) ((TextView) view).setTextColor((int) (long) value); break;
            default: break;
        }
    }

    private static int backgroundColour(View view) {
        Drawable d = view.getBackground();
        if (d instanceof ColorDrawable) return ((ColorDrawable) d).getColor();
        if (d instanceof GradientDrawable && android.os.Build.VERSION.SDK_INT >= 24) {
            android.content.res.ColorStateList c = ((GradientDrawable) d).getColor();
            if (c != null) return c.getDefaultColor();
        }
        return 0x00000000;
    }

    private static void setBackground(View view, int colour) {
        // The copy keepOriginal() put on: the one the view was inflated with
        // stays as it was, for set_state(None).
        Drawable d = view.getBackground();
        if (d instanceof GradientDrawable) {
            // The corners and the border of the component stay; only the fill moves.
            ((GradientDrawable) d).setColor(colour);
        } else if (d instanceof ColorDrawable) {
            ((ColorDrawable) d).setColor(colour);
        } else {
            view.setBackgroundColor(colour);
        }
    }
}
'''

# The properties animate() takes, and their number in ApkpyMotion.
PROPERTY_CODES = {"opacity": 0, "x": 1, "y": 2, "scale": 3, "rotate": 4,
                  "background": 5, "color": 6}


def motion_java(package):
    return (_MOTION_JAVA.replace("__PACKAGE__", package)
            .replace("__SWITCH_OUT__", _rules.SWITCH_OUT)
            .replace("__SWITCH_IN__", _rules.SWITCH_IN))


# --- comp.animate(...) in the reader and in the Java ------------------------

import ast as _ast

from ... import animate_rules as _rules

METHODS = ("animate", "stop_animation", "count_to") + tuple(_rules.GESTURES)


def is_call(reader, func):
    """`comp.animate(...)`, a gesture or `comp.stop_animation()` on a component."""
    # A component the module makes further down counts too (prescan).
    return (isinstance(func, _ast.Attribute) and func.attr in METHODS
            and isinstance(func.value, _ast.Name)
            and (func.value.id in getattr(reader, "component_vars", {})
                 or func.value.id in getattr(reader, "component_names_ahead", ())))


def _constant(node, kinds):
    return isinstance(node, _ast.Constant) and isinstance(node.value, kinds) \
        and not isinstance(node.value, bool)


def _flag(node, name, line):
    if node is None:
        return False
    if isinstance(node, _ast.Constant) and isinstance(node.value, bool):
        return node.value
    _rules.refuse("%s= of animate() is True or False, written as it is." % name,
                  "%s=%s" % (name, _ast.dump(node)), line)


def parse(reader, call, func):
    """The command for one of METHODS."""
    py_var = func.value.id
    line = getattr(call, "lineno", 0)
    if func.attr == "count_to":
        return _parse_count(reader, call, py_var, line)
    if call.args:
        _rules.refuse("animate() takes its values by name.",
                      "%s.%s(%s, ...)" % (py_var, func.attr, "..."), line,
                      suggestions=['%s.animate(opacity=0.5)' % py_var])
    if func.attr == "stop_animation":
        return {"type": "comp_animate", "py_var": py_var, "stop": True}
    keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    if func.attr == "animate":
        _rules.check_names(keywords, line)
        props = {name: node for name, node in keywords.items() if name in _rules.PROPERTIES}
        if not props:
            _rules.refuse("animate() was given nothing to move.", "%s.animate(...)" % py_var, line,
                          suggestions=['%s.animate(opacity=0.5)' % py_var,
                                       '%s.animate(x=40, duration=300)' % py_var])
        gesture = None
    else:
        allowed = ("duration", "then")
        for name in keywords:
            if name not in allowed:
                _rules.refuse("%s() takes duration= and then=." % func.attr,
                              "%s.%s(%s=...)" % (py_var, func.attr, name), line)
        props, gesture = {}, func.attr
    curve_node = keywords.get("curve")
    if curve_node is not None and not (_constant(curve_node, str)):
        _rules.refuse("curve= of animate() is written as it is, a word in quotes.",
                      "curve=...", line, suggestions=['curve="emphasized"'])
    curve = _rules.curve_of(curve_node.value if curve_node is not None else None, line)
    then = None
    if "then" in keywords:
        then = reader._parse_callback_kw(call, "then", "%s_then" % py_var)
    return {
        "type": "comp_animate", "py_var": py_var, "line": line,
        "props": props, "gesture": gesture, "curve": curve,
        "duration_node": keywords.get("duration"), "delay_node": keywords.get("delay"),
        "loop": _flag(keywords.get("loop"), "loop", line),
        "reverse": _flag(keywords.get("reverse"), "reverse", line),
        "then": then,
    }


def _parse_count(reader, call, py_var, line):
    """label.count_to(1234, duration=800, prefix="", suffix=" steps", then=fn)."""
    keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    for name in keywords:
        if name not in _rules.COUNT_OPTIONS + ("value",):
            _rules.refuse("count_to() has no %s=." % name, "%s.count_to(..., %s=...)" % (py_var, name),
                          line, suggestions=['%s.count_to(1234, duration=800, suffix=" steps")' % py_var])
    target = call.args[0] if call.args else keywords.get("value")
    if target is None or len(call.args) > 1:
        _rules.refuse("count_to() counts to one number, given first.",
                      "%s.count_to(...)" % py_var, line,
                      suggestions=['%s.count_to(1234)' % py_var])
    curve_node = keywords.get("curve")
    if curve_node is not None and not _constant(curve_node, str):
        _rules.refuse("curve= of count_to() is written as it is, a word in quotes.",
                      "curve=...", line, suggestions=['curve="emphasized"'])
    then = None
    if "then" in keywords:
        then = reader._parse_callback_kw(call, "then", "%s_then" % py_var)
    return {
        "type": "comp_animate", "py_var": py_var, "line": line, "count": target,
        "curve": _rules.curve_of(curve_node.value if curve_node is not None else _rules.COUNT_CURVE,
                                 line),
        "duration_node": keywords.get("duration"),
        "prefix": keywords.get("prefix"), "suffix": keywords.get("suffix"), "then": then,
    }


def is_swap(func, call):
    """`x.set_value(v, animate="fade")` / `x.set_src(s, animate="fade")`."""
    return (isinstance(func, _ast.Attribute) and func.attr in ("set_value", "set_src")
            and isinstance(func.value, _ast.Name) and bool(call.args)
            and any(kw.arg == "animate" for kw in call.keywords))


def parse_swap(reader, call, func):
    py_var = func.value.id
    line = getattr(call, "lineno", 0)
    keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    for name in keywords:
        if name not in ("animate", "duration"):
            _rules.refuse("%s() has no %s=." % (func.attr, name),
                          "%s.%s(..., %s=...)" % (py_var, func.attr, name), line)
    kind = keywords["animate"]
    if not _constant(kind, str):
        _rules.refuse("animate= is written as it is, a word in quotes.", "animate=...", line,
                      suggestions=['%s.%s("...", animate="fade")' % (py_var, func.attr)])
    switch = _rules.switch_of(kind.value, line)
    value = call.args[0]
    if func.attr == "set_src" and _constant(value, str):
        reader.set_src_assets.add(value.value)
    inner = {"type": "comp_set_src" if func.attr == "set_src" else "comp_set_value",
             "py_var": py_var, "val_node": value}
    return {"type": "comp_swap", "py_var": py_var, "line": line, "switch": switch,
            "duration_node": keywords.get("duration"), "inner": inner}


def emit_swap(owner, indent, cmd):
    """The Java of one comp_swap. The value is worked out first, and final:
    the change runs later, inside a lambda."""
    from . import pending_views
    inner = cmd["inner"]
    line = cmd.get("line", 0)
    view = owner._visible_view_of(cmd["py_var"])
    comp = owner._get_comp_from_py_var(cmd["py_var"])
    value = owner._val_to_java(inner["val_node"])
    if not view or comp is None:
        # On another screen there is nothing on view to move.
        if inner["type"] == "comp_set_value":
            owner._pending_put(indent, inner, pending_views.VALUE, value)
        return
    is_src = inner["type"] == "comp_set_src"
    if comp.get("comp_type") not in (("image", "avatar") if is_src else ("label", "button")):
        _rules.refuse("animate= changes the text of a label or a button, and a picture.",
                      "%s.%s(..., animate=...)" % (cmd["py_var"], "set_src" if is_src else "set_value"),
                      line)
    preset = owner.styles.get("__theme__", {}).get("motion")
    y_out, y_in, scale = cmd["switch"]
    lines = owner.lines
    lines.append("%s{" % indent)
    lines.append("%s    final String _swapped = String.valueOf(%s);" % (indent, value))
    lines.append("%s    ApkpyMotion.swap(findViewById(R.id.%s), %s, %r, %r, %r, %r, () -> {" % (
        indent, view, _ms_java(owner, cmd.get("duration_node"), preset, line, _rules.SWITCH_MOMENTS),
        _rules.SWITCH_SHARE, y_out, y_in, scale))
    if is_src:
        lines.append("%s        _apkpySetImage(R.id.%s, _swapped);" % (indent, comp["_java_var"]))
    else:
        owner._emit_set_value_by_id(indent + "        ", comp, comp["_java_var"], "_swapped")
    lines.append("%s    });" % indent)
    lines.append("%s}" % indent)


def _text_java(owner, node):
    if node is None:
        return '""'
    if _constant(node, str):
        import json
        return json.dumps(node.value, ensure_ascii=False)
    return "String.valueOf(%s)" % owner._val_to_java(node)


def _ms_java(owner, node, preset, line, moments=1.0):
    if node is None or _constant(node, (int, float, str)):
        value = None if node is None else node.value
        return "%dL" % _rules.duration_of(value, preset, line, moments)
    if motion_disabled(preset):
        return "0L"
    return "(long) Double.parseDouble(String.valueOf(%s))" % owner._val_to_java(node)


def motion_disabled(preset):
    from ... import motion
    return motion.is_disabled(preset)


def _number_java(owner, node):
    if _constant(node, (int, float)):
        return repr(float(node.value))
    if isinstance(node, _ast.UnaryOp) and isinstance(node.op, _ast.USub) \
            and _constant(node.operand, (int, float)):
        return repr(-float(node.operand.value))
    return "Double.parseDouble(String.valueOf(%s))" % owner._val_to_java(node)


def _colour_java(owner, node, line):
    if _constant(node, str):
        return "(double) 0x%08XL" % _rules.argb(_rules.colour_of(node.value, line))
    return ("(double) (android.graphics.Color.parseColor(String.valueOf(%s)) & 0xFFFFFFFFL)"
            % owner._val_to_java(node))


def _pairs(values):
    """{property: java value} -> the Java of `property, value, ...`."""
    return ", ".join("ApkpyMotion.%s, %s" % (name.upper(), java) for name, java in values)


def java(owner, indent, cmd, jv):
    """The Java lines of one comp_animate command on view `jv`."""
    view = "findViewById(R.id.%s)" % jv
    if cmd.get("stop"):
        return ["%sApkpyMotion.stop(%s);" % (indent, view)]
    preset = owner.styles.get("__theme__", {}).get("motion")
    line = cmd.get("line", 0)
    then = "() -> pythonCallback_%s()" % cmd["then"] if cmd.get("then") else "null"
    if cmd.get("count") is not None:
        return ["%sApkpyMotion.count(%s, %s, %s, %s, %s, %s, %s);" % (
            indent, view, _number_java(owner, cmd["count"]),
            _ms_java(owner, cmd.get("duration_node"), preset, line, _rules.COUNT_MOMENTS),
            java_new(cmd["curve"]), _text_java(owner, cmd.get("prefix")),
            _text_java(owner, cmd.get("suffix")), then)]
    if cmd.get("gesture"):
        first, steps, moments = _rules.GESTURES[cmd["gesture"]]
        total = _ms_java(owner, cmd.get("duration_node"), preset, line, moments)
        lines = ["%s{" % indent, "%s    final View _moved = %s;" % (indent, view)]
        if first:
            lines.append("%s    ApkpyMotion.put(_moved, %s);" % (
                indent, _pairs((name, repr(float(v))) for name, v in first.items())))
        # Each step starts when the one before ends: the last hands over to then=.
        call = then
        for targets, share, curve in reversed(steps):
            ms = "(long) (%s * %r)" % (total, share)
            call = "() -> ApkpyMotion.to(_moved, %s, 0L, %s, false, false, %s, %s)" % (
                ms, java_new(curve), call, _pairs((n, repr(float(v))) for n, v in targets.items()))
        lines.append("%s    (%s).run();" % (indent, "(Runnable) " + call))
        lines.append("%s}" % indent)
        return lines
    values = []
    for name, node in cmd["props"].items():
        if name in _rules.COLOURS:
            values.append((name, _colour_java(owner, node, line)))
        else:
            values.append((name, _number_java(owner, node)))
    delay = "0L" if cmd.get("delay_node") is None else _ms_java(owner, cmd["delay_node"], None, line)
    return ["%sApkpyMotion.to(%s, %s, %s, %s, %s, %s, %s, %s);" % (
        indent, view, _ms_java(owner, cmd.get("duration_node"), preset, line), delay,
        java_new(cmd["curve"]), "true" if cmd.get("loop") else "false",
        "true" if cmd.get("reverse") else "false", then, _pairs(values))]


from ... import keyframes_rules as _keyframes

_DIRECTION = {"normal": 0, "reverse": 1, "alternate": 2, "alternate-reverse": 3}
_FILL = {"none": 0, "forwards": 1, "backwards": 2, "both": 3}
_TYPES = {"input_field": "inputs"}


def keyframes_of(comp, styles, keyframes):
    """(animation, tracks) of a component, or None: its cascaded style names
    an animation that a @keyframes defines, and the theme lets things move."""
    from ...theme import component_style
    from ... import motion
    if motion.is_disabled(styles.get("__theme__", {}).get("motion")):
        return None
    kind = _TYPES.get(comp.get("comp_type"), comp.get("comp_type"))
    style = component_style(styles, kind, comp.get("id"), variant=comp.get("variant"))
    animation = _keyframes.animation_of(style)
    if not animation or animation["name"] not in (keyframes or {}):
        return None
    tracks = _keyframes.tracks(keyframes[animation["name"]], _colour_or_none)
    if not tracks or easing.parse(animation["curve"]) is None:
        return None
    return animation, tracks


def _colour_or_none(text):
    try:
        return _rules.colour_of(text)
    except Exception:
        return None


def java_keyframes(indent, view_id, animation, tracks):
    """The Java line that starts a component's @keyframes when the screen opens."""
    flat = []
    for name, points in tracks.items():
        flat.append("ApkpyMotion.%s, %d" % (name.upper(), len(points)))
        for offset, value in points:
            if name in _keyframes.COLOURS:
                flat.append("%r, (double) 0x%08XL" % (float(offset), _rules.argb(value)))
            else:
                flat.append("%r, %r" % (float(offset), float(value)))
    return "%sApkpyMotion.keyframes(findViewById(R.id.%s), %dL, %dL, %s, %d, %d, %d, %s);" % (
        indent, view_id, animation["ms"], animation["delay"], java_new(animation["curve"]),
        animation["iterations"], _DIRECTION[animation["direction"]], _FILL[animation["fill"]],
        ", ".join(flat))


def _numbers(numbers):
    return ", ".join(repr(float(n)) for n in numbers)


def java_new(curve):
    """The Java that makes `curve` (a name, cubic-bezier(...) or a spec)."""
    kind, numbers = easing.spec(curve)
    args = [str(_KIND[kind])] + ([_numbers(numbers)] if numbers else [])
    return "new ApkpyEase(%s)" % ", ".join(args)


def ease_java(package):
    cases = []
    for name in easing.names():
        kind, numbers = easing.CURVES[name]
        args = [str(_KIND[kind])] + ([_numbers(numbers)] if numbers else [])
        cases.append('            case "%s": return new ApkpyEase(%s);' % (name, ", ".join(args)))
    default = _numbers(easing.CURVES[easing.DEFAULT][1])
    return (_JAVA.replace("__PACKAGE__", package)
            .replace("__CASES__", "\n".join(cases))
            .replace("__DEFAULT__", default))
