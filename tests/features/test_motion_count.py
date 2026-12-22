# -*- coding: utf-8 -*-
"""label.count_to(): a number counting to a new one, on both sides.

    steps.count_to(1234, suffix=" steps")
    price.count_to(12.5, prefix="EUR ", duration=800)

It counts from the number the label shows, with as many decimals as the
target has, in the theme's "value" moment. The phone gets
ApkpyMotion.count(view, to, ms, ease, prefix, suffix, then); the Previewer
writes the same text on its clock. Both do animate_rules.count_*.
"""

import io
import os
import re
import subprocess
import tempfile
import unittest

from apkpy_lib import animate_rules, motion
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import motion as motion_feature

from test_data_rules import TOOLING

HEAD = ('from apkpy_lib import Screen, Theme, button, label, run\n'
        'home = Screen(id="home")\n'
        'steps = label("0 steps", id="steps", screen=home)\n')


def _files(body, theme=""):
    source = (HEAD + '\n\ndef go():\n' + body
              + '\n\ndef done():\n    steps.set_state("reached")\n\n'
              + 'button("Go", id="go", command=go, screen=home)\n'
              + (('theme = %s\n' % theme) if theme else '')
              + 'if __name__ == "__main__":\n'
              + '    run(start_screen=home%s)\n' % (', theme=theme' if theme else ''))
    return translate_python_to_android(source)


def _java(body, **kwargs):
    files = _files(body, **kwargs)
    assert "error.txt" not in files, files.get("error.txt", "")[:800]
    return files, files["java/Screen_homeActivity.java"]


class TheRules(unittest.TestCase):

    def test_as_many_decimals_as_the_target(self):
        self.assertEqual(animate_rules.count_decimals(1234), 0)
        self.assertEqual(animate_rules.count_decimals(12.5), 1)
        self.assertEqual(animate_rules.count_decimals(0.25), 2)
        self.assertEqual(animate_rules.count_decimals(3.0), 0)
        self.assertEqual(animate_rules.count_decimals(1e20), 0)

    def test_it_counts_from_the_number_shown(self):
        self.assertEqual(animate_rules.count_start("EUR 12.5", "EUR "), 12.5)
        self.assertEqual(animate_rules.count_start("40 steps", suffix=" steps"), 40.0)
        self.assertEqual(animate_rules.count_start("Hello"), 0.0)

    def test_halves_go_up(self):
        self.assertEqual(animate_rules.count_number(1233.5, 0), "1234")
        self.assertEqual(animate_rules.count_number(-3.5, 0), "-3")
        self.assertEqual(animate_rules.count_number(0.05, 2), "0.05")
        self.assertEqual(animate_rules.count_number(-0.004, 2), "0.00")
        self.assertEqual(animate_rules.count_text(0, 1234, 0.5, 0, "", " steps"), "617 steps")


class ThePhone(unittest.TestCase):

    def test_one_call_in_the_value_moment(self):
        files, java = _java('    steps.count_to(1234, suffix=" steps", then=done)\n')
        self.assertIn("java/ApkpyMotion.java", files)
        self.assertIn("java/ApkpyEase.java", files)
        line = next(l for l in java.splitlines() if "ApkpyMotion.count(" in l)
        self.assertIn('1234.0, %dL, %s, "", " steps", () -> pythonCallback_done());' % (
            motion.duration("value"), motion_feature.java_new(animate_rules.COUNT_CURVE)), line)

    def test_a_duration_and_a_number_from_the_code(self):
        _files_, java = _java('    total = 3 * 4\n    steps.count_to(total, duration=800)\n')
        line = next(l for l in java.splitlines() if "ApkpyMotion.count(" in l)
        self.assertIn("Double.parseDouble(String.valueOf(", line)
        self.assertIn(", 800L, ", line)

    def test_motion_none_writes_the_number_at_once(self):
        _files_, java = _java('    steps.count_to(1234)\n', theme='Theme(motion="none")')
        self.assertIn(", 0L, ", next(l for l in java.splitlines() if "ApkpyMotion.count(" in l))

    def test_set_state_leaves_it_counting(self):
        _files_, java = _java('    steps.count_to(1234, then=done)\n')
        self.assertIn("ApkpyMotion.stopMoving(v);", java)
        self.assertNotIn("ApkpyMotion.stop(v);", java)

    def test_a_function_written_above_the_label(self):
        # def more() above total = label(...), as Python allows: refused as
        # untranslated Python until 20-11-2026. pop() on a list stays a list's.
        source = ('from apkpy_lib import Screen, button, label, run\n'
                  'home = Screen(id="home")\n'
                  'ITEMS = ["a", "b"]\n\n'
                  'def more():\n'
                  '    total.count_to(2480, suffix=" steps")\n'
                  '    total.pop()\n'
                  '    ITEMS.pop()\n\n'
                  'total = label("1240 steps", id="total", screen=home)\n'
                  'button("More", command=more, screen=home)\n'
                  'run(start_screen=home)\n')
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:600])
        java = files["java/Screen_homeActivity.java"]
        self.assertIn("ApkpyMotion.count(", java)
        self.assertEqual(java.count("ApkpyMotion.to("), 2)     # pop(): out and back
        self.assertNotIn("ITEMS", re.sub(r'"[^"]*"', '', ''.join(
            line for line in java.splitlines() if "ApkpyMotion" in line)))

    def test_what_it_refuses(self):
        error = _files('    steps.count_to()\n').get("error.txt", "")
        self.assertIn("U2051", error)
        self.assertIn("count_to() counts to one number", error)
        error = _files('    steps.count_to(5, speed=2)\n').get("error.txt", "")
        self.assertIn("count_to() has no speed=", error)


