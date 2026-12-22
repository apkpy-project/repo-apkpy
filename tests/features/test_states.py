# -*- coding: utf-8 -*-
"""disable(), enable() and the states a component is in by itself.

    send.disable()
    send:disabled { background-color: #E7E0EC; color: #9E9AA5; }
    card:pressed  { background-color: #EDE7F6; }
    inputs:focus  { border-color: #6750A4; }

The phone gets setEnabled on the view and everything in it, a selector with a
``state_enabled="false"`` item and a colour list on a card. The Previewer
draws the same block, stops answering, and paints the pressed colour in place.
"""

import tkinter as tk
import unittest

from apkpy_lib import state_rules, theme
from apkpy_lib.core.compiler import translate_python_to_android

from test_real_screens import Previewed

APP = '''from apkpy_lib import Screen, button, card, container, inputs, label, run
home = Screen(id="home")


def check(text):
    if text:
        send.enable()
    else:
        send.disable()


def noop():
    send.enable()


name = inputs(placeholder="Name", id="name", on_change=check, screen=home)
send = button("Send", id="send", screen=home)
plain = button("Plain", id="plain", command=noop, screen=home)
box = card(id="pick", on_click=noop, screen=home)
label("Pick me", parent=box)
send.disable()
style = """
send {
    background-color: #6750A4;
    color: #FFFFFF;
    border-radius: 20px;
}
send:disabled {
    background-color: #E7E0EC;
    color: #9E9AA5;
}
card:pressed {
    background-color: #EDE7F6;
}
inputs {
    border-color: #79747E;
    border-width: 1px;
}
inputs:focus {
    border-color: #6750A4;
}
"""
run(start_screen=home)
'''


class TheRules(unittest.TestCase):

    STYLES = {'card:disabled': {'opacity': '0.5'}, 'send:disabled': {'color': '#111111'}}

    def test_opacity_while_disabled(self):
        self.assertEqual(state_rules.disabled_opacity({}, 'button', 'x'), 0.38)
        self.assertEqual(state_rules.disabled_opacity(self.STYLES, 'card', 'a'), 0.5)
        # A block that says nothing of opacity leaves the component's own.
        self.assertIsNone(state_rules.disabled_opacity(self.STYLES, 'button', 'send'))

    def test_the_id_beats_the_type(self):
        styles = {'card:pressed': {'background-color': '#111111'},
                  'one:pressed': {'background-color': '#222222'},
                  'two': {'pressed-color': '#333333'}}
        self.assertEqual(theme.component_style(styles, 'card', 'one')['pressed-color'], '#222222')
        self.assertEqual(theme.component_style(styles, 'card', 'two')['pressed-color'], '#333333')
        self.assertEqual(theme.component_style(styles, 'card', 'x')['pressed-color'], '#111111')

    def test_focus_is_the_focus_border(self):
        styles = {'inputs:focus': {'border-color': '#6750A4'}}
        self.assertEqual(theme.component_style(styles, 'inputs', 'n')['focus-border-color'],
                         '#6750A4')

    def test_the_press_fades_by_the_theme_or_its_transition(self):
        self.assertEqual(state_rules.press_fade_ms({}, 'standard'), 90)
        self.assertEqual(state_rules.press_fade_ms({}, 'none'), 0)
        self.assertEqual(state_rules.press_fade_ms(
            {'transition': 'background-color 200ms'}, 'standard'), 200)


