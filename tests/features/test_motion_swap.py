# -*- coding: utf-8 -*-
"""set_value(animate=) and set_src(animate=): one content replacing another.

    title.set_value("Saved", animate="fade")
    cover.set_src("next.png", animate="scale")

The old content leaves, the new one is put in, and it arrives. The phone gets
ApkpyMotion.swap; the Previewer moves the same values (motion_layer.swap).
"""

import re
import unittest
from unittest import mock

from apkpy_lib import animate_rules, motion, ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.features import motion_layer

from test_real_screens import Previewed

HEAD = ('from apkpy_lib import *\nhome = Screen(id="home")\n'
        'title = label("Hello", id="title", screen=home)\n'
        'pic = image("a.png", id="pic", screen=home)\n'
        'go_btn = button("Go", id="go_btn", screen=home)\n')


def _files(body, theme=''):
    return translate_python_to_android(
        HEAD + 'def go():\n' + body + '\nbutton("x", command=go, screen=home)\n'
        + 'run(start_screen=home%s)\n' % theme)


def _java(body, theme=''):
    files = _files(body, theme)
    assert 'error.txt' not in files, files.get('error.txt', '')[:800]
    return files, files['java/Screen_homeActivity.java']


class ThePhone(unittest.TestCase):

    def test_the_text_changes_inside_the_swap(self):
        files, java = _java('    title.set_value("Saved", animate="slide_up")\n')
        self.assertIn('java/ApkpyMotion.java', files)
        self.assertIn('final String _swapped = String.valueOf("Saved");', java)
        line = next(l for l in java.splitlines() if 'ApkpyMotion.swap(' in l)
        self.assertIn('%dL, 0.35, -8.0, 8.0, 1.0, () -> {' % round(
            motion.duration('visibility') * animate_rules.SWITCH_MOMENTS), line)
        after = java[java.index('ApkpyMotion.swap('):]
        self.assertIn('.setText(String.valueOf(_swapped));', after[:400])

    def test_a_value_that_changes_later_is_final(self):
        _files_, java = _java('    n = 1\n    n = n + 1\n    title.set_value(n, animate="fade")\n')
        self.assertIn('final String _swapped = String.valueOf(', java)

    def test_a_picture(self):
        _files_, java = _java('    pic.set_src("b.png", animate="scale", duration=400)\n')
        self.assertIn(', 400L, 0.35, 0.0, 0.0, 0.92, () -> {', java)
        self.assertIn('_apkpySetImage(R.id.', java)

    def test_motion_none_changes_it_at_once(self):
        _files_, java = _java('    title.set_value("x", animate="fade")\n',
                              ', theme=Theme(motion="none")')
        self.assertIn('ApkpyMotion.swap(findViewById(R.id.', java)
        self.assertRegex(java, r'ApkpyMotion\.swap\(findViewById\(R\.id\.\w+\), 0L,')

    def test_what_it_refuses(self):
        error = _files('    title.set_value("x", animate="spin")\n').get('error.txt', '')
        self.assertIn('U2051', error)
        self.assertIn('is not a way to change content', error)
        kind = _files('    k = "fade"\n    title.set_value("x", animate=k)\n').get('error.txt', '')
        self.assertIn('a word in quotes', kind)

    def test_only_text_and_pictures(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'c = chart(kind="ring", value=4, id="c", screen=home)\n'
            'def go():\n    c.set_value(9, animate="fade")\n'
            'button("x", command=go, screen=home)\nrun(start_screen=home)\n')
        self.assertIn('U2051', files.get('error.txt', ''))

    def test_the_new_text_survives_a_rotation(self):
        # _apkpyRememberText was called and, with no plain set_value in the
        # app, never written: javac stopped on it.
        _files_, java = _java('    title.set_value("x", animate="fade")\n')
        self.assertIn('_apkpyRememberText(R.id.', java)
        self.assertIn('private void _apkpyRememberText(int id)', java)

    def test_without_animate_it_is_the_plain_call(self):
        _files_, java = _java('    title.set_value("x")\n')
        self.assertNotIn('ApkpyMotion.swap', java)


class ThePreviewer(unittest.TestCase):

    BODY = 'home = Screen(id="home")\ntitle = label("Hello", id="title", screen=home)\n'

    def test_the_new_text_comes_in_the_middle(self):
        with Previewed(self.BODY, '') as p:
            title = p.ns['title']
            title.set_value('Saved', animate='fade', duration=300)
            self.assertEqual(title.get_value(), 'Hello')       # still leaving
            p.until(lambda: title.get_value() == 'Saved')
            state = motion_layer.state_of(title)
            self.assertLess(state['values']['opacity'], 1.0)
            p.until(lambda: 'swap' not in state and state['track'] is None)
            self.assertAlmostEqual(state['values']['opacity'], 1.0)
            self.assertIsNone(state['overlay'])

    def test_a_second_change_does_not_lose_the_first(self):
        with Previewed(self.BODY, '') as p:
            title = p.ns['title']
            title.set_value('One', animate='fade', duration=600)
            p.settle(0.03)
            title.set_value('Two', animate='fade', duration=100)
            state = motion_layer.state_of(title)
            self.assertEqual(title.get_value(), 'One')         # put in at once
            p.until(lambda: title.get_value() == 'Two' and 'swap' not in state
                    and state['track'] is None)
            self.assertAlmostEqual(state['values']['opacity'], 1.0)

    def test_stopping_it_leaves_the_new_text(self):
        with Previewed(self.BODY, '') as p:
            title = p.ns['title']
            title.set_value('Saved', animate='slide_up', duration=600)
            p.settle(0.03)
            title.stop_animation()
            state = motion_layer.state_of(title)
            self.assertEqual(title.get_value(), 'Saved')
            self.assertEqual(state['values']['y'], 0.0)
            self.assertEqual(state['values']['opacity'], 1.0)

    def test_several_at_once_each_comes_back_with_its_new_text(self):
        # The photograph is kept while anything moves: the first label to
        # arrive faded back in showing its old words (21-11-2026).
        body = self.BODY + 'other = label("World", id="other", screen=home)\n'
        with Previewed(body, 'title { font-size: 30px; } other { font-size: 30px; }') as p:
            title, other = p.ns['title'], p.ns['other']
            widget = title.widget
            box = (widget.winfo_rootx() - p.app.root.winfo_rootx(),
                   widget.winfo_rooty() - p.app.root.winfo_rooty())
            box += (box[0] + widget.winfo_width(), box[1] + widget.winfo_height())
            before = motion_layer.grab_window(p.app.root).crop(box).tobytes()
            title.set_value('Saved!', animate='fade', duration=500)
            other.set_value('Done', animate='fade', duration=500)
            state = motion_layer.state_of(title)
            p.until(lambda: title.get_value() == 'Saved!' and state['overlay'] is not None)
            picture = state['overlay'].picture
            self.assertNotEqual(picture.convert('RGB').tobytes()[:len(before)], before)

    def test_motion_none_is_at_once(self):
        with mock.patch.object(ui, '_motion_preset', lambda: 'none'):
            with Previewed(self.BODY, '') as p:
                p.ns['title'].set_value('Saved', animate='fade')
                self.assertEqual(p.ns['title'].get_value(), 'Saved')

    def test_an_unknown_word(self):
        with Previewed(self.BODY, '') as p:
            with self.assertRaises(Exception) as caught:
                p.ns['title'].set_value('x', animate='spin')
            self.assertIn('not a way to change content', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