@unittest.skipUnless(TOOLING, "no JDK on this machine")
class JavaCountsTheSameWay(unittest.TestCase):
    """countDecimals, countStart and countNumber, lifted from ApkpyMotion."""

    NUMBERS = (1234, 12.5, 0.25, 3.0, 1e20, -7.125, 0.1, 99.99)
    SHOWN = (("EUR 12.5", "EUR ", ""), ("40 steps", "", " steps"), ("Hello", "", ""),
             ("-3.25", "", ""), ("1,234", "", ""))
    WRITTEN = ((1233.5, 0), (-3.5, 0), (0.05, 2), (-0.004, 2), (617.4999, 0), (12.25, 1),
               (0.5, 3), (-12.5, 1))

    def test_both_languages_agree(self):
        javac, java_bin, _jar = TOOLING
        source = motion_feature.motion_java("x")
        start = source.index("    static int countDecimals(")
        end = source.index("    /**", start)
        lines = ['public class CountHarness {', source[start:end],
                 '    public static void main(String[] args) {']
        for index, value in enumerate(self.NUMBERS):
            lines.append('        System.out.println("dec|%d|" + countDecimals(%r));' % (index, float(value)))
        for index, (text, prefix, suffix) in enumerate(self.SHOWN):
            lines.append('        System.out.println("start|%d|" + countStart("%s", "%s", "%s"));'
                         % (index, text, prefix, suffix))
        for index, (value, decimals) in enumerate(self.WRITTEN):
            lines.append('        System.out.println("num|%d|" + countNumber(%r, %d));'
                         % (index, float(value), decimals))
        lines.append('    }\n}\n')
        work = tempfile.mkdtemp(prefix='apkpy-count-')
        path = os.path.join(work, 'CountHarness.java')
        with io.open(path, 'w', encoding='utf-8') as handle:
            handle.write('\n'.join(lines))
        built = subprocess.run([javac, '-encoding', 'UTF-8', '-d', work, path],
                               capture_output=True, text=True)
        self.assertEqual(0, built.returncode, built.stdout + built.stderr)
        ran = subprocess.run([java_bin, '-cp', work, 'CountHarness'],
                             capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(0, ran.returncode, ran.stdout + ran.stderr)
        answers = dict(((kind, key), value) for kind, key, value in
                       (line.split('|') for line in ran.stdout.splitlines()))
        for index, value in enumerate(self.NUMBERS):
            self.assertEqual(str(animate_rules.count_decimals(value)),
                             answers[('dec', str(index))], value)
        for index, (text, prefix, suffix) in enumerate(self.SHOWN):
            self.assertEqual(animate_rules.count_start(text, prefix, suffix),
                             float(answers[('start', str(index))]), text)
        for index, (value, decimals) in enumerate(self.WRITTEN):
            self.assertEqual(animate_rules.count_number(value, decimals),
                             answers[('num', str(index))], (value, decimals))


class ThePreviewer(unittest.TestCase):

    BODY = ('home = Screen(id="home")\n'
            'steps = label("40 steps", id="steps", screen=home)\n'
            'DONE = []\n')

    def _texts_until_done(self, shown, then_flag):
        seen = []
        widget = shown.ns["steps"]

        def _over():
            seen.append(widget.get_value())
            return then_flag()
        shown.until(_over)
        return seen

    def test_it_counts_through_the_numbers_between(self):
        from test_real_screens import Previewed
        with Previewed(self.BODY, '') as shown:
            steps = shown.ns["steps"]
            steps.count_to(1234, suffix=" steps", then=lambda: shown.ns["DONE"].append(1))
            seen = self._texts_until_done(shown, lambda: shown.ns["DONE"])
            final = steps.get_value()
        numbers = [int(text.split()[0]) for text in seen]
        self.assertEqual(final, "1234 steps")
        self.assertEqual(numbers, sorted(numbers))
        self.assertTrue(any(40 < n < 1234 for n in numbers), numbers)
        self.assertTrue(all(text.endswith(" steps") for text in seen), seen)

    def test_set_state_leaves_it_counting_and_stop_stops_it(self):
        from test_real_screens import Previewed
        from apkpy_lib.features import motion_layer
        with Previewed(self.BODY, 'steps:reached { color: #1A7F37; }') as shown:
            steps = shown.ns["steps"]
            steps.count_to(1000, duration=400)
            shown.settle(0.1)
            steps.set_state("reached")
            self.assertIsNotNone(motion_layer.state_of(steps)["count"])
            steps.stop_animation()
            self.assertIsNone(motion_layer.state_of(steps)["count"])
            stopped = steps.get_value()
            shown.settle(0.5)
            self.assertEqual(steps.get_value(), stopped)
            self.assertNotEqual(stopped, "1000")

    def test_closing_the_window_mid_count_leaves_nothing_waiting(self):
        # A job still queued when the window closed printed "invalid command
        # name ..._tick" (or _refresh) into the terminal (20-11-2026).
        from test_real_screens import Previewed
        with Previewed(self.BODY, '') as shown:
            shown.ns["steps"].count_to(1000, duration=2000)
            shown.settle(0.05)
            shown.app.root.after_idle(lambda: None)
            shown.app.root.after(5000, lambda: None)
            interp = shown.app.root.tk
        self.assertEqual(interp.splitlist(interp.call('after', 'info')), ())

    def test_motion_none_writes_it_at_once(self):
        from unittest import mock
        from apkpy_lib import ui
        from test_real_screens import Previewed
        with mock.patch.object(ui, '_motion_preset', lambda: 'none'):
            with Previewed(self.BODY, '') as shown:
                shown.ns["steps"].count_to(12.5, prefix="")
                self.assertEqual(shown.ns["steps"].get_value(), "12.5")


if __name__ == "__main__":
    unittest.main()
