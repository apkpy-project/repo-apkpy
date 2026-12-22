# -*- coding: utf-8 -*-
"""@keyframes: what plays, on the phone and in the Previewer.

Found 19-11-2026: `label { animation-name: appear; }` -- the style from a type
or a variant, not from `#id` -- wrote `Animation anim_lbl1 = ...` with no
import, and javac stopped; `Theme(motion="none")` still played the animation
on the phone, and a name no @keyframes defines pointed at an R.anim that was
never written.

Since 1.16 a keyframe animation plays through ApkpyMotion.keyframes() on the
phone and the motion layer in the Previewer, from the same
keyframes_rules.py: several stops, transform, the animation shorthand, delay,
repeats and direction, on every component. Before, only from/to played, a
margin moved by a share of the view on the phone and by pixels here, a card
moved only on the phone and a field only there.
"""

import os
import subprocess
import tempfile
import unittest

from apkpy_lib import animate_rules, easing, keyframes_rules
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import motion as motion_feature
from apkpy_lib.core.style_parser import parse_css

from test_data_rules import TOOLING

CSS = '''
@keyframes appear {
    from { opacity: 0; }
    to { opacity: 1; }
}
%s {
    %s
}
'''


def _java(selector="label", rule="animation-name: appear;", theme="", widget='label("Hi", id="hi", screen=home)'):
    source = ('from apkpy_lib import Screen, Theme, container, image, inputs, label, run\n'
              'home = Screen(id="home")\n'
              + widget + '\n'
              'style = """' + CSS % (selector, rule) + '"""\n'
              + (('theme = %s\n' % theme) if theme else '')
              + 'if __name__ == "__main__":\n'
              + '    run(start_screen=home%s)\n' % (', theme=theme' if theme else ''))
    files = translate_python_to_android(source)
    assert "error.txt" not in files, files.get("error.txt", "")[:600]
    return files, files["java/Screen_homeActivity.java"]


def _line(java):
    return next((l for l in java.splitlines() if "ApkpyMotion.keyframes(" in l), "")


class TheKeyframesTests(unittest.TestCase):

    def test_a_style_from_the_type_plays(self):
        files, java = _java("label")
        line = _line(java)
        self.assertIn("ApkpyMotion.keyframes(findViewById(R.id.lbl1), 600L, 0L", line)
        self.assertIn("ApkpyMotion.OPACITY, 2, 0.0, 0.0, 1.0, 1.0", line)
        self.assertIn("java/ApkpyMotion.java", files)
        self.assertFalse([k for k in files if k.startswith("res/anim/")])

    def test_a_style_from_the_id_still_plays(self):
        _, java = _java("#hi")
        self.assertTrue(_line(java))

    def test_motion_none_plays_nothing(self):
        files, java = _java("label", theme='Theme(motion="none")')
        self.assertFalse(_line(java))
        self.assertNotIn("java/ApkpyMotion.java", files)

    def test_a_name_no_keyframes_define_is_left_out(self):
        files, java = _java("label", rule="animation-name: nowhere;")
        self.assertFalse(_line(java))

    def test_the_shorthand_and_the_long_properties(self):
        _, java = _java("label", rule="animation: appear 320ms emphasized 100ms infinite alternate both;")
        line = _line(java)
        self.assertIn("320L, 100L, " + motion_feature.java_new("emphasized") + ", -1, 2, 3,", line)
        _, java = _java("label", rule="animation-name: appear; animation-duration: 0.5s; "
                                      "animation-iteration-count: 3; animation-direction: reverse; "
                                      "animation-fill-mode: none; animation-timing-function: ease-out;")
        self.assertIn("500L, 0L, " + motion_feature.java_new("ease-out") + ", 3, 1, 0,", _line(java))

    def test_every_component_plays_not_only_some(self):
        for widget, selector in (('box = container(id="box", screen=home)', "box"),
                                 ('image("pic.png", id="pic", screen=home)', "pic"),
                                 ('inputs("x", id="field", screen=home)', "field")):
            _, java = _java(selector, widget=widget)
            self.assertTrue(_line(java), widget)


class TheStylesheetTests(unittest.TestCase):

    def test_the_last_declaration_needs_no_semicolon(self):
        # `from { opacity: 0 }` lost its opacity: the parser wanted a `;`.
        _, frames = parse_css("@keyframes a { from { opacity: 0 } to { opacity: 1 } }")
        self.assertEqual(frames["a"]["from"], {"opacity": "0"})

    def test_stops_with_commas_and_decimals(self):
        _, frames = parse_css("@keyframes a { 0%, 100% { opacity: 1; } 37.5% { opacity: 0.2; } }")
        tracks = keyframes_rules.tracks(frames["a"])
        self.assertEqual(tracks["opacity"], [(0.0, 1.0), (0.375, 0.2), (1.0, 1.0)])

    def test_transform_is_a_word_the_stylesheet_knows(self):
        from apkpy_lib.core.style_parser import unknown_properties
        styles, frames = parse_css("a { transform: rotate(4deg); animation: x 1s; "
                                   "animation-delay: 2s; animation-iteration-count: 2; }")
        self.assertEqual(unknown_properties(styles, frames), [])


