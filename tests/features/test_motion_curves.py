# -*- coding: utf-8 -*-
"""The easing curves: the same numbers in the Previewer and on the phone.

apkpy_lib/easing.py solves each curve; ApkpyEase.java (core/features/motion.py)
is written from the same table and solves it with the same steps. Here both
run, at 201 points of every curve, and must agree to 1e-9.
"""

import os
import subprocess
import tempfile
import unittest

from apkpy_lib import easing, motion
from apkpy_lib.core.features import motion as motion_feature

from test_data_rules import TOOLING

_STUBS = {
    "android/animation/TimeInterpolator.java":
        "package android.animation;\n"
        "public interface TimeInterpolator { float getInterpolation(float input); }\n",
    "android/view/animation/Interpolator.java":
        "package android.view.animation;\n"
        "public interface Interpolator extends android.animation.TimeInterpolator {}\n",
}

_POINTS = [i / 200.0 for i in range(201)]


class TheCurvesTests(unittest.TestCase):

    def test_every_curve_starts_at_0_and_ends_at_1(self):
        for name in easing.names():
            self.assertEqual(easing.value(name, 0.0), 0.0, name)
            self.assertEqual(easing.value(name, 1.0), 1.0, name)

    def test_the_curves_that_do_not_overshoot_only_go_forward(self):
        for name in easing.names():
            if name in ("overshoot", "bounce", "spring"):
                continue
            values = [easing.value(name, x) for x in _POINTS]
            self.assertEqual(values, sorted(values), name)
            self.assertLessEqual(max(values), 1.0 + 1e-12, name)

    def test_legacy_is_the_curve_apkpy_has_always_used(self):
        for x in _POINTS:
            self.assertAlmostEqual(easing.value("legacy", x), motion.ease(x), places=6)

    def test_a_point_of_each_material_curve(self):
        # Worked out by hand: for (0.2, 0, 0, 1), x = 0.5 at t = 0.782, where
        # y = 3(1-t)t^2 + t^3 = 0.878.
        self.assertAlmostEqual(easing.value("standard", 0.5), 0.878, places=3)
        self.assertAlmostEqual(easing.value("emphasized", 0.166666), 0.4, places=4)
        self.assertGreater(easing.value("emphasized_decelerate", 0.2), 0.7)
        # (0.3, 0, 0.8, 0.15): x = 0.5 at t = 0.466, y = 0.153.
        self.assertAlmostEqual(easing.value("emphasized_accelerate", 0.5), 0.153, places=2)

    def test_overshoot_bounce_and_spring_move_past_the_end(self):
        self.assertGreater(max(easing.value("overshoot", x) for x in _POINTS), 1.05)
        self.assertGreater(max(easing.value("spring", x) for x in _POINTS), 1.1)
        bounce = [easing.value("bounce", x) for x in _POINTS]
        self.assertTrue(any(b > a for a, b in zip(bounce[150:], bounce[151:])))
        self.assertTrue(any(b < a for a, b in zip(bounce[100:], bounce[101:])))

    def test_css_words_and_cubic_bezier(self):
        self.assertEqual(easing.parse("ease-out"), easing.CURVES["ease-out"])
        self.assertEqual(easing.parse("EASE_IN"), easing.CURVES["ease-in"])
        self.assertEqual(easing.parse("cubic-bezier(0.1, 0.7, 1.0, 0.1)"),
                         ("path", (0.1, 0.7, 1.0, 0.1, 1.0, 1.0)))
        # x outside [0, 1] is not a curve of time, in CSS or here.
        self.assertIsNone(easing.parse("cubic-bezier(1.5, 0, 0.2, 1)"))
        self.assertIsNone(easing.parse("wobbly"))
        with self.assertRaises(ValueError):
            easing.spec("wobbly")


class TheJavaTests(unittest.TestCase):

    def test_the_class_names_every_curve(self):
        java = motion_feature.ease_java("com.apkpy.app")
        self.assertIn("package com.apkpy.app;", java)
        for name in easing.names():
            self.assertIn('case "%s":' % name, java)
        self.assertEqual(motion_feature.java_new("linear"), "new ApkpyEase(0)")
        self.assertEqual(motion_feature.java_new("spring"), "new ApkpyEase(3, 0.5)")

    def test_the_phone_solves_every_curve_to_the_same_numbers(self):
        if not TOOLING:
            self.skipTest("no JDK on this machine")
        javac, java = TOOLING[0], TOOLING[1]
        folder = tempfile.mkdtemp()
        sources = dict(_STUBS)
        sources["app/ApkpyEase.java"] = motion_feature.ease_java("app")
        points = ", ".join(repr(x) for x in _POINTS)
        names = ", ".join('"%s"' % name for name in easing.names())
        sources["app/Main.java"] = (
            "package app;\n"
            "public class Main {\n"
            "  public static void main(String[] a) {\n"
            "    String[] names = {" + names + "};\n"
            "    double[] xs = {" + points + "};\n"
            "    StringBuilder out = new StringBuilder();\n"
            "    for (String n : names) {\n"
            "      ApkpyEase e = ApkpyEase.named(n);\n"
            "      for (double x : xs) out.append(n).append(' ').append(Double.toString(e.value(x))).append('\\n');\n"
            "    }\n"
            "    System.out.print(out);\n"
            "  }\n"
            "}\n")
        paths = []
        for name, text in sources.items():
            path = os.path.join(folder, *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            paths.append(path)
        built = subprocess.run([javac, "-encoding", "UTF-8", "-d", folder] + paths,
                               capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        ran = subprocess.run([java, "-cp", folder, "app.Main"],
                             capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        lines = ran.stdout.split()
        answers = list(zip(lines[0::2], (float(v) for v in lines[1::2])))
        expected = [(name, easing.value(name, x)) for name in easing.names() for x in _POINTS]
        self.assertEqual(len(answers), len(expected))
        for (name, got), (_, want) in zip(answers, expected):
            self.assertAlmostEqual(got, want, places=9, msg=name)


if __name__ == "__main__":
    unittest.main()
