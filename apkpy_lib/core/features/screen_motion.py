"""One screen replacing another, on the phone.

Each kind becomes four res/anim files: the screen arriving and the one it
covers, and the same two when it closes. The Intent carries them to the screen
that opens, because since Android 14 the transition is asked for by the screen
on top: asked for by the one that launched it, it was ignored. That also makes
the system's Back and the predictive gesture play the closing pair.
"""

import ast

from ... import motion, screen_motion_rules as rules
from .. import unsupported

INTERPOLATOR = motion.android_interpolator()


def written(node, line=0):
    """transition= as written: None when it was not, for the theme's to apply."""
    if node is None or (isinstance(node, ast.Constant) and node.value is None):
        return None
    if not isinstance(node, ast.Constant):
        rules.refuse("transition= has to be written out: the phone's animations are "
                     "files made when the app is built.",
                     "transition=%s" % unsupported.describe(node)[:80], line)
    try:
        return motion.normalise_transition(node.value)
    except ValueError:
        rules.refuse("transition=%r is not a way to change screen." % (node.value,),
                     "transition=%r" % (node.value,), line)


def _theme(styles):
    return (styles or {}).get("__theme__", {}) or {}


def kind_of(command, styles):
    """What this navigation plays: its own, or the theme's; nothing with motion off."""
    theme = _theme(styles)
    if motion.is_disabled(theme.get("motion")):
        return "none"
    return motion.screen_kind((command or {}).get("transition"), theme.get("screen_transition"))


def _navigates(commands, found, styles):
    for command in commands or []:
        if not isinstance(command, dict):
            continue
        if command.get("type") == "navigate":
            found.add(kind_of(command, styles))
        for value in command.values():
            if isinstance(value, list):
                _navigates(value, found, styles)


def kinds_used(functions, module_commands, navigations, styles):
    """The transitions this app can play."""
    found = set()
    _navigates(module_commands, found, styles)
    for info in (functions or {}).values():
        _navigates(info.get("cmds") if isinstance(info, dict) else info, found, styles)
    for navigation in navigations or []:
        found.add(kind_of(navigation, styles))
    found.discard("none")
    return found


def hero_written(node, comp_type, line=0):
    if comp_type not in rules.HERO_COMPONENTS:
        rules.refuse_hero("%s() cannot be a hero." % comp_type, "%s(hero=...)" % comp_type, line)
    if not isinstance(node, ast.Constant):
        rules.refuse_hero("hero= has to be written out: the two screens are matched "
                          "when the app is built.",
                          "hero=%s" % unsupported.describe(node)[:80], line)
    return rules.hero_name(node.value, line)


def _heroes_in(comps):
    for comp in comps or ():
        if not isinstance(comp, dict):
            continue
        if comp.get("hero"):
            yield comp["hero"]
        yield from _heroes_in(comp.get("children"))
        if isinstance(comp.get("row"), dict):
            yield from _heroes_in([comp["row"]])


def heroes_by_screen(screen_components, styles):
    """{screen: the hero names another screen has too}. Nothing with motion off."""
    if motion.is_disabled(_theme(styles).get("motion")):
        return {}
    named = {screen: set(_heroes_in(comps)) for screen, comps in (screen_components or {}).items()}
    found = {}
    for screen, names in named.items():
        others = set().union(*[other for key, other in named.items() if key != screen] or [set()])
        if names & others:
            found[screen] = names & others
    return found


def shared(heroes, here, there):
    return sorted(set(heroes.get(here, ())) & set(heroes.get(there, ())))


def name_lines(components, names, indent):
    """A hero outside a list has its name from the start."""
    return [f'{indent}findViewById(R.id.{comp["_java_var"]})'
            f'.setTransitionName("{rules.transition_name(comp["hero"])}");'
            for comp in components
            if comp.get("hero") in names and comp.get("_java_var")]


def start_lines(owner, intent, kind, heroes, styles, indent):
    plain = (f"{indent}startActivity({intent});" if kind == "none"
             else open_call(owner, intent, kind, indent))
    if not heroes:
        return [plain]
    ms = motion.duration("screen", _theme(styles).get("motion"))
    names = ", ".join('"%s"' % rules.transition_name(name) for name in heroes)
    return [f"{indent}if (!ApkpyScreenMotion.hero({owner}.this, {intent}, {ms}, {names})) {{",
            "    " + plain,
            f"{indent}}}"]


def open_call(owner, intent, kind, indent):
    name = "R.anim.apkpy_%s_" % kind
    return (f"{indent}ApkpyScreenMotion.open({owner}.this, {intent}, {name}enter, {name}exit, "
            f"{name}back_enter, {name}back_exit);")


FINISH = '''
    // Before Android 14, the closing animation is asked for right after finish().
    @Override public void finish() {
        super.finish();
        ApkpyScreenMotion.closing(this);
    }
'''


