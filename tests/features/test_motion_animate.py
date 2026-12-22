# -*- coding: utf-8 -*-
"""comp.animate(...) and the gestures, on the phone and in the Previewer.

    title.animate(opacity=0.4, y=-12, duration=300, curve="emphasized")
    card.pop()
    field.shake()

The phone gets ApkpyMotion.to(view, ms, delay, ease, loop, reverse, then,
property, value, ...) -- one ValueAnimator from where the view stands --
and the Previewer moves the same values on its clock (motion_layer.py),
through the same curve (easing.py / ApkpyEase).
"""

import re
import time
import unittest

from apkpy_lib import animate_rules, easing, motion
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.features import motion_layer

HEAD = ('from apkpy_lib import Screen, Theme, button, container, label, run\n'
        'home = Screen(id="home")\n'
        'title = label("Hello", id="title", screen=home)\n')


def _files(body, theme="", extra=""):
    source = (HEAD + extra + '\n\ndef go():\n' + body
              + '\n\ndef done():\n    title.set_value("done")\n\n'
              + 'button("Go", id="go", command=go, screen=home)\n'
              + (('theme = %s\n' % theme) if theme else '')
              + 'if __name__ == "__main__":\n'
              + '    run(start_screen=home%s)\n' % (', theme=theme' if theme else ''))
    return translate_python_to_android(source)


def _java(body, **kwargs):
    files = _files(body, **kwargs)
    assert "error.txt" not in files, files.get("error.txt", "")[:800]
    return files, files["java/Screen_homeActivity.java"]


def _error(body):
    files = _files(body)
    return re.sub(r"\s+", " ", files.get("error.txt", ""))


class ThePhoneTests(unittest.TestCase):

    def test_a_movement_becomes_one_call(self):
        files, java = _java('    title.animate(opacity=0.4, y=-12, duration=300, curve="emphasized")\n')
        self.assertIn("java/ApkpyMotion.java", files)
        self.assertIn("java/ApkpyEase.java", files)
        line = next(l for l in java.splitlines() if "ApkpyMotion.to(" in l)
        self.assertIn("300L, 0L, new ApkpyEase(1, 0.05, 0.0, 0.133333", line)
        self.assertIn("false, false, null", line)
        self.assertIn("ApkpyMotion.OPACITY, 0.4", line)
        self.assertIn("ApkpyMotion.Y, -12.0", line)

    def test_without_a_duration_it_is_the_visibility_moment(self):
        _, java = _java('    title.animate(scale=1.2)\n')
        self.assertIn("%dL, 0L" % motion.duration("visibility", None), java)
        _, java = _java('    title.animate(scale=1.2)\n', theme='Theme(motion="expressive")')
        self.assertIn("%dL, 0L" % motion.duration("visibility", "expressive"), java)

    def test_motion_none_lands_at_once(self):
        _, java = _java('    title.animate(x=40, duration=500)\n', theme='Theme(motion="none")')
        self.assertIn("ApkpyMotion.to(", java)
        self.assertIn("0L, 0L", java)

    def test_colours_go_as_numbers(self):
        _, java = _java('    title.animate(background="#E5484D", color="white")\n')
        self.assertIn("ApkpyMotion.BACKGROUND, (double) 0xFFE5484DL", java)
        self.assertIn("ApkpyMotion.COLOR, (double) 0xFFFFFFFFL", java)

    def test_loop_reverse_delay_and_then(self):
        _, java = _java('    title.animate(rotate=360, duration=900, delay=100, loop=True, '
                        'reverse=True, then=done)\n')
        self.assertIn("900L, 100L", java)
        self.assertIn("true, true, () -> pythonCallback_done()", java)

    def test_reverse_alone_goes_and_comes_back_once(self):
        # It did nothing without loop=True: a card told to bounce stayed big.
        files, java = _java('    title.animate(scale=1.1, curve="spring", reverse=True)\n')
        self.assertIn("false, true, null", java)
        motion_java = files["java/ApkpyMotion.java"]
        self.assertIn("} else if (reverse) {\n            // reverse alone", motion_java)
        self.assertIn("animator.setRepeatCount(1);", motion_java)

    def test_what_moves_or_grows_is_not_clipped_by_its_parents(self):
        # A full-width card at scale 1.1 lost its corners to the screen's padding.
        files, _ = _java('    title.animate(scale=1.1)\n')
        motion_java = files["java/ApkpyMotion.java"]
        self.assertIn("static void unclip(View view)", motion_java)
        self.assertIn("group.setClipChildren(false);", motion_java)
        self.assertIn("group.setClipToPadding(false);", motion_java)
        self.assertIn("|| group instanceof android.widget.ScrollView", motion_java)
        self.assertIn("if (what[i] != OPACITY && what[i] != BACKGROUND && what[i] != COLOR) unclip(view);",
                      motion_java)
        self.assertIn("keepOriginal(view, background, text);\n        unclip(view);", motion_java)

    def test_a_value_worked_out_while_the_app_runs(self):
        _, java = _java('    n = len(title.get_value())\n    title.animate(x=n * 2)\n')
        self.assertIn("ApkpyMotion.X, Double.parseDouble(String.valueOf(", java)

    def test_the_gestures_are_movements_one_after_another(self):
        _, java = _java('    title.shake()\n')
        self.assertEqual(java.count("ApkpyMotion.to("), len(animate_rules.GESTURES["shake"][1]))
        _, java = _java('    title.fade_in(then=done)\n')
        self.assertIn("ApkpyMotion.put(", java)        # opacity 0 first
        self.assertIn("pythonCallback_done()", java)

    def test_stop_animation(self):
        _, java = _java('    title.stop_animation()\n')
        self.assertIn("ApkpyMotion.stop(", java)

    def test_no_motion_classes_without_animate(self):
        files, _ = _java('    title.set_value("x")\n')
        self.assertNotIn("java/ApkpyMotion.java", files)

    def test_an_unknown_curve_or_property_is_refused(self):
        text = _error('    title.animate(x=10, curve="wobbly")\n')
        self.assertIn(animate_rules.CODE, text)
        self.assertIn("'wobbly' is not a curve", text)
        text = _error('    title.animate(width=10)\n')
        self.assertIn("animate() has no width=", text)
        text = _error('    title.animate(duration=200)\n')
        self.assertIn("nothing to move", text)


