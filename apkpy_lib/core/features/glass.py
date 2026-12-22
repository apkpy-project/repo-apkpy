"""glass, on the phone: ApkpyGlass, the view's background (glass_rules.py).

The background records what is drawn behind the view -- every view the screen
draws before it, from the window down -- into a RenderNode a margin wider than
the view, and draws that node with a RenderEffect: the blur and the colour
(Android 12 and later), and on Android 13 and later a shader that bends the
edge, the same formula as glass_rules.offset(). Then the tint, the sheen, the
rim's light and the border, and the view is clipped to its rounded outline.

The node holds the other views' own display lists, so what changes inside
them shows through as it changes; a scroll or a new layout records it again.
Android 11 and earlier, and a picture of the view drawn in software, show the
tint at the strength that keeps text readable (glass_rules.FALLBACK_TINT).

It moves as glass_rules' last part says: a finger lights it (setHotspot, or
the middle of the child held) and a glass that can be tapped swells, on a
spring stepped each frame by the Choreographer; a bottom bar's chosen tab is
a drop drawn here, in place of Material's indicator, that slides between the
tabs and follows a finger along the bar (each tab is its own Activity: where
the drop was is kept in a static field and the next screen's bar starts from
it); a glass shown again comes in as the blur and the bend grow. Android's
animator scale is read as the animators read it; at 0 nothing moves.
"""

from ... import glass_rules as rules

JAVA_FILE = "java/ApkpyGlass.java"


def _f(value):
    text = ("%.3f" % float(value)).rstrip("0").rstrip(".")
    return (text if text not in ("", "-0") else "0") + "f"


def setup_java(indent, view, style, theme_tokens, color_java, resolve, radius_dp=None):
    """The line that makes ``view`` (a Java expression) glass, from the
    component's own CSS; [] when it asks for none.

    ``color_java`` writes a colour as Java (a theme token stays a resource, so
    the night palette reaches the tint); ``resolve`` turns CSS into the
    engine's #AARRGGBB."""
    glass = rules.parse(style)
    if glass is None:
        return []
    given = style.get("background-color") or style.get("backgroundcolor")
    colour = given or (theme_tokens or {}).get("surface") or "#FFFFFF"
    resolved = resolve(colour)
    alpha = _alpha_of(resolved) if given else None
    tint_alpha = rules.tint_alpha(glass, alpha)
    if radius_dp is None:
        radius_dp = max(_corner_radii(style.get("border-radius", "0")))
    border = style.get("border-color")
    border_dp = 0.0
    if border and str(border).strip().lower() != "none":
        border_dp = _number(style.get("border-width", "1"))
    border_java = color_java(resolve(border)) if border_dp > 0 else None
    return ["%sApkpyGlass.on(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %d);" % (
        indent, view, _f(radius_dp), _f(glass.blur), _f(glass.saturate), _f(glass.depth),
        _f(glass.bezel), _f(glass.dispersion), _f(glass.rim), _f(glass.sheen),
        color_java(resolved), _f(tint_alpha), _f(rules.FALLBACK_TINT),
        border_java or "0", _f(border_dp), press_mode(style))]


# How a glass answers a finger (ApkpyGlass.PRESS_*): it swells and lights,
# only lights (``press: scale`` keeps its own shrink), or nothing.
PRESS_SWELL, PRESS_LIGHT, PRESS_NONE = 0, 1, 2


def press_mode(style):
    from ... import motion
    raw = (style or {}).get("press")
    try:
        mode = motion.normalise_press(raw) if raw else None
    except ValueError:
        mode = None
    return {"none": PRESS_NONE, "scale": PRESS_LIGHT}.get(mode, PRESS_SWELL)


def bar_java(indent, view, index, pill_java):
    """The line that makes a glass bottom bar's chosen tab a drop of glass.

    ``index`` is a number, or the name of a Java int (the tabs' host).
    """
    index = index if isinstance(index, str) else "%d" % int(index)
    return "%sApkpyGlass.bar(%s, %s, %s);" % (indent, view, index, pill_java)


def bar_to_java(indent, view, index_java):
    """The line that slides a glass bar's drop to another tab."""
    return "%sApkpyGlass.barTo(%s, %s);" % (indent, view, index_java)


def _alpha_of(value):
    raw = str(value or "").strip().lstrip("#")
    if len(raw) == 8:
        try:
            return int(raw[:2], 16) / 255.0
        except ValueError:
            return None
    return 1.0 if len(raw) in (3, 6) else None


def _number(value):
    import re
    match = re.match(r"\s*(\d+(?:\.\d+)?)", str(value or ""))
    return float(match.group(1)) if match else 0.0


def _corner_radii(value):
    from ...layout_engine import corner_radii
    return corner_radii(value)


_LENS = r'''
uniform shader content;
uniform float2 size;
uniform float2 origin;
uniform float2 bounds;
uniform float radius;
uniform float bezel;
uniform float depth;
uniform float dispersion;

float box(float2 p, float2 b, float r) {
    float2 q = abs(p) - b + float2(r);
    return length(max(q, float2(0.0))) + min(max(q.x, q.y), 0.0) - r;
}

half4 at(float2 coord) {
    return content.eval(clamp(coord, float2(0.5), bounds - float2(0.5)));
}

half4 main(float2 coord) {
    float2 halfSize = size * 0.5;
    float2 p = coord - origin - halfSize;
    float d = box(p, halfSize, radius);
    if (d > 0.0 || d < -bezel) {
        return content.eval(coord);
    }
    float2 n = float2(box(p + float2(1.0, 0.0), halfSize, radius) - box(p - float2(1.0, 0.0), halfSize, radius),
                      box(p + float2(0.0, 1.0), halfSize, radius) - box(p - float2(0.0, 1.0), halfSize, radius));
    float len = length(n);
    if (len < 0.000001) {
        return content.eval(coord);
    }
    float t = clamp(1.0 + d / bezel, 0.0, 1.0);
    float2 off = n / len * depth * (1.0 - sqrt(max(0.0, 1.0 - t * t)));
    half4 middle = at(coord + off);
    if (dispersion <= 0.0) {
        return middle;
    }
    half red = at(coord + off * (1.0 + dispersion)).r;
    half blue = at(coord + off * (1.0 - dispersion)).b;
    return half4(red, middle.g, blue, middle.a);
}
'''