def _number(value):
    text = "%.4f" % value
    return text.rstrip("0").rstrip(".") if "." in text else text


def _stretch(name, start, end, begin, stop, ms):
    offset = int(round(ms * begin))
    length = max(1, int(round(ms * stop)) - offset)
    timing = (f'android:startOffset="{offset}" android:duration="{length}"\n'
              '        android:fillEnabled="true" android:fillBefore="true" android:fillAfter="true"')
    if name == "opacity":
        return f'    <alpha android:fromAlpha="{_number(start)}" android:toAlpha="{_number(end)}"\n        {timing} />'
    if name == "scale":
        return (f'    <scale android:fromXScale="{_number(start)}" android:toXScale="{_number(end)}"\n'
                f'        android:fromYScale="{_number(start)}" android:toYScale="{_number(end)}"\n'
                f'        android:pivotX="50%" android:pivotY="50%"\n        {timing} />')
    axis = "X" if name == "x" else "Y"
    return (f'    <translate android:from{axis}Delta="{_number(start * 100)}%" '
            f'android:to{axis}Delta="{_number(end * 100)}%"\n        {timing} />')


def anim_xml(layer, ms):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<set xmlns:android="http://schemas.android.com/apk/res/android"',
             f'    android:interpolator="{INTERPOLATOR}"',
             '    android:shareInterpolator="true" android:fillAfter="true"',
             # Without it the colour given for the gap is ignored: it was black.
             '    android:showBackdrop="true">']
    if layer:
        lines += [_stretch(*stretch, ms) for stretch in layer]
    else:
        # A screen that stays has to be told so, or it goes at the first frame.
        lines.append(f'    <alpha android:fromAlpha="1" android:toAlpha="1" android:duration="{ms}" />')
    lines.append('</set>')
    return "\n".join(lines) + "\n"


def anim_files(kinds, preset):
    ms = motion.duration("screen", preset)
    files = {}
    for kind in sorted(kinds):
        for part, layer in rules.parts(kind).items():
            files["res/anim/apkpy_%s_%s.xml" % (kind, part)] = anim_xml(layer, ms)
    return files


def java_source(package):
    return JAVA.replace("__PACKAGE__", package)


