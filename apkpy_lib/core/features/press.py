"""press: scale and haptic: tick, on the phone.

    send {
        press: scale;
        haptic: tick;
    }

``press: scale`` is a StateListAnimator: the button shrinks a little while it
is held, in the theme's press moment, as the Previewer draws it. It is one
resource for the whole app. ``haptic: tick`` is the light tick Android gives a
clock's hand, when a finger lands on something that can be tapped; the phone's
own "touch feedback" setting decides whether it is felt.
"""

from ... import motion, state_rules

ANIMATOR = "apkpy_press_scale"
ANIMATOR_FILE = "res/animator/%s.xml" % ANIMATOR


def scale_attr(style, indent):
    """The layout attribute of a button with ``press: scale``, or ''."""
    if motion.normalise_press(style.get("press")) != "scale":
        return ""
    return '\n%s    android:stateListAnimator="@animator/%s"' % (indent, ANIMATOR)


def _animators(scale, ms):
    return "\n".join(
        '            <objectAnimator android:propertyName="%s" android:duration="%d"\n'
        '                android:valueTo="%s" android:valueType="floatType"\n'
        '                android:interpolator="%s" />' % (
            name, ms, scale, motion.android_interpolator())
        for name in ("scaleX", "scaleY"))


def animator_xml(preset=None):
    ms = motion.duration("press", preset)
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<selector xmlns:android="http://schemas.android.com/apk/res/android">',
        '    <item android:state_pressed="true" android:state_enabled="true">',
        '        <set>',
        _animators(state_rules.PRESS_SCALE, ms),
        '        </set>',
        '    </item>',
        '    <item>',
        '        <set>',
        _animators(1.0, ms),
        '        </set>',
        '    </item>',
        '</selector>',
        '',
    ])


def ticks(comp, style):
    return motion.normalise_haptic(style.get("haptic")) == "tick"


def ripple_method():
    """_apkpyRipple: Material's state layer on a container that answers a tap,
    as a ripple over it, inside its corners. Android 6 and later: before that
    a plain View has no foreground. A foreground of its own stays."""
    return [
        "",
        "    private void _apkpyRipple(View box, int colour, float tl, float tr, float br, float bl) {",
        "        if (box == null || android.os.Build.VERSION.SDK_INT < 23 || box.getForeground() != null) return;",
        "        float d = getResources().getDisplayMetrics().density;",
        "        float[] radii = {tl * d, tl * d, tr * d, tr * d, br * d, br * d, bl * d, bl * d};",
        "        android.graphics.drawable.ShapeDrawable mask = new android.graphics.drawable.ShapeDrawable(",
        "                new android.graphics.drawable.shapes.RoundRectShape(radii, null, null));",
        "        mask.getPaint().setColor(0xFFFFFFFF);",
        "        box.setForeground(new android.graphics.drawable.RippleDrawable(",
        "                android.content.res.ColorStateList.valueOf(colour), null, mask));",
        "    }",
    ]


def tick_method():
    """_apkpyTick: on the finger landing, only on what can be tapped now."""
    return [
        "",
        "    private void _apkpyTick(int id) {",
        "        View view = findViewById(id);",
        "        if (view == null) return;",
        "        view.setOnTouchListener((touched, event) -> {",
        "            if (event.getActionMasked() == android.view.MotionEvent.ACTION_DOWN",
        "                    && touched.isEnabled() && touched.isClickable()) {",
        "                touched.performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);",
        "            }",
        "            return false;",
        "        });",
        "    }",
    ]