_JAVA = '''package __PACKAGE__;

import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Matrix;
import android.graphics.Outline;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.RecordingCanvas;
import android.graphics.RenderEffect;
import android.graphics.RenderNode;
import android.graphics.RuntimeShader;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.DrawableWrapper;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Build;
import android.os.SystemClock;
import android.provider.Settings;
import android.view.Choreographer;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.view.ViewParent;
import android.view.ViewTreeObserver;
import android.view.animation.PathInterpolator;
import androidx.annotation.RequiresApi;
import java.util.ArrayList;

/** glass: what is behind a view, blurred, bent at its edge and tinted
 *  (glass_rules.py). The view's background; see core/features/glass.py. */
final class ApkpyGlass extends Drawable {
    private static final float RIM_DP = __RIM_DP__f;
    private static final float SHEEN_REACH = __SHEEN_REACH__f;
    private static final float[] RIM_AT = {__RIM_AT__};
    private static final float[] RIM_LIGHT = {__RIM_LIGHT__};
    private static final String LENS = __LENS__;
    // Above zero while some glass records what is behind it: a glass drawn
    // into another's backdrop is drawn as its tint, not recorded again.
    private static int recording;

    // Motion (glass_rules): the spring (0: the theme turned motion off), how
    // long a glass takes to come in, the light, the swell and the bar's drop.
    static final int PRESS_SWELL = 0, PRESS_LIGHT = 1, PRESS_NONE = 2;
    private static final float SPRING_K = __SPRING_K__f, SPRING_C = __SPRING_C__f;
    private static final float STEP_S = __STEP_S__f;
    private static final long APPEAR_MS = __APPEAR_MS__L;
    private static final PathInterpolator APPEAR = new PathInterpolator(__APPEAR_CURVE__);
    private static final float PRESS_GROW_DP = __PRESS_GROW_DP__f, PRESS_GROW_MAX = __PRESS_GROW_MAX__f;
    private static final float GLOW_ALPHA = __GLOW_ALPHA__f, GLOW_REACH_DP = __GLOW_REACH_DP__f;
    private static final float RIM_BOOST = __RIM_BOOST__f;
    private static final float DROP_LIFT = __DROP_LIFT__f, DROP_GLASS = __DROP_GLASS__f;
    private static final float DROP_STRETCH = __DROP_STRETCH__f, DROP_SQUASH = __DROP_SQUASH__f;
    private static final float DROP_SPEED_DP = __DROP_SPEED_DP__f, DROP_RIM = __DROP_RIM__f;
    private static final float REST_PX = 125f;      // glass_rules.at_rest's unit: a quarter pixel
    // Where the bar's drop was when a tab was chosen (a fraction of the bar),
    // and a count of those moments: each tab is an Activity of its own, and
    // the next one's bar starts its drop from there.
    private static float lastBarX = -1f;
    private static int barSerial;

    private final View host;
    private final float radius, sigma, saturate, depth, bezel, dispersion, rim, sheen, rimWidth;
    private final float borderWidth;
    private final int tint, fallbackTint, border;
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint gloss = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint light = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint edge = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();
    private final RectF inner = new RectF();
    private Object backdrop;

    private final int pressMode;
    private boolean pressed, growing, running, wasShown, seenHidden;
    private float press, pressV, glowX = -1f, glowY = -1f, appear = 1f, timeScale = 1f;
    private long appearStart = -1L, lastFrame;
    private float sx, sv;
    private final Paint glow = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Matrix glowAt = new Matrix();
    private RadialGradient glowShader;
    private float glowReach;
    private final Rect spot = new Rect();
    private final Choreographer.FrameCallback frame = this::onFrame;
    // A bottom bar: its chosen tab, the drop, the finger on it.
    private boolean isBar, dragging;
    private int barIndex = -1, dropColour, heldItem = -1, seenSerial = -1, indicatorId;
    private float dropX = -1f, dropV, dropTarget, lift, liftV, liftTarget, touchX, fingerX;
    private final RectF drop = new RectF();
    private final RectF dropEdge = new RectF();
    private final RectF dropAt = new RectF();
    private final Paint dropFill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint dropLight = new Paint(Paint.ANTI_ALIAS_FLAG);

    private ApkpyGlass(View host, float radius, float sigma, float saturate, float depth,
                       float bezel, float dispersion, float rim, float sheen, int tint,
                       int fallbackTint, int border, float borderWidth, float rimWidth,
                       int pressMode) {
        this.host = host;
        this.pressMode = pressMode;
        this.radius = radius;
        this.sigma = sigma;
        this.saturate = saturate;
        this.depth = depth;
        this.bezel = bezel;
        this.dispersion = dispersion;
        this.rim = rim;
        this.sheen = sheen;
        this.tint = tint;
        this.fallbackTint = fallbackTint;
        this.border = border;
        this.borderWidth = borderWidth;
        this.rimWidth = rimWidth;
        light.setStyle(Paint.Style.STROKE);
        light.setStrokeWidth(rimWidth);
        edge.setStyle(Paint.Style.STROKE);
        edge.setStrokeWidth(borderWidth);
        edge.setColor(border);
        dropLight.setStyle(Paint.Style.STROKE);
        dropLight.setStrokeWidth(rimWidth);
    }

    /** Make ``view`` glass. ``tintAlpha`` is how strong the tint lies over
     *  what is behind; ``fallbackAlpha`` the least it lies with nothing behind
     *  (Android 11 and earlier, a software picture of the view). */
    static void on(final View view, float radiusDp, float blurDp, float saturate, float depthDp,
                   float bezelDp, float dispersion, float rim, float sheen, int tint,
                   float tintAlpha, float fallbackAlpha, int border, float borderDp, int press) {
        if (view == null) return;
        float d = view.getResources().getDisplayMetrics().density;
        int seen = withAlpha(tint, tintAlpha);
        int unseen = Color.alpha(seen) < Math.round(fallbackAlpha * 255f)
                ? withAlpha(seen, fallbackAlpha) : seen;
        final ApkpyGlass glass = new ApkpyGlass(view, radiusDp * d, blurDp * d, saturate,
                depthDp * d, bezelDp * d, dispersion, rim, sheen, seen, unseen, border,
                borderDp * d, RIM_DP * d, press);
        if (view instanceof com.google.android.material.card.MaterialCardView) {
            com.google.android.material.card.MaterialCardView card =
                    (com.google.android.material.card.MaterialCardView) view;
            card.setCardBackgroundColor(Color.TRANSPARENT);
            card.setStrokeWidth(0);
            card.setCardElevation(0f);
        }
        // A shadow is drawn under the whole outline: through glass it is a
        // grey stain, not a shadow.
        view.setElevation(0f);
        if (press != PRESS_NONE && view instanceof ViewGroup) {
            // A glass with a button in it (a floating button) lights where
            // the button is held: its state takes its children's.
            ((ViewGroup) view).setAddStatesFromChildren(true);
            quietClear((ViewGroup) view);
        }
        // Material's card lifts itself when pressed; the glass swells instead.
        if (press == PRESS_SWELL && view instanceof com.google.android.material.card.MaterialCardView) {
            view.setStateListAnimator(null);
        }
        view.setBackground(glass);
        view.setOutlineProvider(ViewOutlineProvider.BACKGROUND);
        view.setClipToOutline(true);
        final ViewTreeObserver.OnScrollChangedListener moved = view::invalidate;
        final ViewTreeObserver.OnGlobalLayoutListener laid = () -> {
            glass.checkShown();
            view.invalidate();
        };
        View.OnAttachStateChangeListener watch = new View.OnAttachStateChangeListener() {
            @Override public void onViewAttachedToWindow(View v) {
                v.getViewTreeObserver().addOnScrollChangedListener(moved);
                v.getViewTreeObserver().addOnGlobalLayoutListener(laid);
            }
            @Override public void onViewDetachedFromWindow(View v) {
                v.getViewTreeObserver().removeOnScrollChangedListener(moved);
                v.getViewTreeObserver().removeOnGlobalLayoutListener(laid);
            }
        };
        view.addOnAttachStateChangeListener(watch);
        if (view.isAttachedToWindow()) watch.onViewAttachedToWindow(view);
    }

    private static int withAlpha(int colour, float alpha) {
        int a = Math.max(0, Math.min(255, Math.round(alpha * 255f)));
        return (a << 24) | (colour & 0x00FFFFFF);
    }

    /** Make a glass bottom bar's chosen tab (``index``) a drop of glass in
     *  ``pill``, the colour of Material's indicator, which it replaces. */
    static void bar(final View view, int index, int pill) {
        if (view == null || !(view.getBackground() instanceof ApkpyGlass)) return;
        final ApkpyGlass glass = (ApkpyGlass) view.getBackground();
        glass.isBar = true;
        glass.barIndex = index;
        glass.dropColour = pill;
        if (view instanceof ViewGroup) ((ViewGroup) view).setAddStatesFromChildren(false);
        if (view instanceof com.google.android.material.navigation.NavigationBarView) {
            ((com.google.android.material.navigation.NavigationBarView) view)
                    .setItemActiveIndicatorColor(ColorStateList.valueOf(Color.TRANSPARENT));
        }
        view.post(glass::hookItems);
        view.invalidate();
    }

    /** Another tab chosen on a bar that stays (the tabs share one window):
     *  the drop slides to it, as it follows a finger. */
    static void barTo(View view, int index) {
        if (view == null || !(view.getBackground() instanceof ApkpyGlass)) return;
        ((ApkpyGlass) view.getBackground()).barIndex = index;
        view.invalidate();
    }

    private static float clamp01(float value) {
        return Math.max(0f, Math.min(1f, value));
    }

    private float density() {
        return host.getResources().getDisplayMetrics().density;
    }

    // --- Motion ------------------------------------------------------------

    private void kick() {
        if (running) return;
        running = true;
        lastFrame = 0L;
        timeScale = 1f;
        try {
            timeScale = Settings.Global.getFloat(host.getContext().getContentResolver(),
                    Settings.Global.ANIMATOR_DURATION_SCALE, 1f);
        } catch (Exception ignored) {
        }
        Choreographer.getInstance().postFrameCallback(frame);
    }

    /** glass_rules.spring_step: (sx, sv) ``seconds`` later. */
    private void step(float x, float v, float target, float seconds) {
        float left = seconds;
        while (left > 1e-6f) {
            float h = Math.min(STEP_S, left);
            v += (-SPRING_K * (x - target) - SPRING_C * v) * h;
            x += v * h;
            left -= h;
        }
        sx = x;
        sv = v;
    }

    /** glass_rules.at_rest. */
    private static boolean atRest(float x, float v, float target, float unit) {
        return Math.abs(x - target) < 0.002f * unit && Math.abs(v) < 0.05f * unit;
    }

    private void onFrame(long nanos) {
        float dt = lastFrame == 0L ? 0.016f : Math.min(0.064f, (nanos - lastFrame) / 1e9f);
        lastFrame = nanos;
        boolean off = SPRING_K <= 0f || timeScale <= 0f;
        float t = off ? 0f : dt / timeScale;
        boolean moving = false;
        if (!isBar) {
            float target = pressed ? 1f : 0f;
            if (off) {
                press = target;
                pressV = 0f;
            } else {
                step(press, pressV, target, t);
                press = sx;
                pressV = sv;
                if (atRest(press, pressV, target, 1f)) {
                    press = target;
                    pressV = 0f;
                } else {
                    moving = true;
                }
            }
            if (growing) {
                float d = density();
                float longer = Math.max(1f, Math.max(host.getWidth(), host.getHeight()) / d);
                float grow = Math.min(PRESS_GROW_MAX, 1f + PRESS_GROW_DP / longer);
                float scale = 1f + (grow - 1f) * press;
                host.setScaleX(scale);
                host.setScaleY(scale);
                if (!pressed && !moving) growing = false;
            }
        }
        if (appearStart >= 0L) {
            long total = off ? 0L : (long) (APPEAR_MS * timeScale);
            float f = total <= 0L ? 1f
                    : Math.min(1f, (SystemClock.uptimeMillis() - appearStart) / (float) total);
            appear = f >= 1f ? 1f : APPEAR.getInterpolation(f);
            if (f >= 1f) appearStart = -1L;
            else moving = true;
        }
        if (isBar && dropX >= 0f) {
            if (off) {
                dropX = dropTarget;
                dropV = 0f;
                lift = liftTarget;
                liftV = 0f;
            } else {
                step(dropX, dropV, dropTarget, t);
                dropX = sx;
                dropV = sv;
                if (atRest(dropX, dropV, dropTarget, REST_PX)) {
                    dropX = dropTarget;
                    dropV = 0f;
                } else {
                    moving = true;
                }
                step(lift, liftV, liftTarget, t);
                lift = sx;
                liftV = sv;
                if (atRest(lift, liftV, liftTarget, 1f)) {
                    lift = liftTarget;
                    liftV = 0f;
                } else {
                    moving = true;
                }
            }
        }
        invalidateSelf();
        host.invalidate();
        if (moving) Choreographer.getInstance().postFrameCallback(frame);
        else running = false;
    }

    /** show() after hide(): the glass comes in as the light bends more. */
    private void checkShown() {
        boolean shown = host.isShown();
        if (!shown) {
            seenHidden = true;
        } else if (!wasShown && seenHidden && APPEAR_MS > 0L && SPRING_K > 0f) {
            appear = 0f;
            appearStart = SystemClock.uptimeMillis();
            kick();
        }
        wasShown = shown;
    }

    @Override
    public boolean isStateful() {
        return !isBar && pressMode != PRESS_NONE;
    }

    @Override
    protected boolean onStateChange(int[] state) {
        if (isBar || pressMode == PRESS_NONE) return false;
        boolean now = false;
        for (int s : state) {
            if (s == android.R.attr.state_pressed) {
                now = true;
                break;
            }
        }
        if (now == pressed) return false;
        pressed = now;
        if (now) {
            View child = host.isPressed() ? null : pressedIn(host);
            if (child != null && host instanceof ViewGroup) {
                // A button in it is held: the light is where the button is,
                // and the glass swells when the button is most of it.
                child.getDrawingRect(spot);
                ((ViewGroup) host).offsetDescendantRectToMyCoords(child, spot);
                glowX = spot.exactCenterX();
                glowY = spot.exactCenterY();
                // The glass is that button's when the button is most of it,
                // or the only thing in it to tap (a floating button).
                growing = pressMode == PRESS_SWELL
                        && (spot.width() * (float) spot.height() >= 0.6f * host.getWidth() * host.getHeight()
                            || tappable(host) == 1);
            } else {
                growing = pressMode == PRESS_SWELL;
                if (glowX < 0f) {
                    glowX = getBounds().exactCenterX();
                    glowY = getBounds().exactCenterY();
                }
            }
            if (growing && host.getParent() instanceof ViewGroup) {
                // Grown, it reaches into its parent's padding, which cut it.
                ((ViewGroup) host.getParent()).setClipToPadding(false);
            }
        }
        kick();
        return true;
    }

    // A clear button in a glass that answers a finger fills with a colour of
    // its own when pressed -- a dark disc on the glass. The glass shows the
    // press: the button keeps every other state (disabled, focused).
    private static void quietClear(ViewGroup group) {
        for (int i = 0, n = group.getChildCount(); i < n; i++) {
            View child = group.getChildAt(i);
            Drawable background = child.getBackground();
            if (child.isClickable() && background instanceof StateListDrawable
                    && clearAtRest(background)) {
                child.setBackground(new Unpressed(background));
            }
            if (child instanceof ViewGroup) quietClear((ViewGroup) child);
        }
    }

    private static boolean clearAtRest(Drawable background) {
        Drawable.ConstantState state = background.getConstantState();
        if (state == null) return false;
        Drawable copy = state.newDrawable().mutate();
        copy.setState(new int[] {android.R.attr.state_enabled});
        Drawable now = copy.getCurrent();
        if (!(now instanceof GradientDrawable)) return false;
        ColorStateList fill = ((GradientDrawable) now).getColor();
        return fill != null && Color.alpha(fill.getDefaultColor()) == 0;
    }

    private static final class Unpressed extends DrawableWrapper {
        Unpressed(Drawable inner) {
            super(inner);
        }

        @Override
        protected boolean onStateChange(int[] state) {
            int kept = 0;
            for (int one : state) if (one != android.R.attr.state_pressed) kept++;
            int[] without = new int[kept];
            int at = 0;
            for (int one : state) if (one != android.R.attr.state_pressed) without[at++] = one;
            return super.onStateChange(without);
        }
    }

    private static int tappable(View view) {
        if (!(view instanceof ViewGroup)) return 0;
        ViewGroup group = (ViewGroup) view;
        int found = 0;
        for (int i = 0, n = group.getChildCount(); i < n; i++) {
            View child = group.getChildAt(i);
            if (child.isClickable()) found++;
            found += tappable(child);
        }
        return found;
    }

    private static View pressedIn(View view) {
        if (!(view instanceof ViewGroup)) return null;
        ViewGroup group = (ViewGroup) view;
        for (int i = 0, n = group.getChildCount(); i < n; i++) {
            View child = group.getChildAt(i);
            if (child.isPressed()) return child;
            View deeper = pressedIn(child);
            if (deeper != null) return deeper;
        }
        return null;
    }

    @Override
    public void setHotspot(float x, float y) {
        if (isBar || pressMode == PRESS_NONE) return;
        glowX = x;
        glowY = y;
        if (press > 0.002f) invalidateSelf();
    }

    // --- The bar's drop ----------------------------------------------------

    private ViewGroup menu() {
        if (!(host instanceof ViewGroup)) return null;
        ViewGroup bar = (ViewGroup) host;
        for (int i = 0, n = bar.getChildCount(); i < n; i++) {
            View child = bar.getChildAt(i);
            if (child instanceof ViewGroup && ((ViewGroup) child).getChildCount() > barIndex) {
                return (ViewGroup) child;
            }
        }
        return null;
    }

    /** Where Material draws a tab's indicator, in the bar's coordinates. */
    private void indicatorOf(View item, RectF out) {
        if (indicatorId == 0) {
            indicatorId = host.getResources().getIdentifier(
                    "navigation_bar_item_active_indicator_view", "id", host.getContext().getPackageName());
            if (indicatorId == 0) indicatorId = -1;
        }
        View found = indicatorId > 0 ? item.findViewById(indicatorId) : null;
        if (found != null && found.getWidth() > 0) {
            found.getDrawingRect(spot);
            ((ViewGroup) host).offsetDescendantRectToMyCoords(found, spot);
        } else {
            item.getDrawingRect(spot);
            ((ViewGroup) host).offsetDescendantRectToMyCoords(item, spot);
            float d = density(), cx = spot.exactCenterX();
            spot.set(Math.round(cx - 32f * d), spot.top + Math.round(12f * d),
                    Math.round(cx + 32f * d), spot.top + Math.round(44f * d));
        }
        out.set(spot);
    }

    private float centreOf(ViewGroup menu, int index) {
        indicatorOf(menu.getChildAt(index), dropEdge);
        return dropEdge.centerX();
    }

    private int itemAt(ViewGroup menu, float x) {
        int best = -1;
        float nearest = Float.MAX_VALUE;
        for (int i = 0, n = menu.getChildCount(); i < n; i++) {
            float away = Math.abs(centreOf(menu, i) - x);
            if (away < nearest) {
                nearest = away;
                best = i;
            }
        }
        return best;
    }

    private void hookItems() {
        final ViewGroup menu = menu();
        if (menu == null) return;
        for (int i = 0, n = menu.getChildCount(); i < n; i++) {
            final int index = i;
            menu.getChildAt(i).setOnTouchListener((v, e) -> {
                onBar(menu, index, e);
                return false;
            });
        }
    }

    /** A finger on the bar lifts the drop and takes it to the tab held, or
     *  along the bar as it is dragged; let go over another tab, that tab. */
    private void onBar(ViewGroup menu, int index, MotionEvent e) {
        int[] at = new int[2];
        host.getLocationOnScreen(at);
        float x = e.getRawX() - at[0];
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                touchX = x;
                fingerX = x;
                dragging = false;
                heldItem = index;
                liftTarget = 1f;
                break;
            case MotionEvent.ACTION_MOVE:
                fingerX = x;
                if (!dragging && Math.abs(x - touchX)
                        > ViewConfiguration.get(host.getContext()).getScaledTouchSlop()) {
                    dragging = true;
                    // Held still, a tab says its name; dragged, it is the drop
                    // that moves -- no tooltip over the bar.
                    if (index < menu.getChildCount()) menu.getChildAt(index).cancelLongPress();
                }
                break;
            case MotionEvent.ACTION_UP: {
                boolean dragged = dragging;
                int under = itemAt(menu, x);
                dragging = false;
                heldItem = -1;
                liftTarget = 0f;
                // The next screen's bar starts its drop where this one is.
                if (host.getWidth() > 0 && dropX >= 0f) {
                    lastBarX = dropX / host.getWidth();
                    barSerial++;
                    seenSerial = barSerial;
                }
                if (dragged && under >= 0 && under != index
                        && host instanceof com.google.android.material.navigation.NavigationBarView) {
                    com.google.android.material.navigation.NavigationBarView nav =
                            (com.google.android.material.navigation.NavigationBarView) host;
                    nav.setSelectedItemId(nav.getMenu().getItem(under).getItemId());
                }
                break;
            }
            case MotionEvent.ACTION_CANCEL:
                dragging = false;
                heldItem = -1;
                liftTarget = 0f;
                break;
            default:
                return;
        }
        kick();
    }

    private void drawDrop(Canvas canvas, Rect b) {
        ViewGroup menu = menu();
        if (menu == null || barIndex < 0 || barIndex >= menu.getChildCount() || b.width() <= 0) return;
        indicatorOf(menu.getChildAt(barIndex), dropAt);
        float target;
        if (dragging) {
            float first = centreOf(menu, 0), last = centreOf(menu, menu.getChildCount() - 1);
            target = Math.max(Math.min(first, last), Math.min(Math.max(first, last), fingerX));
        } else if (heldItem >= 0 && heldItem < menu.getChildCount()) {
            target = centreOf(menu, heldItem);
        } else {
            target = dropAt.centerX();
        }
        if (dropX < 0f) {
            boolean follow = barSerial > 0 && lastBarX >= 0f;
            dropX = follow ? lastBarX * b.width() : target;
            dropV = 0f;
            seenSerial = barSerial;
        } else if (seenSerial != barSerial) {
            // Another tab's bar moved the drop since this one was last seen.
            if (lastBarX >= 0f) {
                dropX = lastBarX * b.width();
                dropV = 0f;
            }
            seenSerial = barSerial;
        }
        dropTarget = target;
        if (!running && (!atRest(dropX, 0f, dropTarget, REST_PX) || !atRest(lift, 0f, liftTarget, 1f))) {
            kick();
        }
        float moving = Math.min(1f, Math.abs(dropV) / (DROP_SPEED_DP * density()));
        float grow = 1f + (DROP_LIFT - 1f) * Math.max(0f, lift);
        float w = dropAt.width() * grow * (1f + DROP_STRETCH * moving);
        float h = dropAt.height() * grow * (1f - DROP_SQUASH * moving);
        float cy = dropAt.centerY();
        drop.set(dropX - w / 2f, cy - h / 2f, dropX + w / 2f, cy + h / 2f);
        float rr = h / 2f;
        float strength = Color.alpha(dropColour) / 255f * (1f - DROP_GLASS * clamp01(lift)) * appear;
        dropFill.setColor(withAlpha(dropColour, strength));
        canvas.drawRoundRect(drop, rr, rr, dropFill);
        if (rimWidth > 0f) {
            float inset = rimWidth / 2f;
            dropEdge.set(drop.left + inset, drop.top + inset, drop.right - inset, drop.bottom - inset);
            float white = DROP_RIM * (0.6f + 0.4f * clamp01(lift)) * appear;
            int[] colours = new int[RIM_LIGHT.length];
            for (int i = 0; i < colours.length; i++) colours[i] = withAlpha(Color.WHITE, white * RIM_LIGHT[i]);
            dropLight.setShader(new LinearGradient(drop.left, drop.top, drop.right, drop.bottom,
                    colours, RIM_AT, Shader.TileMode.CLAMP));
            canvas.drawRoundRect(dropEdge, Math.max(0f, rr - inset), Math.max(0f, rr - inset), dropLight);
        }
    }

    private void drawGlow(Canvas canvas, float r) {
        float reach = GLOW_REACH_DP * density();
        if (glowShader == null || glowReach != reach) {
            glowReach = reach;
            glowShader = new RadialGradient(0f, 0f, reach, Color.WHITE, withAlpha(Color.WHITE, 0f),
                    Shader.TileMode.CLAMP);
            glow.setShader(glowShader);
        }
        glowAt.setTranslate(glowX, glowY);
        glowShader.setLocalMatrix(glowAt);
        glow.setAlpha(Math.round(255f * GLOW_ALPHA * clamp01(press) * appear));
        canvas.drawRoundRect(box, r, r, glow);
    }

    private float corner(float w, float h) {
        return Math.max(0f, Math.min(radius, Math.min(w, h) / 2f));
    }

    /** glass_rules.bezel_width. */
    private float bezelFor(float w, float h) {
        if (depth <= 0f || bezel <= 0f) return 0f;
        float r = corner(w, h);
        return Math.max(0f, Math.min(Math.min(bezel, Math.max(r, bezel * 0.5f)),
                Math.min(w, h) / 2f));
    }

    /** glass_rules.Glass.margin. */
    private int margin() {
        return (int) Math.ceil(depth + 2f * sigma) + 1;
    }

    @Override
    protected void onBoundsChange(Rect bounds) {
        float w = bounds.width(), h = bounds.height();
        gloss.setShader(sheen > 0f ? new LinearGradient(0f, bounds.top, 0f,
                bounds.top + Math.max(1f, h * SHEEN_REACH),
                withAlpha(Color.WHITE, sheen), withAlpha(Color.WHITE, 0f), Shader.TileMode.CLAMP) : null);
        if (rim > 0f) {
            int[] colours = new int[RIM_LIGHT.length];
            for (int i = 0; i < colours.length; i++) colours[i] = withAlpha(Color.WHITE, rim * RIM_LIGHT[i]);
            light.setShader(new LinearGradient(bounds.left, bounds.top, bounds.right, bounds.bottom,
                    colours, RIM_AT, Shader.TileMode.CLAMP));
        } else {
            light.setShader(null);
        }
    }

    @Override
    public void draw(Canvas canvas) {
        Rect b = getBounds();
        if (b.isEmpty()) return;
        boolean seen = false;
        if (Build.VERSION.SDK_INT >= 31 && canvas.isHardwareAccelerated()) {
            if (backdrop == null) backdrop = new Backdrop(this);
            // Drawn into another glass's backdrop, this view's background is
            // recorded again -- into the very node the screen shows it with.
            // It draws what it recorded last, then, not its fallback: the
            // fallback stayed on screen, an opaque card above a glass one.
            seen = recording == 0 ? ((Backdrop) backdrop).draw(canvas, b)
                    : ((Backdrop) backdrop).replay(canvas, b);
        }
        box.set(b);
        float r = corner(b.width(), b.height());
        int colour = seen ? tint : fallbackTint;
        if (Color.alpha(colour) > 0) {
            fill.setColor(withAlpha(colour, Color.alpha(colour) / 255f * appear));
            canvas.drawRoundRect(box, r, r, fill);
        }
        if (gloss.getShader() != null) {
            gloss.setAlpha(Math.round(255f * appear));
            canvas.drawRoundRect(box, r, r, gloss);
        }
        if (isBar) drawDrop(canvas, b);
        if (!isBar && pressMode != PRESS_NONE && press > 0.002f && glowX >= 0f) drawGlow(canvas, r);
        if (light.getShader() != null) {
            float inset = rimWidth / 2f;
            inner.set(box.left + inset, box.top + inset, box.right - inset, box.bottom - inset);
            light.setAlpha(Math.round(255f * appear));
            canvas.drawRoundRect(inner, Math.max(0f, r - inset), Math.max(0f, r - inset), light);
            float boost = isBar ? 0f : RIM_BOOST * clamp01(press) * appear;
            if (boost > 0.004f) {
                light.setAlpha(Math.round(255f * Math.min(1f, boost)));
                canvas.drawRoundRect(inner, Math.max(0f, r - inset), Math.max(0f, r - inset), light);
            }
            light.setAlpha(255);
        }
        if (borderWidth > 0f && Color.alpha(border) > 0) {
            float inset = borderWidth / 2f;
            inner.set(box.left + inset, box.top + inset, box.right - inset, box.bottom - inset);
            canvas.drawRoundRect(inner, Math.max(0f, r - inset), Math.max(0f, r - inset), edge);
        }
    }

    @Override
    public void getOutline(Outline outline) {
        Rect b = getBounds();
        outline.setRoundRect(b, corner(b.width(), b.height()));
    }

    @Override public void setAlpha(int alpha) {}
    @Override public void setColorFilter(ColorFilter filter) {}
    @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }

    /** Android 12 and later: what is behind, in a node of its own. */
    @RequiresApi(31)
    private static final class Backdrop {
        private final ApkpyGlass glass;
        private final RenderNode node = new RenderNode("ApkpyGlass");
        private final ArrayList<View> path = new ArrayList<>();
        private RenderEffect effect;
        private boolean effectMade;
        private final int[] madeFor = new int[6];
        private float madeAppear = -1f;

        Backdrop(ApkpyGlass glass) {
            this.glass = glass;
        }

        boolean draw(Canvas canvas, Rect b) {
            View host = glass.host;
            View root = host.getRootView();
            if (root == null || root == host || !host.isAttachedToWindow()) return false;
            path.clear();
            for (View v = host; ; ) {
                path.add(0, v);
                if (v == root) break;
                ViewParent parent = v.getParent();
                if (!(parent instanceof View)) return false;
                v = (View) parent;
            }
            float fx = 0f, fy = 0f;
            for (int i = path.size() - 1; i > 0; i--) {
                View v = path.get(i);
                View parent = path.get(i - 1);
                fx += v.getLeft() + v.getTranslationX() - parent.getScrollX();
                fy += v.getTop() + v.getTranslationY() - parent.getScrollY();
            }
            int x = Math.round(fx), y = Math.round(fy);
            int w = b.width(), h = b.height(), m = glass.margin();
            // What is behind, a margin wider than the view -- but never past
            // the window: there is nothing out there, and the blur and the
            // edge would bring that nothing in. The edge of the node is
            // clamped instead (TileMode.CLAMP, and the shader's own clamp).
            int left = Math.max(0, x - m), top = Math.max(0, y - m);
            int right = Math.min(root.getWidth(), x + w + m);
            int bottom = Math.min(root.getHeight(), y + h + m);
            if (right <= left || bottom <= top) return false;
            node.setPosition(0, 0, right - left, bottom - top);
            RecordingCanvas behind = node.beginRecording(right - left, bottom - top);
            recording++;
            try {
                behind.translate(-left, -top);
                drawAlong(behind, 0);
            } finally {
                recording--;
                node.endRecording();
            }
            int ox = x - left, oy = y - top;
            if (!effectMade || madeFor[0] != w || madeFor[1] != h || madeFor[2] != ox
                    || madeFor[3] != oy || madeFor[4] != right - left || madeFor[5] != bottom - top
                    || madeAppear != glass.appear) {
                effect = effect(w, h, ox, oy, right - left, bottom - top, glass.appear);
                effectMade = true;
                madeAppear = glass.appear;
                madeFor[0] = w;
                madeFor[1] = h;
                madeFor[2] = ox;
                madeFor[3] = oy;
                madeFor[4] = right - left;
                madeFor[5] = bottom - top;
            }
            node.setRenderEffect(effect);
            canvas.save();
            canvas.clipRect(b);
            canvas.translate(b.left - ox, b.top - oy);
            canvas.drawRenderNode(node);
            canvas.restore();
            return true;
        }

        /** What was recorded last, where it was: for a draw inside another
         *  glass's recording. */
        boolean replay(Canvas canvas, Rect b) {
            if (!effectMade || !node.hasDisplayList()) return false;
            canvas.save();
            canvas.clipRect(b);
            canvas.translate(b.left - madeFor[2], b.top - madeFor[3]);
            canvas.drawRenderNode(node);
            canvas.restore();
            return true;
        }

        /** Everything drawn before the glass: each view on the way down
         *  draws its background and the children before the next one. */
        private void drawAlong(Canvas canvas, int index) {
            if (index >= path.size() - 1) return;
            View view = path.get(index);
            if (view.getBackground() != null) view.getBackground().draw(canvas);
            if (!(view instanceof ViewGroup)) return;
            ViewGroup group = (ViewGroup) view;
            View next = path.get(index + 1);
            int outer = canvas.save();
            canvas.translate(-group.getScrollX(), -group.getScrollY());
            for (int i = 0, n = group.getChildCount(); i < n; i++) {
                View child = group.getChildAt(i);
                boolean onPath = child == next;
                if (!onPath && (child.getVisibility() != View.VISIBLE || child.getAlpha() <= 0f)) continue;
                int save = canvas.save();
                canvas.translate(child.getLeft() + child.getTranslationX(),
                        child.getTop() + child.getTranslationY());
                if (onPath) {
                    drawAlong(canvas, index + 1);
                    canvas.restoreToCount(save);
                    break;
                }
                // As the screen draws it: inside its own bounds (a scroll's
                // content stops at the scroll's edge), scrolled.
                if (group.getClipChildren()) canvas.clipRect(0, 0, child.getWidth(), child.getHeight());
                canvas.translate(-child.getScrollX(), -child.getScrollY());
                child.draw(canvas);
                canvas.restoreToCount(save);
            }
            canvas.restoreToCount(outer);
        }

        /** The edge bent first, then blurred and saturated (glass_rules'
         *  order). The bend has to come first: a blur grows the picture it
         *  hands on, and a shader after it saw coordinates shifted by that
         *  growth -- the bent ring slid down and right, half of it inside the
         *  box, showing what lay a hundred pixels lower. ``amount`` is how
         *  far in the glass has come after show() (1 when it is all there). */
        private RenderEffect effect(int w, int h, int ox, int oy, int nodeW, int nodeH, float amount) {
            RenderEffect made = null;
            if (Build.VERSION.SDK_INT >= 33) {
                made = Lens.effect(w, h, ox, oy, nodeW, nodeH, glass.corner(w, h),
                        glass.bezelFor(w, h), glass.depth * amount, glass.dispersion);
            }
            float sigma = glass.sigma * amount;
            float blur = sigma <= 0.5f ? 0f : (sigma - 0.5f) / 0.57735f;
            if (blur > 0f) {
                made = made == null
                        ? RenderEffect.createBlurEffect(blur, blur, Shader.TileMode.CLAMP)
                        : RenderEffect.createBlurEffect(blur, blur, made, Shader.TileMode.CLAMP);
            }
            float saturate = 1f + (glass.saturate - 1f) * amount;
            if (Math.abs(saturate - 1f) > 0.001f) {
                ColorMatrix matrix = new ColorMatrix();
                matrix.setSaturation(saturate);
                ColorMatrixColorFilter filter = new ColorMatrixColorFilter(matrix);
                made = made == null ? RenderEffect.createColorFilterEffect(filter)
                        : RenderEffect.createColorFilterEffect(filter, made);
            }
            return made;
        }
    }

    /** Android 13 and later: the edge bent by a shader (glass_rules.offset). */
    @RequiresApi(33)
    private static final class Lens {
        static RenderEffect effect(int w, int h, int ox, int oy, int nodeW, int nodeH,
                                   float radius, float bezel, float depth, float dispersion) {
            if (bezel <= 0f || depth <= 0f) return null;
            RuntimeShader shader = new RuntimeShader(LENS);
            shader.setFloatUniform("size", w, h);
            shader.setFloatUniform("origin", ox, oy);
            shader.setFloatUniform("bounds", nodeW, nodeH);
            shader.setFloatUniform("radius", radius);
            shader.setFloatUniform("bezel", bezel);
            shader.setFloatUniform("depth", depth);
            shader.setFloatUniform("dispersion", dispersion);
            return RenderEffect.createRuntimeShaderEffect(shader, "content");
        }
    }
}
'''