class TheTrackTests(unittest.TestCase):
    """The Previewer's Track: the values the phone's animator would give."""

    def test_from_where_it_is_to_where_it_is_told(self):
        track = motion_layer.Track({"x": 0.0}, {"x": 100.0}, 200, curve="linear")
        self.assertEqual(track.values_at(0)[0]["x"], 0.0)
        self.assertAlmostEqual(track.values_at(100)[0]["x"], 50.0)
        values, over = track.values_at(250)
        self.assertEqual(values["x"], 100.0)
        self.assertTrue(over)

    def test_the_curve_is_easing_value(self):
        track = motion_layer.Track({"opacity": 0.0}, {"opacity": 1.0}, 300, curve="emphasized")
        for ms in (30, 90, 150, 240):
            self.assertAlmostEqual(track.values_at(ms)[0]["opacity"],
                                   easing.value("emphasized", ms / 300.0))

    def test_a_delay_holds_the_start(self):
        track = motion_layer.Track({"y": 5.0}, {"y": 0.0}, 100, delay=50, curve="linear")
        self.assertEqual(track.values_at(40)[0]["y"], 5.0)
        self.assertAlmostEqual(track.values_at(100)[0]["y"], 2.5)

    def test_loop_and_reverse_never_end(self):
        track = motion_layer.Track({"rotate": 0.0}, {"rotate": 90.0}, 100, curve="linear",
                                   loop=True, reverse=True)
        self.assertAlmostEqual(track.values_at(150)[0]["rotate"], 45.0)   # coming back
        self.assertAlmostEqual(track.values_at(225)[0]["rotate"], 22.5)   # going again
        self.assertFalse(track.values_at(10 ** 6)[1])

    def test_reverse_alone_comes_back_once(self):
        track = motion_layer.Track({"scale": 1.0}, {"scale": 1.2}, 100, curve="linear", reverse=True)
        self.assertAlmostEqual(track.values_at(50)[0]["scale"], 1.1)      # going
        self.assertAlmostEqual(track.values_at(150)[0]["scale"], 1.1)     # coming back
        values, over = track.values_at(200)
        self.assertEqual(values["scale"], 1.0)
        self.assertTrue(over)
        self.assertTrue(track.values_at(10 ** 6)[1])

    def test_zero_ms_lands_at_once(self):
        values, over = motion_layer.Track({"x": 0.0}, {"x": 9.0}, 0).values_at(0)
        self.assertEqual(values["x"], 9.0)
        self.assertTrue(over)


