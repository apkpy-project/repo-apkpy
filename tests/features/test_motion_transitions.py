# -*- coding: utf-8 -*-
"""transition: -- set_state() changing a look gradually, as CSS does.

    answer {
        background-color: #FFFFFF;
        transition: background-color 200ms, color 200ms;
    }
    answer:selected { background-color: #2F6FDE; color: #FFFFFF; }

An answer card that lights up when it is chosen used to change at once. With
a transition, on the phone the drawable it wore fades out over the new one
(ApkpyMotion.crossfade) and the text colour moves (ArgbEvaluator); in the
Previewer a picture of the box before and after are blended, through the
same curve, over the same time.
"""

import unittest

from apkpy_lib import animate_rules, motion
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import motion as motion_feature

APP = '''from apkpy_lib import Screen, Theme, container, label, run
home = Screen(id="home")


def pick():
    yes.set_state("selected")


yes = container(id="answer", on_click=pick, screen=home)
label("Yes", id="yes_text", parent=yes)
style = """
answer {
    padding: 16px;
    background-color: #FFFFFF;
    %s
}
answer:selected {
    background-color: #2F6FDE;
}
"""
%s
if __name__ == "__main__":
    run(start_screen=home%s)
'''


def _java(transition="transition: background-color 200ms emphasized;", theme=None):
    source = APP % (transition, ("theme = %s" % theme) if theme else "",
                    ", theme=theme" if theme else "")
    files = translate_python_to_android(source)
    assert "error.txt" not in files, files.get("error.txt", "")[:600]
    return files, files["java/Screen_homeActivity.java"]


class TheRulesTests(unittest.TestCase):

    def test_what_each_word_moves(self):
        found = animate_rules.transition_of(
            {"transition": "background-color 200ms, color 300ms ease-out 50ms, transform 1s"})
        self.assertEqual(found["background"][0], 200)
        self.assertEqual(found["color"][0], 300)
        self.assertEqual(found["color"][2], 50)
        self.assertEqual(found["transform"][0], 1000)

    def test_a_bare_duration_is_everything(self):
        # As transition: 240ms meant before 1.16 (show and hide).
        self.assertEqual(animate_rules.transition_for({"transition": "240ms"}, "background")[0], 240)

    def test_motion_none_has_no_transitions(self):
        self.assertEqual(animate_rules.transition_of({"transition": "all 200ms"}, "none"), {})


class ThePhoneTests(unittest.TestCase):

    def test_set_state_fades_the_old_look_out(self):
        files, java = _java()
        self.assertIn("java/ApkpyMotion.java", files)
        self.assertIn("ApkpyMotion.crossfade(v, _before, _bgMs, _bgEase);", java)
        self.assertIn("_bgMs = 200L; _bgEase = %s;" % motion_feature.java_new("emphasized"), java)

    def test_without_a_transition_it_changes_at_once(self):
        files, java = _java(transition="")
        self.assertNotIn("ApkpyMotion.crossfade", java)
        self.assertNotIn("java/ApkpyMotion.java", files)

    def test_motion_none_changes_at_once(self):
        _, java = _java(theme='Theme(motion="none")')
        self.assertNotIn("_bgMs = 200L", java)

    def test_the_text_colour_moves_too(self):
        _, java = _java(transition="transition: color 300ms;")
        self.assertIn("_fgMs = 300L;", java)


class ThePreviewerTests(unittest.TestCase):

    def test_set_state_blends_the_two_looks(self):
        from apkpy_lib.features import motion_layer
        from test_real_screens import Previewed
        body = ('home = Screen(id="home")\n'
                'yes = container(id="answer", screen=home)\n'
                'label("Yes", parent=yes)\n')
        css = ('answer { height: 40px; background-color: #FFFFFF; '
               'transition: background-color 150ms; }\n'
               'answer:selected { background-color: #2F6FDE; }\n')
        mixes = []
        real = motion_layer.Scene.render

        def render(scene):
            for actor in scene.actors:
                if actor.picture_end is not None:
                    mixes.append(actor.values.get("_mix"))
            return real(scene)

        from unittest import mock
        with mock.patch.object(motion_layer.Scene, "render", render):
            with Previewed(body, css) as shown:
                yes = shown.ns["yes"]
                yes.set_state("selected")
                shown.until(lambda: mixes and motion_layer.state_of(yes)["track"] is None)
                self.assertIsNone(motion_layer.state_of(yes)["overlay"])
        self.assertEqual(mixes[0], 0.0)
        self.assertGreater(len(mixes), 2)

    def test_without_a_transition_nothing_is_laid_over(self):
        from apkpy_lib.features import motion_layer
        from test_real_screens import Previewed
        body = ('home = Screen(id="home")\n'
                'yes = container(id="answer", screen=home)\n'
                'label("Yes", parent=yes)\n')
        css = ('answer { height: 40px; background-color: #FFFFFF; }\n'
               'answer:selected { background-color: #2F6FDE; }\n')
        with Previewed(body, css) as shown:
            yes = shown.ns["yes"]
            yes.set_state("selected")
            shown.settle(0.1)
            self.assertIsNone(motion_layer.state_of(yes)["track"])


if __name__ == "__main__":
    unittest.main()
