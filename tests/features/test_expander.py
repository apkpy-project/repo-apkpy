# -*- coding: utf-8 -*-
"""expander(): a title that opens what is under it, with the height moving."""

import unittest
from unittest import mock

from apkpy_lib import expander_rules as rules, ui
from apkpy_lib.core.compiler import translate_python_to_android

from test_real_screens import Previewed

APP = ('from apkpy_lib import *\nhome = Screen(id="home")\n'
       'faq = expander("Refunds", id="faq", screen=home%s)\n'
       'answer = label("Within 30 days.", id="answer", parent=faq)\n'
       '%s'
       'run(start_screen=home%s)\n')


def _files(args='', body='', theme=''):
    return translate_python_to_android(APP % (args, body, theme))


class ThePhone(unittest.TestCase):

    def test_a_head_and_a_body_with_the_answer_in_it(self):
        files = _files()
        self.assertNotIn('error.txt', files)
        self.assertIn('java/ApkpyExpander.java', files)
        xml = files['res/layout/activity_screen_home.xml']
        self.assertIn('ApkpyExpander', xml)
        self.assertLess(xml.index('ApkpyExpander'), xml.index('Within 30 days'))
        java = files['java/Screen_homeActivity.java']
        self.assertRegex(java, r'\(\(ApkpyExpander\) findViewById\(R\.id\.exp1\)\)\.setup\('
                               r'findViewById\(R\.id\.cnt2\), "Refunds", false, %dL, '
                               % rules.time_ms(None))

    def test_it_can_start_open(self):
        java = _files(', expanded=True')['java/Screen_homeActivity.java']
        self.assertIn('"Refunds", true, ', java)

    def test_it_opens_from_a_function_written_above_it(self):
        source = ('from apkpy_lib import *\nhome = Screen(id="home")\n'
                  'def more():\n    faq.toggle()\n'
                  'faq = expander("Refunds", id="faq", screen=home)\n'
                  'button("More", command=more, screen=home)\n'
                  'run(start_screen=home)\n')
        files = translate_python_to_android(source)
        self.assertNotIn('error.txt', files)
        self.assertIn('((ApkpyExpander) findViewById(R.id.exp1)).toggle();',
                      files['java/Screen_homeActivity.java'])

    def test_at_the_top_of_the_file_too(self):
        java = _files(body='faq.expand()\n')['java/Screen_homeActivity.java']
        self.assertIn('((ApkpyExpander) findViewById(R.id.exp1)).expand();', java)

    def test_motion_none_opens_at_once(self):
        java = _files(theme=', theme=Theme(motion="none")')['java/Screen_homeActivity.java']
        self.assertIn('"Refunds", false, 0L, ', java)

    def test_an_app_without_one_has_no_class(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'label("x", screen=home)\nrun(start_screen=home)\n')
        self.assertNotIn('java/ApkpyExpander.java', files)

    def test_what_it_refuses(self):
        self.assertIn('U2054', _files(', expanded=1 > 0').get('error.txt', ''))
        named = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\nname = input\n'
            'faq = expander(name, screen=home)\nrun(start_screen=home)\n')
        self.assertIn('U2054', named.get('error.txt', ''))

    def test_from_another_screen_is_said(self):
        source = ('from apkpy_lib import *\nhome = Screen(id="home")\nother = Screen(id="other")\n'
                  'faq = expander("Refunds", id="faq", screen=home)\n'
                  'def go():\n    faq.toggle()\n'
                  'button("x", command=go, screen=other)\nrun(start_screen=home)\n')
        self.assertIn('another screen', translate_python_to_android(source).get('error.txt', ''))


class ThePreviewer(unittest.TestCase):

    BODY = ('home = Screen(id="home")\n'
            'faq = expander("Refunds", id="faq", screen=home)\n'
            'answer = label("Within 30 days.", id="answer", parent=faq)\n'
            'below = label("Below", id="below", screen=home)\n')

    def _still(self, p, faq):
        p.until(lambda: getattr(faq, '_track', None) is None)
        p.settle(0.05)

    def test_it_starts_closed(self):
        with Previewed(self.BODY, '') as p:
            self.assertFalse(p.ns['answer'].widget.winfo_ismapped())

    def test_it_opens_and_what_is_below_moves(self):
        with Previewed(self.BODY, '') as p:
            faq, below = p.ns['faq'], p.ns['below'].widget
            top = below.winfo_rooty()
            faq.toggle()
            self.assertIsNotNone(faq._track)
            p.settle(0.06)
            self.assertLess(faq._angle, rules.OPEN_ANGLE)
            self._still(p, faq)
            self.assertTrue(p.ns['answer'].widget.winfo_ismapped())
            self.assertEqual(faq._angle, rules.OPEN_ANGLE)
            self.assertGreater(below.winfo_rooty(), top)

    def test_it_closes_back_to_where_it_was(self):
        with Previewed(self.BODY, '') as p:
            faq, below = p.ns['faq'], p.ns['below'].widget
            top = below.winfo_rooty()
            faq.expand()
            self._still(p, faq)
            faq.collapse()
            self._still(p, faq)
            self.assertFalse(p.ns['answer'].widget.winfo_ismapped())
            self.assertEqual(below.winfo_rooty(), top)

    def test_a_tap_on_the_title_opens_it(self):
        with Previewed(self.BODY, '') as p:
            faq = p.ns['faq']
            faq._head['frame'].event_generate('<ButtonRelease-1>', x=5, y=5)
            self.assertTrue(faq._open)
            self._still(p, faq)

    def test_changing_its_mind_half_way(self):
        with Previewed(self.BODY, '') as p:
            faq, below = p.ns['faq'], p.ns['below'].widget
            top = below.winfo_rooty()
            faq.expand()
            p.settle(0.05)
            faq.collapse()
            self._still(p, faq)
            self.assertFalse(faq._open)
            self.assertEqual(below.winfo_rooty(), top)

    def test_expanded_true_is_open_at_once(self):
        body = self.BODY.replace('screen=home)\nanswer', 'screen=home, expanded=True)\nanswer')
        with Previewed(body, '') as p:
            self.assertTrue(p.ns['answer'].widget.winfo_ismapped())
            self.assertEqual(p.ns['faq']._angle, rules.OPEN_ANGLE)

    def test_motion_none_is_at_once(self):
        with mock.patch.object(ui, '_motion_preset', lambda: 'none'):
            with Previewed(self.BODY, '') as p:
                p.ns['faq'].expand()
                self.assertIsNone(getattr(p.ns['faq'], '_track', None))
                p.settle(0.05)
                self.assertTrue(p.ns['answer'].widget.winfo_ismapped())

    def test_a_rounded_box(self):
        css = '#faq { border-radius: 16px; background-color: #FFFFFF; padding: 4px; }'
        with Previewed(self.BODY, css) as p:
            faq = p.ns['faq']
            faq.expand()
            self._still(p, faq)
            self.assertTrue(p.ns['answer'].widget.winfo_ismapped())


class TheRules(unittest.TestCase):

    def test_the_chevron_turns_about_its_middle(self):
        closed = rules.chevron_points(0)
        self.assertEqual(closed[1], (12.0, 15.0))
        turned = rules.chevron_points(180)
        self.assertAlmostEqual(turned[1][1], 9.0)

    def test_the_body_has_its_own_id(self):
        self.assertEqual(rules.body_id('faq'), 'faq_body')
        self.assertIsNone(rules.body_id(None))


if __name__ == '__main__':
    unittest.main()