class TheClockTests(unittest.TestCase):

    def test_one_loop_for_every_movement_and_done_at_the_end(self):
        class Root:
            def __init__(self):
                self.jobs = []

            def after(self, ms, fn):
                self.jobs.append(fn)
                return len(self.jobs)

        now = [0.0]
        root = Root()
        clock = motion_layer.Clock(root, now=lambda: now[0])
        seen, finished = [], []
        clock.add(motion_layer.Track({"x": 0.0}, {"x": 10.0}, 100, curve="linear",
                                     apply=lambda v: seen.append(v["x"]),
                                     done=lambda: finished.append(True)))
        clock.add(motion_layer.Track({"y": 0.0}, {"y": 1.0}, 50, curve="linear"))
        while root.jobs:
            job = root.jobs.pop(0)
            now[0] += 0.02
            job()
        self.assertEqual(seen[-1], 10.0)
        self.assertEqual(finished, [True])
        self.assertEqual(clock.tracks, [])


class ThePreviewerTests(unittest.TestCase):

    def test_animate_moves_and_lands(self):
        from test_real_screens import Previewed
        body = ('home = Screen(id="home")\n'
                'title = label("Hello", id="title", screen=home)\n'
                'box = container(id="box", screen=home)\n')
        with Previewed(body, "box { height: 40px; background-color: #3366CC; }") as shown:
            title = shown.ns["title"]
            ended = []
            title.animate(opacity=0.25, duration=120, curve="linear", then=lambda: ended.append(1))
            shown.until(lambda: ended)
            self.assertEqual(ended, [1])
            self.assertAlmostEqual(motion_layer.state_of(title)["values"]["opacity"], 0.25)
            box = shown.ns["box"]
            box.animate(x=30, duration=80)
            shown.until(lambda: motion_layer.state_of(box)["track"] is None)
            self.assertEqual(motion_layer.state_of(box)["values"]["x"], 30.0)
            box.animate(x=0, duration=80)
            shown.until(lambda: motion_layer.state_of(box)["track"] is None)
            # Back where the layout put it: nothing is laid over it any more.
            self.assertIsNone(motion_layer.state_of(box)["overlay"])

    def test_the_gestures_run_to_the_end(self):
        from test_real_screens import Previewed
        body = 'home = Screen(id="home")\ntitle = label("Hello", id="title", screen=home)\n'
        with Previewed(body, "") as shown:
            title = shown.ns["title"]
            ended = []
            title.shake(duration=150, then=lambda: ended.append("shake"))
            shown.until(lambda: ended)
            self.assertEqual(motion_layer.state_of(title)["values"]["x"], 0.0)
            title.fade_out(duration=60, then=lambda: ended.append("out"))
            shown.until(lambda: len(ended) > 1)
            self.assertEqual(motion_layer.state_of(title)["values"]["opacity"], 0.0)

    def test_reverse_alone_ends_where_it_began(self):
        from test_real_screens import Previewed
        body = ('home = Screen(id="home")\n'
                'box = container(id="box", screen=home)\n')
        with Previewed(body, "box { height: 40px; background-color: #3366CC; }") as shown:
            box = shown.ns["box"]
            ended = []
            box.animate(scale=1.1, background="#E5484D", duration=80, reverse=True,
                        then=lambda: ended.append(1))
            shown.until(lambda: ended)
            state = motion_layer.state_of(box)
            self.assertEqual(state["values"]["scale"], 1.0)
            self.assertNotEqual(state["colours"].get("background"), "#E5484D")
            self.assertIsNone(state["overlay"])

    def test_an_unknown_curve_says_so(self):
        from test_real_screens import Previewed
        body = 'home = Screen(id="home")\ntitle = label("Hello", id="title", screen=home)\n'
        with Previewed(body, "") as shown:
            from apkpy_lib.diagnostics import ApkpyError
            with self.assertRaises(ApkpyError):
                shown.ns["title"].animate(x=1, curve="wobbly")


if __name__ == "__main__":
    unittest.main()