class ThePhone(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.files = translate_python_to_android(APP)
        assert 'error.txt' not in cls.files, cls.files.get('error.txt', '')[:800]
        cls.java = cls.files['java/Screen_homeActivity.java']

    def test_one_call_each(self):
        self.assertIn('_apkpyEnable(R.id.btn1, true);', self.java)
        self.assertIn('_apkpyEnable(R.id.btn1, false);', self.java)

    def test_everything_inside_goes_with_it(self):
        self.assertIn('_apkpyEnableTree(group.getChildAt(i), on);', self.java)

    def test_its_block_says_the_look(self):
        self.assertIn('if (id == R.id.btn1) { dim = -1.0f; text = "#9E9AA5"; }', self.java)
        drawable = self.files['res/drawable/send_shape.xml']
        off = drawable.index('state_enabled="false"')
        self.assertLess(off, drawable.index('<item>'))
        self.assertIn('#E7E0EC', drawable)

    def test_a_card_wears_a_colour_list(self):
        layout = self.files['res/layout/activity_screen_home.xml']
        self.assertIn('app:cardBackgroundColor="@color/apkpy_home_pick_states"', layout)
        colours = self.files['res/color/apkpy_home_pick_states.xml']
        self.assertIn('android:state_pressed="true" android:color="#EDE7F6"', colours)

    def test_focus_draws_the_border(self):
        drawable = self.files['res/drawable/name_shape.xml']
        self.assertIn('state_focused="true"', drawable)
        self.assertIn('android:color="#6750A4"', drawable)

    def test_without_the_call_nothing_ships(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'button("x", screen=home)\nrun(start_screen=home)\n')
        self.assertNotIn('_apkpyEnable', files['java/Screen_homeActivity.java'])

    def test_a_list_method_stays_a_list_method(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'class Door:\n    def disable(self):\n        return 1\n'
            'def go():\n    d = Door()\n    d.disable()\n'
            'button("x", command=go, screen=home)\nrun(start_screen=home)\n')
        self.assertNotIn('_apkpyEnable', files.get('java/Screen_homeActivity.java', ''))

    def test_it_takes_nothing(self):
        files = translate_python_to_android(APP.replace('send.disable()\nstyle', 'send.disable(1)\nstyle'))
        self.assertIn('U2052', files.get('error.txt', ''))

    def test_at_the_top_of_the_file(self):
        # Left out of the Java without a word until 21-11-2026, and so were
        # animate(), the gestures and count_to().
        on_create = self.java.split('protected void onCreate')[1].split('\n    }\n')[0]
        self.assertIn('_apkpyEnable(R.id.btn1, false);', on_create)
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'title = label("Hi", id="title", screen=home)\n'
            'total = label("0", id="total", screen=home)\n'
            'title.fade_in()\ntotal.count_to(40)\nrun(start_screen=home)\n')
        self.assertNotIn('error.txt', files)
        java = files['java/Screen_homeActivity.java']
        self.assertIn('ApkpyMotion.to(', java)
        self.assertIn('ApkpyMotion.count(', java)

    def test_on_change_without_a_parameter_is_said(self):
        # It reached javac as "cannot be applied to given types".
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'def check():\n    pass\n'
            'inputs(id="name", on_change=check, screen=home)\nrun(start_screen=home)\n')
        self.assertIn('U2053', files.get('error.txt', ''))
        self.assertIn('def check(text):', files.get('error.txt', ''))

    def test_from_another_screen(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\nother = Screen(id="other")\n'
            'send = button("Send", id="send", screen=other)\n'
            'def go():\n    send.disable()\n'
            'button("x", command=go, screen=home)\nrun(start_screen=home)\n')
        self.assertIn('ApkpyPending.put("other", "send:enabled", String.valueOf("0"));',
                      files['java/Screen_homeActivity.java'])
        self.assertIn('ApkpyPending.take("other", "send:enabled")',
                      files['java/Screen_otherActivity.java'])


class PressAndHaptic(unittest.TestCase):

    APP = ('from apkpy_lib import *\nhome = Screen(id="home")\n'
           'def go():\n    pass\n'
           'button("Go", id="go", command=go, screen=home)\n'
           'button("No", id="no", command=go, screen=home)\n'
           'style = """\ngo {\n    press: scale;\n    haptic: tick;\n}\n"""\n'
           'run(start_screen=home%s)\n')

    def test_scale_is_an_animator_on_that_button(self):
        files = translate_python_to_android(self.APP % '')
        layout = files['res/layout/activity_screen_home.xml']
        self.assertEqual(layout.count('android:stateListAnimator="@animator/apkpy_press_scale"'), 1)
        animator = files['res/animator/apkpy_press_scale.xml']
        self.assertIn('android:state_pressed="true"', animator)
        self.assertEqual(animator.count('android:valueTo="%s"' % state_rules.PRESS_SCALE), 2)
        self.assertIn('android:duration="90"', animator)

    def test_tick_lands_with_the_finger(self):
        files = translate_python_to_android(self.APP % '')
        java = files['java/Screen_homeActivity.java']
        self.assertEqual(java.count('_apkpyTick(R.id.'), 1)
        self.assertIn('HapticFeedbackConstants.CLOCK_TICK', java)
        self.assertIn('touched.isEnabled() && touched.isClickable()', java)

    def test_motion_none_has_no_scale(self):
        files = translate_python_to_android(self.APP % ', theme=Theme(motion="none")')
        self.assertNotIn('res/animator/apkpy_press_scale.xml', files)
        self.assertNotIn('stateListAnimator', files['res/layout/activity_screen_home.xml'])

    def test_nothing_ships_without_them(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'button("x", screen=home)\nrun(start_screen=home)\n')
        self.assertNotIn('res/animator/apkpy_press_scale.xml', files)
        self.assertNotIn('_apkpyTick', files['java/Screen_homeActivity.java'])


BODY = ('home = Screen(id="home")\n'
        'TAPS = []\n'
        'def tapped():\n    TAPS.append(1)\n'
        'send = button("Send", id="send", command=tapped, screen=home)\n'
        'name = inputs(placeholder="Name", id="name", screen=home)\n'
        'box = container(id="box", on_click=tapped, screen=home)\n'
        'inside = button("Inside", id="inside", command=tapped, parent=box)\n'
        'tile = card(id="tile", on_click=tapped, screen=home)\n'
        'label("Tile", id="tile_text", parent=tile)\n')
CSS = ('send { background-color: #6750A4; color: #FFFFFF; }\n'
       'send:disabled { background-color: #E7E0EC; color: #9E9AA5; }\n'
       'box { height: 60px; background-color: #FFFFFF; }\n'
       'tile { background-color: #FFFFFF; border-radius: 12px; padding: 12px; }\n'
       'tile:pressed { background-color: #EDE7F6; }\n')