class TheRulesTests(unittest.TestCase):

    def test_transform_values(self):
        self.assertEqual(keyframes_rules.transform_values("translate(10px, -4px) scale(1.1) rotate(0.5turn)"),
                         {"x": 10.0, "y": -4.0, "scale": 1.1, "rotate": 180.0})
        self.assertEqual(keyframes_rules.transform_values("none"),
                         {"x": 0.0, "y": 0.0, "scale": 1.0, "rotate": 0.0})
        self.assertIsNone(keyframes_rules.transform_values("skew(4deg)"))

    def test_a_property_no_stop_names_at_an_end_is_at_rest(self):
        tracks = keyframes_rules.tracks({"50%": {"transform": "scale(1.2)"}})
        self.assertEqual(tracks["scale"], [(0.0, 1.0), (0.5, 1.2), (1.0, 1.0)])

    def test_the_curve_eases_each_stretch(self):
        tracks = keyframes_rules.tracks({"from": {"opacity": "0"}, "50%": {"opacity": "1"},
                                         "to": {"opacity": "0"}})
        value = keyframes_rules.values_at(tracks, "emphasized", 0.25)["opacity"]
        self.assertAlmostEqual(value, easing.value("emphasized", 0.5))

    def test_alternate_comes_back_and_the_delay_waits(self):
        animation = keyframes_rules.animation_of({"animation": "a 100ms 50ms 2 alternate"})
        self.assertEqual(keyframes_rules.progress_at(animation, 20), (None, False))
        self.assertAlmostEqual(keyframes_rules.progress_at(animation, 100)[0], 0.5)
        # A quarter into the second pass, going back from the end.
        self.assertAlmostEqual(keyframes_rules.progress_at(animation, 175)[0], 0.75)
        self.assertEqual(keyframes_rules.progress_at(animation, 400), (0.0, True))

    def test_the_phone_and_the_previewer_agree(self):
        # ApkpyMotion.keyframes() steps through the same tracks in Java: here
        # its frame() is run in a plain JVM against keyframes_rules.values_at.
        if not TOOLING:
            self.skipTest("no JDK on this machine")
        javac, java = TOOLING[0], TOOLING[1]
        frames = {"from": {"opacity": "0", "transform": "translateY(24px) scale(0.9)"},
                  "40%": {"opacity": "1"}, "70%": {"transform": "translateY(-6px) scale(1.05)"},
                  "to": {"transform": "none"}}
        tracks = keyframes_rules.tracks(frames, animate_rules.colour_of)
        source = motion_feature.motion_java("app")
        # Small stand-ins for the Android classes frame() and set() reach for:
        # they are only asked to compute.
        stub = {
            "android/view/View.java": "package android.view; public class View {"
            " public float a=1,x,y,s=1,r; public void setAlpha(float v){a=v;} public void setTranslationX(float v){x=v;}"
            " public void setTranslationY(float v){y=v;} public void setScaleX(float v){s=v;} public void setScaleY(float v){}"
            " public void setRotation(float v){r=v;}"
            " public android.graphics.drawable.Drawable getBackground(){return null;}"
            " public void setBackground(android.graphics.drawable.Drawable d){} public void setBackgroundColor(int c){} }",
            "android/widget/TextView.java": "package android.widget; public class TextView extends android.view.View {"
            " public void setTextColor(int c){} }",
            "android/animation/ArgbEvaluator.java": "package android.animation; public class ArgbEvaluator {"
            " public Object evaluate(float f, Object a, Object b){return a;} }",
        }
        self.assertIn("private static void frame(", source)
        # Only frame() and set() are needed: cut them out of the class.
        body = source[source.index("    private static void frame("):source.index("    private static double current(")]
        body += source[source.index("    private static void set("):source.index("    private static int backgroundColour(")]
        lines = [
            "package app;",
            "import android.view.View;",
            "import android.widget.TextView;",
            "import android.animation.ArgbEvaluator;",
            "public class K {",
            "  static final int OPACITY = 0, X = 1, Y = 2, SCALE = 3, ROTATE = 4, BACKGROUND = 5, COLOR = 6;",
            "  static void setBackground(View v, int c) {}",
            body,
            "  public static void main(String[] a) {",
            "    View v = new View();",
            "    double[] t = {" + ", ".join(
                "%d, %d, %s" % (motion_feature.PROPERTY_CODES[name], len(points),
                                ", ".join("%r, %r" % (o, float(val)) for o, val in points))
                for name, points in tracks.items()) + "};",
            '    ApkpyEase e = ApkpyEase.named("emphasized");',
            "    for (int i = 0; i <= 20; i++) {",
            "      frame(v, t, e, i / 20.0, new ArgbEvaluator(), 1f);",
            '      System.out.println(v.a + " " + v.y + " " + v.s);',
            "    }",
            "  }",
            "}",
        ]
        harness = "\n".join(lines) + "\n"
        folder = tempfile.mkdtemp()
        files = dict(stub)
        files["android/content/res/Resources.java"] = (
            "package android.content.res; public class Resources {"
            " public android.util.DisplayMetrics getDisplayMetrics(){return new android.util.DisplayMetrics();} }")
        files["android/util/DisplayMetrics.java"] = "package android.util; public class DisplayMetrics { public float density = 1f; }"
        files["android/graphics/drawable/Drawable.java"] = "package android.graphics.drawable; public class Drawable {}"
        files["android/animation/TimeInterpolator.java"] = (
            "package android.animation; public interface TimeInterpolator { float getInterpolation(float input); }")
        files["android/view/animation/Interpolator.java"] = (
            "package android.view.animation; public interface Interpolator extends android.animation.TimeInterpolator {}")
        files["app/ApkpyEase.java"] = motion_feature.ease_java("app")
        files["app/K.java"] = harness
        paths = []
        for name, text in files.items():
            path = os.path.join(folder, *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            paths.append(path)
        built = subprocess.run([javac, "-encoding", "UTF-8", "-d", folder] + paths,
                               capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr[-2000:])
        ran = subprocess.run([java, "-cp", folder, "app.K"], capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        for i, row in enumerate(ran.stdout.split("\n")[:21]):
            alpha, y, scale = (float(v) for v in row.split())
            want = keyframes_rules.values_at(tracks, "emphasized", i / 20.0)
            self.assertAlmostEqual(alpha, want["opacity"], places=5)
            self.assertAlmostEqual(y, want["y"], places=4)
            self.assertAlmostEqual(scale, want["scale"], places=5)


class TheKeyframesInThePreviewerTests(unittest.TestCase):

    CSS = ("@keyframes rise { from { opacity: 0; transform: translateY(20px); } to { opacity: 1 } }\n"
           "box { height: 40px; background-color: #3366CC; animation: rise 150ms; }\n")

    def test_a_box_plays_its_keyframes_and_lands(self):
        # A container did nothing in the Previewer before 1.16.
        from apkpy_lib.features import motion_layer
        from test_real_screens import Previewed
        body = 'home = Screen(id="home")\nbox = container(id="box", screen=home)\n'
        seen = []
        real = motion_layer.Scene.render

        def render(scene):
            for actor in scene.actors:
                seen.append(dict(actor.values))
            return real(scene)

        from unittest import mock
        with mock.patch.object(motion_layer.Scene, "render", render):
            with Previewed(body, self.CSS) as shown:
                box = shown.ns["box"]
                shown.until(lambda: seen and motion_layer.state_of(box)["track"] is None)
                state = motion_layer.state_of(box)
                self.assertIsNone(state["overlay"])           # at rest: nothing over it
                self.assertEqual(state["values"]["opacity"], 1.0)
                # A redraw (set_state) does not play it again: onCreate plays it once.
                count = len(seen)
                box.set_state("on")
                shown.settle(0.3)
                self.assertEqual(len(seen), count)
        self.assertEqual(seen[0]["opacity"], 0.0)
        self.assertEqual(seen[0]["y"], 20.0)

    def test_motion_none_plays_nothing(self):
        from apkpy_lib.features import motion_layer
        from test_real_screens import Previewed
        body = 'home = Screen(id="home")\nbox = container(id="box", screen=home)\n'
        from unittest import mock
        from apkpy_lib import ui
        with mock.patch.object(ui, "_motion_preset", lambda: "none"):
            with Previewed(body, self.CSS) as shown:
                shown.settle(0.3)
                self.assertIsNone(motion_layer.state_of(shown.ns["box"])["track"])
                self.assertIsNone(motion_layer.state_of(shown.ns["box"])["overlay"])


class TheImageFadeTests(unittest.TestCase):
    """image(fade_in=True) in the Previewer: the visibility moment, eased, by
    the clock. It was 8 linear steps of 22 ms (176 ms) against 220 ms on the
    phone (activity_java/device.py), which now takes the same moment."""

    def test_the_previewer_blends_in_over_the_moment(self):
        import time
        from unittest import mock
        from PIL import Image
        from apkpy_lib import motion
        from test_real_screens import Previewed

        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "pic.png").replace("\\", "/")
        Image.new("RGB", (40, 40), (200, 30, 30)).save(path)
        real_blend = Image.blend
        seen = []

        def blend(a, b, alpha):
            seen.append((time.perf_counter(), alpha))
            return real_blend(a, b, alpha)

        body = ('home = Screen(id="home")\n'
                'image(%r, id="pic", fade_in=True, screen=home)\n' % path)
        with mock.patch.object(Image, "blend", blend):
            with Previewed(body, "pic { width: 40px; height: 40px; }") as shown:
                shown.settle(0.8)
        self.assertGreaterEqual(len(seen), 3, seen)
        self.assertEqual(seen[-1][1], 1.0)
        alphas = [alpha for _, alpha in seen]
        self.assertEqual(alphas, sorted(alphas))
        took = (seen[-1][0] - seen[0][0]) * 1000.0
        self.assertLess(took, motion.duration("visibility", None) + 400, took)


if __name__ == "__main__":
    unittest.main()