JAVA = r'''package __PACKAGE__;

import android.app.Activity;
import android.app.ActivityOptions;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.os.Build;
import android.os.SystemClock;
import android.transition.ChangeBounds;
import android.transition.ChangeClipBounds;
import android.transition.ChangeImageTransform;
import android.transition.ChangeTransform;
import android.transition.Fade;
import android.transition.Transition;
import android.transition.TransitionSet;
import android.util.Pair;
import android.util.TypedValue;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.animation.AnimationUtils;
import android.widget.ImageView;

import java.lang.ref.WeakReference;
import java.util.ArrayList;

/**
 * A screen opening and closing with the app's transition. The four animations
 * travel in the Intent: since Android 14 the screen on top asks for them, and
 * then the system's Back and the predictive gesture play them too.
 */
public final class ApkpyScreenMotion {

    private static final String KEY = "apkpy:screenMotion";
    private static final String BELOW = "apkpy:screenBelow";
    private static final String HEROES = "apkpy:heroes";
    private static final String HERO_MS = "apkpy:heroMs";
    /** How long a hero's picture gets to load before the screen opens anyway. */
    private static final long PICTURE_MS = 300;

    private static WeakReference<View> tappedRow;

    private ApkpyScreenMotion() { }

    public static void open(Activity from, Intent next, int enter, int exit,
                            int backEnter, int backExit) {
        int below = background(from);
        next.putExtra(KEY, new int[] {enter, exit, backEnter, backExit});
        next.putExtra(BELOW, below);
        from.startActivity(next);
        if (Build.VERSION.SDK_INT < 34) pending(from, enter, exit, below);
    }

    /** The list row just tapped: its hero is the one that flies. */
    public static void tapped(View row) {
        tappedRow = new WeakReference<>(row);
    }

    /** Open with the heroes in flight; false when none of them is on screen. */
    @SuppressWarnings("unchecked")
    public static boolean hero(Activity from, Intent next, int ms, String... names) {
        View row = tappedRow == null ? null : tappedRow.get();
        tappedRow = null;
        View root = from.getWindow().getDecorView();
        ArrayList<Pair<View, String>> pairs = new ArrayList<>();
        ArrayList<String> flying = new ArrayList<>();
        for (String name : names) {
            View view = row == null ? null : named(row, name, true);
            if (view == null) view = named(root, name, false);
            if (view == null) continue;
            pairs.add(Pair.create(view, name));
            flying.add(name);
        }
        if (pairs.isEmpty()) return false;
        next.putExtra(HEROES, flying.toArray(new String[0]));
        next.putExtra(HERO_MS, ms);
        dress(from, ms);
        from.startActivity(next, ActivityOptions.makeSceneTransitionAnimation(
                from, pairs.toArray(new Pair[0])).toBundle());
        return true;
    }

    /** The view with this name; in a row, the name carries the row's place. */
    private static View named(View view, String name, boolean inRow) {
        String own = view.getTransitionName();
        if (own != null && view.isShown() && view.getWidth() > 0
                && (own.equals(name) || (inRow && own.startsWith(name + ":")))) {
            return view;
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                View found = named(group.getChildAt(i), name, inRow);
                if (found != null) return found;
            }
        }
        return null;
    }

    private static void dress(Activity screen, int ms) {
        Window window = screen.getWindow();
        window.setExitTransition(rest(ms));
        window.setReenterTransition(rest(ms));
        window.setEnterTransition(rest(ms));
        window.setReturnTransition(rest(ms));
        window.setSharedElementEnterTransition(flight(screen, ms));
        window.setSharedElementReturnTransition(flight(screen, ms));
        window.setTransitionBackgroundFadeDuration(ms);
    }

    private static Transition rest(int ms) {
        Fade fade = new Fade();
        fade.setDuration(ms);
        fade.excludeTarget(android.R.id.statusBarBackground, true);
        fade.excludeTarget(android.R.id.navigationBarBackground, true);
        return fade;
    }

    private static Transition flight(Activity screen, int ms) {
        TransitionSet set = new TransitionSet();
        set.setOrdering(TransitionSet.ORDERING_TOGETHER);
        set.addTransition(new ChangeBounds());
        set.addTransition(new ChangeTransform());
        set.addTransition(new ChangeClipBounds());
        set.addTransition(new ChangeImageTransform());
        set.setDuration(ms);
        set.setInterpolator(AnimationUtils.loadInterpolator(screen, android.R.interpolator.fast_out_slow_in));
        return set;
    }

    /** The screen opens when its heroes are laid out, with their pictures in. */
    private static void waitForHeroes(final Activity screen, final String[] names) {
        final View decor = screen.getWindow().getDecorView();
        final long until = SystemClock.uptimeMillis() + PICTURE_MS;
        decor.post(new Runnable() {
            @Override public void run() {
                if (screen.isFinishing() || SystemClock.uptimeMillis() >= until || ready(decor, names)) {
                    screen.startPostponedEnterTransition();
                } else {
                    decor.postDelayed(this, 16);
                }
            }
        });
    }

    private static boolean ready(View decor, String[] names) {
        for (String name : names) {
            View view = named(decor, name, false);
            if (view == null) return false;
            if (view instanceof ImageView && ((ImageView) view).getDrawable() == null) return false;
        }
        return true;
    }

    /** In onCreate of every screen, once its layout is in. */
    public static void arrived(Activity screen) {
        String[] heroes = screen.getIntent().getStringArrayExtra(HEROES);
        if (heroes != null) {
            dress(screen, screen.getIntent().getIntExtra(HERO_MS, 270));
            screen.postponeEnterTransition();
            waitForHeroes(screen, heroes);
            return;
        }
        if (Build.VERSION.SDK_INT < 34) return;
        Intent intent = screen.getIntent();
        int[] parts = intent.getIntArrayExtra(KEY);
        if (parts == null) return;
        int own = background(screen);
        screen.overrideActivityTransition(Activity.OVERRIDE_TRANSITION_OPEN, parts[0], parts[1], own);
        screen.overrideActivityTransition(Activity.OVERRIDE_TRANSITION_CLOSE, parts[2], parts[3],
                intent.getIntExtra(BELOW, own));
    }

    /** Right after finish(). */
    public static void closing(Activity screen) {
        if (Build.VERSION.SDK_INT >= 34) return;
        Intent intent = screen.getIntent();
        int[] parts = intent.getIntArrayExtra(KEY);
        if (parts != null) pending(screen, parts[2], parts[3], intent.getIntExtra(BELOW, background(screen)));
    }

    @SuppressWarnings("deprecation")
    private static void pending(Activity activity, int enter, int exit, int behind) {
        if (Build.VERSION.SDK_INT >= 33) {
            activity.overridePendingTransition(enter, exit, behind);
        } else {
            activity.overridePendingTransition(enter, exit);
        }
    }

    /**
     * What shows between two screens that fade: the screen's own colour, so
     * a dark screen in a light theme does not flash white on the way.
     */
    private static int background(Activity activity) {
        View content = activity.findViewById(android.R.id.content);
        if (content instanceof ViewGroup && ((ViewGroup) content).getChildCount() > 0) {
            Drawable painted = ((ViewGroup) content).getChildAt(0).getBackground();
            if (painted instanceof ColorDrawable) {
                int color = ((ColorDrawable) painted).getColor();
                if (Color.alpha(color) == 255) return color;
            }
        }
        TypedValue value = new TypedValue();
        activity.getTheme().resolveAttribute(android.R.attr.colorBackground, value, true);
        return value.data;
    }
}
'''
