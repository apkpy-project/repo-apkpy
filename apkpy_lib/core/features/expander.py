"""expander() on the phone.

The expander is a container holding two children: ``ApkpyExpander`` (the head,
a view of its own with an id, so Android keeps open or closed across a
rotation) and an ordinary container, the body, which is what ``parent=`` the
expander reaches. Everything done for a container still holds for both.
"""

import ast

from ... import expander_rules as rules
from . import sheet as sheet_feature


def head_var(py_var):
    return '%s__head' % py_var if py_var else None


def parse(reader, call, comp, py_var):
    line = getattr(call, 'lineno', 0) or 0
    if getattr(reader, '_row_context', False):
        rules.refuse('An expander cannot go inside a row of a list.',
                     'expander(..., parent=<row>)', line)
    title = reader._first_arg(call, 'title')
    if not isinstance(title, str) or not title:
        rules.refuse('expander() needs its title written out, as text.',
                     'expander(%r)' % (title,), line)
    node = reader._kw_node(call.keywords, 'expanded')
    if node is not None and not (isinstance(node, ast.Constant)
                                 and isinstance(node.value, bool)):
        rules.refuse('expanded= is True or False, written out: the phone lays the '
                     'screen out before any of your code runs.', 'expanded=...', line,
                     ['expander("Shipping", screen=home, expanded=True)'])
    comp['id'] = reader._kw(call.keywords, 'id')
    comp['command'] = None
    comp['_expander'] = True
    head = {'comp_type': 'expander_head', 'screen_id': None, '_py_var': head_var(py_var),
            'children': [], '_title': title,
            '_open': bool(node.value) if node is not None else False}
    body = {'comp_type': 'container', 'screen_id': None, '_py_var': None, 'children': [],
            'id': rules.body_id(comp['id']), 'command': None}
    comp['children'] = [head, body]
    comp['_expander_body'] = body


def is_call(reader, func):
    """`faq.expand()`, `faq.collapse()` or `faq.toggle()` on an expander."""
    if not (isinstance(func, ast.Attribute) and func.attr in rules.METHODS
            and isinstance(func.value, ast.Name)):
        return False
    name = func.value.id
    made = getattr(reader, 'component_vars', {}).get(name)
    if made is not None:
        return bool(made.get('_expander'))
    return name in getattr(reader, 'expander_names_ahead', ())


def parse_call(reader, call, func):
    if call.args or call.keywords:
        rules.refuse('%s.%s() takes nothing.' % (func.value.id, func.attr),
                     '%s.%s(...)' % (func.value.id, func.attr),
                     getattr(call, 'lineno', 0) or 0, ['%s.toggle()' % func.value.id])
    return {'type': 'comp_expander', 'py_var': func.value.id, 'action': func.attr,
            'line': getattr(call, 'lineno', 0) or 0}


def emit(owner, lines, indent, command):
    jv = owner._get_jv_from_py_var(head_var(command['py_var']))
    if not jv:
        rules.refuse('%s is on another screen: an expander opens from its own screen.'
                     % command['py_var'],
                     '%s.%s()' % (command['py_var'], command['action']), command.get('line', 0),
                     ['expander("Shipping", screen=home, expanded=True)'])
    lines.append(f"{indent}((ApkpyExpander) findViewById(R.id.{jv})).{command['action']}();")


def layout_xml(number, indent, package):
    return [
        f'{indent}<{package}.ApkpyExpander',
        f'{indent}    android:id="@+id/exp{number}"',
        f'{indent}    android:layout_width="match_parent"',
        f'{indent}    android:layout_height="wrap_content" />',
        '',
    ]


def java_setup(comp, indent, title_color, preset):
    """After the body has its name. `title_color` is a Java int expression."""
    head, body = comp['children'][0], comp['_expander_body']
    return [
        f"{indent}((ApkpyExpander) findViewById(R.id.{head['_java_var']})).setup("
        f"findViewById(R.id.{body['_java_var']}), {sheet_feature._text_java(head['_title'])}, "
        f"{'true' if head['_open'] else 'false'}, {rules.time_ms(preset)}L, {title_color});"
    ]