def _tap(widget, p):
    widget.event_generate('<ButtonPress-1>', x=3, y=3)
    widget.event_generate('<ButtonRelease-1>', x=3, y=3)
    p.settle(0.05)


class ThePreviewer(unittest.TestCase):

    def test_a_disabled_button_does_not_answer(self):
        with Previewed(BODY, CSS) as p:
            _tap(p.ns['send'].widget, p)
            self.assertEqual(len(p.ns['TAPS']), 1)
            p.ns['send'].disable()
            p.settle(0.05)
            _tap(p.ns['send'].widget, p)
            self.assertEqual(len(p.ns['TAPS']), 1)
            p.ns['send'].enable()
            p.settle(0.05)
            _tap(p.ns['send'].widget, p)
            self.assertEqual(len(p.ns['TAPS']), 2)

    def test_what_is_inside_goes_with_it(self):
        with Previewed(BODY, CSS) as p:
            p.ns['box'].disable()
            p.settle(0.05)
            _tap(p.ns['inside'].widget, p)
            _tap(p.ns['box'].widget, p)
            self.assertEqual(p.ns['TAPS'], [])

    def test_what_was_typed_stays(self):
        with Previewed(BODY, CSS) as p:
            p.ns['name'].set_value('Ana')
            p.ns['name'].disable()
            p.settle(0.05)
            self.assertEqual(p.ns['name'].get_value(), 'Ana')
            p.ns['name'].set_value('Rui')
            self.assertEqual(p.ns['name'].get_value(), 'Rui')
            p.ns['name'].enable()
            p.settle(0.05)
            self.assertEqual(p.ns['name'].get_value(), 'Rui')

    def test_its_block_is_drawn_and_goes_away(self):
        from apkpy_lib import ui
        with Previewed(BODY, CSS) as p:
            send = p.ns['send']
            send.disable()
            style = ui._merge_with_body('send', 'button', None, row_variant=ui._auto_state(send))
            self.assertEqual(style['background-color'], '#E7E0EC')
            send.enable()
            self.assertIsNone(ui._auto_state(send))

    def test_disabled_before_the_first_draw(self):
        with Previewed(BODY + 'send.disable()\n', CSS) as p:
            _tap(p.ns['send'].widget, p)
            self.assertEqual(p.ns['TAPS'], [])

    def test_a_state_set_while_disabled_stays_disabled(self):
        from apkpy_lib import ui
        with Previewed(BODY, CSS + 'box:chosen { background-color: #FFD8E4; }\n') as p:
            box = p.ns['box']
            box.disable()
            box.set_state('chosen')
            p.settle(0.05)
            self.assertIsNotNone(ui._auto_state(box))
            box.enable()
            self.assertEqual(box._apkpy_state, 'chosen')

    def test_a_pressed_card_changes_colour_and_still_taps(self):
        with Previewed(BODY, CSS) as p:
            frame = p.ns['tile'].widget
            before = frame.cget('bg').lower()
            frame.event_generate('<ButtonPress-1>', x=3, y=3)
            p.settle(0.03)
            self.assertEqual(frame.cget('bg').lower(), '#ede7f6')
            self.assertTrue(frame.winfo_exists())       # drawn in place
            frame.event_generate('<ButtonRelease-1>', x=3, y=3)
            p.settle(0.05)
            self.assertEqual(frame.cget('bg').lower(), before)
            self.assertEqual(len(p.ns['TAPS']), 1)

    def test_a_field_without_padding_keeps_its_right_border(self):
        css = 'name { border-color: #79747E; border-width: 1px; border-radius: 8px; }\n'
        with Previewed(BODY, css) as p:
            entry = p.ns['name'].widget
            canvas = entry.master
            right = entry.winfo_x() + entry.winfo_width()
            self.assertLessEqual(right, canvas.winfo_width() - 8)

    def test_without_a_pressed_colour_it_shows_the_state_layer(self):
        # Material's state layer, which the phone draws as a ripple: the box's
        # text colour at 12% over it, and its own colour back on release.
        with Previewed(BODY, CSS) as p:
            frame = p.ns['box'].widget
            before = frame.cget('bg').lower()
            frame.event_generate('<ButtonPress-1>', x=3, y=3)
            p.settle(0.03)
            self.assertNotEqual(frame.cget('bg').lower(), before)
            frame.event_generate('<ButtonRelease-1>', x=3, y=3)
            p.settle(0.05)
            self.assertEqual(frame.cget('bg').lower(), before)
            self.assertEqual(len(p.ns['TAPS']), 1)

    def test_press_none_paints_nothing(self):
        with Previewed(BODY, CSS + 'box { press: none; }' + chr(10)) as p:
            frame = p.ns['box'].widget
            before = frame.cget('bg').lower()
            frame.event_generate('<ButtonPress-1>', x=3, y=3)
            p.settle(0.03)
            self.assertEqual(frame.cget('bg').lower(), before)
            frame.event_generate('<ButtonRelease-1>', x=3, y=3)


if __name__ == '__main__':
    unittest.main()