def _java_string(text):
    lines = text.strip("\n").split("\n")
    return "\n            ".join(
        ('"%s\\n"' % line.replace("\\", "\\\\").replace('"', '\\"')) + (" +" if i < len(lines) - 1 else "")
        for i, line in enumerate(lines))


def java_source(package, preset=None):
    """ApkpyGlass for ``package``; ``preset`` is the theme's motion."""
    from ... import easing
    spring = rules.spring_constants(preset) or (0.0, 0.0)
    curve = easing.spec(rules.APPEAR_CURVE)[1][:4]
    numbers = {
        "__SPRING_K__": spring[0], "__SPRING_C__": spring[1], "__STEP_S__": rules._STEP_S,
        "__PRESS_GROW_DP__": rules.PRESS_GROW_DP, "__PRESS_GROW_MAX__": rules.PRESS_GROW_MAX,
        "__GLOW_ALPHA__": rules.GLOW_ALPHA, "__GLOW_REACH_DP__": rules.GLOW_REACH_DP,
        "__RIM_BOOST__": rules.RIM_BOOST, "__DROP_LIFT__": rules.DROP_LIFT,
        "__DROP_GLASS__": rules.DROP_GLASS, "__DROP_STRETCH__": rules.DROP_STRETCH,
        "__DROP_SQUASH__": rules.DROP_SQUASH, "__DROP_SPEED_DP__": rules.DROP_SPEED_DP,
        "__DROP_RIM__": rules.DROP_RIM,
    }
    text = _JAVA
    for name, value in numbers.items():
        text = text.replace(name, "%r" % round(float(value), 6))
    text = (text.replace("__APPEAR_MS__", str(int(rules.appear_ms(preset))))
            .replace("__APPEAR_CURVE__", ", ".join("%rf" % float(v) for v in curve)))
    return (text.replace("__PACKAGE__", package)
            .replace("__RIM_DP__", repr(float(rules.RIM_WIDTH)))
            .replace("__SHEEN_REACH__", repr(float(rules.SHEEN_REACH)))
            .replace("__RIM_AT__", ", ".join("%sf" % repr(float(a)) for a, _ in rules.RIM_STOPS))
            .replace("__RIM_LIGHT__", ", ".join("%sf" % repr(float(v)) for _, v in rules.RIM_STOPS))
            .replace("__LENS__", _java_string(_LENS)))