# The title is medium: the system's, or the app's own typeface at 500.
_SYSTEM_MEDIUM = 'Typeface.create("sans-serif-medium", Typeface.NORMAL)'
_APP_MEDIUM = ('android.os.Build.VERSION.SDK_INT >= 28 ? '
               'Typeface.create(label.getTypeface(), 500, false) : label.getTypeface()')


def java_source(package, app_font=False):
    return (JAVA.replace('__PACKAGE__', package)
            .replace('__FACE__', _APP_MEDIUM if app_font else _SYSTEM_MEDIUM)
            .replace('__HEAD__', str(rules.HEAD_HEIGHT))
            .replace('__PADDING__', str(rules.HEAD_PADDING))
            .replace('__TITLE__', str(rules.TITLE_SIZE))
            .replace('__CHEVRON__', str(rules.CHEVRON))
            .replace('__STROKE__', '%gf' % rules.CHEVRON_WIDTH)
            .replace('__ANGLE__', '%gf' % rules.OPEN_ANGLE)
            .replace('__OPEN__', rules.OPEN_CURVE)
            .replace('__CLOSE__', rules.CLOSE_CURVE)
            .replace('__POINTS__', ', '.join('%gf' % value for point in rules.CHEVRON_POINTS
                                             for value in point)))


JAVA = r'''package __PACKAGE__;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Parcelable;
import android.util.AttributeSet;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.core.view.AccessibilityDelegateCompat;
import androidx.core.view.ViewCompat;
import androidx.core.view.accessibility.AccessibilityNodeInfoCompat;

/** The head of an expander(); the numbers are expander_rules.py's. */
public final class ApkpyExpander extends LinearLayout {

    private final TextView label;
    private final Chevron chevron;
    private View body;
    private long ms;
    private boolean open;
    private ValueAnimator running;

    public ApkpyExpander(Context context, AttributeSet attrs) {
        super(context, attrs);
        setOrientation(HORIZONTAL);
        setGravity(Gravity.CENTER_VERTICAL);
        setMinimumHeight(dp(__HEAD__));
        setPadding(dp(__PADDING__), 0, dp(__PADDING__), 0);
        setClickable(true);
        setFocusable(true);
        TypedValue ripple = new TypedValue();
        if (context.getTheme().resolveAttribute(android.R.attr.selectableItemBackground, ripple, true)) {
            setBackgroundResource(ripple.resourceId);
        }
        label = new TextView(context);
        label.setTextSize(TypedValue.COMPLEX_UNIT_SP, __TITLE__);
        label.setTypeface(__FACE__);
        addView(label, new LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        chevron = new Chevron(context);
        LayoutParams side = new LayoutParams(dp(__CHEVRON__), dp(__CHEVRON__));
        side.leftMargin = dp(8);
        addView(chevron, side);
        setOnClickListener(v -> toggle());
        ViewCompat.setAccessibilityDelegate(this, new AccessibilityDelegateCompat() {
            @Override public void onInitializeAccessibilityNodeInfo(View host,
                    AccessibilityNodeInfoCompat info) {
                super.onInitializeAccessibilityNodeInfo(host, info);
                info.setClassName(Button.class.getName());
                info.setStateDescription(open ? "Expanded" : "Collapsed");
                info.addAction(open ? AccessibilityNodeInfoCompat.AccessibilityActionCompat.ACTION_COLLAPSE
                        : AccessibilityNodeInfoCompat.AccessibilityActionCompat.ACTION_EXPAND);
            }

            @Override public boolean performAccessibilityAction(View host, int action, Bundle args) {
                if (action == AccessibilityNodeInfoCompat.ACTION_EXPAND) { expand(); return true; }
                if (action == AccessibilityNodeInfoCompat.ACTION_COLLAPSE) { collapse(); return true; }
                return super.performAccessibilityAction(host, action, args);
            }
        });
    }

    public void setup(View body, String title, boolean open, long ms, int color) {
        this.body = body;
        this.open = open;
        this.ms = ms;
        label.setText(title);
        label.setTextColor(color);
        chevron.paint.setColor(color);
        land();
    }

    public void expand() { move(true); }

    public void collapse() { move(false); }

    public void toggle() { move(!open); }

    private void move(final boolean opening) {
        if (opening == open || body == null) return;
        open = opening;
        if (running != null) {
            ValueAnimator stopped = running;
            running = null;
            stopped.cancel();
        }
        if (ms <= 0 || !isLaidOut()) {
            land();
            return;
        }
        final int from = body.getVisibility() == VISIBLE ? body.getHeight() : 0;
        final float fromAngle = chevron.getRotation();
        final float toAngle = opening ? __ANGLE__ : 0f;
        body.setVisibility(VISIBLE);
        final ViewGroup.LayoutParams params = body.getLayoutParams();
        if (from == 0) {
            params.height = 1;
            body.setLayoutParams(params);
        }
        final int to = opening ? fullHeight() : 0;
        final ValueAnimator animator = ValueAnimator.ofFloat(0f, 1f);
        animator.setDuration(ms);
        animator.setInterpolator(ApkpyEase.named(opening ? "__OPEN__" : "__CLOSE__"));
        animator.addUpdateListener(update -> {
            float progress = (float) update.getAnimatedValue();
            params.height = Math.max(1, Math.round(from + (to - from) * progress));
            body.setLayoutParams(params);
            chevron.setRotation(fromAngle + (toAngle - fromAngle) * progress);
        });
        animator.addListener(new AnimatorListenerAdapter() {
            @Override public void onAnimationEnd(Animator animation) {
                if (running == animator) land();
            }
        });
        running = animator;
        animator.start();
    }

    private int fullHeight() {
        View box = (View) body.getParent();
        int width = box.getWidth() - box.getPaddingLeft() - box.getPaddingRight();
        ViewGroup.LayoutParams params = body.getLayoutParams();
        if (params instanceof MarginLayoutParams) {
            width -= ((MarginLayoutParams) params).leftMargin + ((MarginLayoutParams) params).rightMargin;
        }
        body.measure(MeasureSpec.makeMeasureSpec(Math.max(0, width), MeasureSpec.EXACTLY),
                MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        return body.getMeasuredHeight();
    }

    private void land() {
        running = null;
        chevron.setRotation(open ? __ANGLE__ : 0f);
        if (body == null) return;
        ViewGroup.LayoutParams params = body.getLayoutParams();
        params.height = ViewGroup.LayoutParams.WRAP_CONTENT;
        body.setLayoutParams(params);
        body.setVisibility(open ? VISIBLE : GONE);
    }

    @Override protected Parcelable onSaveInstanceState() {
        Bundle state = new Bundle();
        state.putParcelable("view", super.onSaveInstanceState());
        state.putBoolean("open", open);
        return state;
    }

    @Override protected void onRestoreInstanceState(Parcelable saved) {
        if (!(saved instanceof Bundle)) {
            super.onRestoreInstanceState(saved);
            return;
        }
        Bundle state = (Bundle) saved;
        state.setClassLoader(getClass().getClassLoader());
        super.onRestoreInstanceState(state.getParcelable("view"));
        open = state.getBoolean("open");
        land();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private static final class Chevron extends View {
        private static final float[] POINTS = {__POINTS__};
        final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path path = new Path();

        Chevron(Context context) {
            super(context);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeJoin(Paint.Join.ROUND);
            paint.setStrokeWidth(__STROKE__ * context.getResources().getDisplayMetrics().density);
        }

        @Override protected void onDraw(Canvas canvas) {
            float unit = getWidth() / (float) __CHEVRON__;
            path.reset();
            path.moveTo(POINTS[0] * unit, POINTS[1] * unit);
            path.lineTo(POINTS[2] * unit, POINTS[3] * unit);
            path.lineTo(POINTS[4] * unit, POINTS[5] * unit);
            canvas.drawPath(path, paint);
        }
    }
}
'''
