# -*- coding: utf-8 -*-
"""transition= and Theme(transition=): one screen replacing another.

The numbers are screen_motion_rules.py's. The phone gets four res/anim files
per kind and ApkpyScreenMotion, the Previewer two photographs composed.
"""

import contextlib
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from apkpy_lib import Theme, motion, screen_motion_rules as rules, ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.features import motion_layer, screen_motion

from test_real_screens import Previewed

ANDROID = '{http://schemas.android.com/apk/res/android}'
KINDS = [kind for kind in motion.SCREEN_TRANSITIONS if kind != 'none']
STILL = {'opacity': 1.0, 'x': 0.0, 'y': 0.0, 'scale': 1.0}


def _app(nav, theme=''):
    return ('from apkpy_lib import *\nhome = Screen(id="home")\ndetail = Screen(id="detail")\n'
            'label("There", id="there", screen=detail)\n'
            'button("Go", id="go", screen=home, command=lambda: on_click_navigate(detail%s))\n'
            'run(start_screen=home%s)\n' % (nav, theme))


def _files(nav, theme=''):
    return translate_python_to_android(_app(nav, theme))


def _built(nav, theme=''):
    files = _files(nav, theme)
    if 'error.txt' in files:
        raise AssertionError(files['error.txt'][:400])
    return files


class TheRules(unittest.TestCase):

    def test_every_kind_is_in_the_table(self):
        self.assertEqual(sorted(KINDS), sorted(rules.KINDS))

    def test_each_screen_starts_or_ends_at_rest(self):
        for kind in KINDS:
            found = rules.parts(kind)
            for part, at in (('enter', 1.0), ('exit', 0.0), ('back_enter', 1.0), ('back_exit', 0.0)):
                values = rules.values_at(found[part], at)
                for name in STILL:
                    self.assertAlmostEqual(values[name], STILL[name], 6, (kind, part, name))

    def test_back_is_the_same_film_played_backwards(self):
        for kind in KINDS:
            found = rules.parts(kind)
            for there, back in (('enter', 'back_exit'), ('exit', 'back_enter')):
                for name, start, end, begin, stop in found[there]:
                    self.assertIn((name, end, start, round(1.0 - stop, 9), round(1.0 - begin, 9)),
                                  [(n, a, b, round(c, 9), round(d, 9))
                                   for n, a, b, c, d in found[back]])

    def test_the_one_opened_is_on_top_both_ways(self):
        found = rules.parts('slide')
        self.assertEqual(rules.layers('slide'), (found['exit'], found['enter']))
        self.assertEqual(rules.layers('slide', back=True), (found['back_enter'], found['back_exit']))

    def test_through_never_shows_both_at_once(self):
        for kind in ('fade_through', 'shared_x', 'shared_y', 'shared_z'):
            found = rules.parts(kind)
            at = rules.THROUGH
            self.assertAlmostEqual(rules.values_at(found['exit'], at)['opacity'], 0.0, 6)
            self.assertAlmostEqual(rules.values_at(found['enter'], at)['opacity'], 0.0, 6)


class ThePhone(unittest.TestCase):

    def test_four_files_for_the_kind_used_and_no_other(self):
        files = _built(', transition="fade_through"')
        anims = sorted(name for name in files if name.startswith('res/anim/apkpy_'))
        self.assertEqual(anims, ['res/anim/apkpy_fade_through_%s.xml' % part
                                 for part in ('back_enter', 'back_exit', 'enter', 'exit')])

    def test_every_kind_is_good_xml_inside_the_time(self):
        ms = motion.duration('screen', 'standard')
        for kind in KINDS:
            files = _built(', transition="%s"' % kind)
            for part in ('enter', 'exit', 'back_enter', 'back_exit'):
                root = ET.fromstring(files['res/anim/apkpy_%s_%s.xml' % (kind, part)])
                self.assertEqual(root.tag, 'set')
                self.assertEqual(root.get(ANDROID + 'interpolator'), motion.android_interpolator())
                # Without it the gap between two screens is black on the phone.
                self.assertEqual(root.get(ANDROID + 'showBackdrop'), 'true')
                self.assertTrue(len(root), (kind, part))
                for child in root:
                    start = int(child.get(ANDROID + 'startOffset', 0))
                    self.assertLessEqual(start + int(child.get(ANDROID + 'duration')), ms + 1)

    def test_a_screen_that_stays_is_held_for_the_whole_time(self):
        files = _built(', transition="fade"')
        root = ET.fromstring(files['res/anim/apkpy_fade_exit.xml'])
        self.assertEqual(root[0].get(ANDROID + 'fromAlpha'), '1')
        self.assertEqual(int(root[0].get(ANDROID + 'duration')), motion.duration('screen', 'standard'))

    def test_the_screen_on_top_asks_for_it(self):
        files = _built(', transition="slide"')
        for name in ('Screen_homeActivity', 'Screen_detailActivity'):
            java = files['java/%s.java' % name]
            # After the layout, or the colour between the screens is unknown.
            self.assertLess(java.index('setContentView(R.layout.'),
                            java.index('ApkpyScreenMotion.arrived(this);'))
            self.assertIn('ApkpyScreenMotion.closing(this);', java)
        helper = files['java/ApkpyScreenMotion.java']
        self.assertIn('OVERRIDE_TRANSITION_OPEN', helper)
        self.assertIn('OVERRIDE_TRANSITION_CLOSE', helper)

    def test_the_old_call_on_the_screen_below_is_gone(self):
        java = _built(', transition="slide"')['java/Screen_homeActivity.java']
        self.assertNotIn('overrideActivityTransition', java)
        self.assertNotIn('overridePendingTransition(R.anim', java)
        self.assertIn('ApkpyScreenMotion.open(Screen_homeActivity.this, ', java)

    def test_the_theme_says_for_the_whole_app(self):
        files = _built('', ', theme=Theme(transition="shared_x")')
        self.assertIn('R.anim.apkpy_shared_x_enter', files['java/Screen_homeActivity.java'])
        self.assertIn('res/anim/apkpy_shared_x_back_exit.xml', files)

    def test_one_navigation_can_say_otherwise(self):
        files = _built(', transition="zoom"', ', theme=Theme(transition="fade")')
        self.assertIn('R.anim.apkpy_zoom_enter', files['java/Screen_homeActivity.java'])
        self.assertNotIn('res/anim/apkpy_fade_enter.xml', files)

    def test_none_on_a_navigation_beats_the_theme(self):
        files = _built(', transition="none"', ', theme=Theme(transition="fade")')
        self.assertNotIn('ApkpyScreenMotion', files['java/Screen_homeActivity.java'])
        self.assertNotIn('java/ApkpyScreenMotion.java', files)

    def test_motion_none_plays_nothing(self):
        files = _built(', transition="slide"', ', theme=Theme(motion="none")')
        self.assertNotIn('ApkpyScreenMotion', files['java/Screen_homeActivity.java'])
        self.assertFalse([name for name in files if name.startswith('res/anim/apkpy_slide')])

    def test_the_length_follows_the_theme(self):
        files = _built(', transition="slide"', ', theme=Theme(motion="expressive")')
        root = ET.fromstring(files['res/anim/apkpy_slide_enter.xml'])
        self.assertEqual(int(root[0].get(ANDROID + 'duration')), motion.duration('screen', 'expressive'))

    def test_what_it_refuses(self):
        for nav in (', transition="spin"', ', transition=which'):
            files = translate_python_to_android(
                'which = "slide"\n' + _app(nav))
            self.assertIn('U2055', files.get('error.txt', ''), nav)


class TheTheme(unittest.TestCase):

    def test_the_default_changes_nothing(self):
        self.assertEqual(Theme().transition, 'none')

    def test_light_and_dark_keep_it(self):
        self.assertEqual(Theme(transition='zoom').counterpart().transition, 'zoom')

    def test_a_kind_that_does_not_exist(self):
        with self.assertRaises(ValueError):
            Theme(transition='spin')


class ThePreviewer(unittest.TestCase):

    BODY = ('home = Screen(id="home")\ndetail = Screen(id="detail")\nother = Screen(id="other")\n'
            'label("Here", id="here", screen=home)\nlabel("There", id="there", screen=detail)\n'
            'label("Elsewhere", id="far", screen=other)\n')

    @contextlib.contextmanager
    def _themed(self, args):
        # run() would open the window's loop; the Theme is declared by hand,
        # and put back, or it moves every Previewer test after this one.
        saved = (ui._active_theme, ui._declared_theme[0])
        body = ('from apkpy_lib import ui as _ui\n_theme = Theme(%s)\n'
                '_ui._active_theme = _theme\n_ui._declared_theme[0] = _theme\n' % args)
        try:
            with Previewed(body + self.BODY, '') as p:
                yield p
        finally:
            ui._active_theme, ui._declared_theme[0] = saved

    def _still(self, p):
        p.until(lambda: not screen_motion.running(p.app))
        self.assertFalse(screen_motion.running(p.app))

    def test_it_plays_and_leaves_nothing_behind(self):
        with Previewed(self.BODY, '') as p:
            p.app.render_screen(p.ns['detail'], transition='fade')
            moving = p.app._screen_motion
            self.assertEqual((moving.kind, moving.back), ('fade', False))
            cover = moving.cover
            self.assertTrue(cover.winfo_exists())
            self._still(p)
            self.assertFalse(cover.winfo_exists())
            self.assertIs(p.app._active_screen, p.ns['detail'])

    def test_the_new_screen_is_really_in_the_second_picture(self):
        with Previewed(self.BODY, 'Screen#detail { background: #102030; }') as p:
            p.app.render_screen(p.ns['detail'], transition='fade')
            moving = p.app._screen_motion
            self.assertNotEqual(moving.old.tobytes(), moving.new.tobytes())
            start, end = moving.frame_at(0), moving.frame_at(moving.ms)
            self.assertEqual(start.convert('RGB').tobytes(), moving.old.convert('RGB').tobytes())
            self.assertEqual(end.convert('RGB').tobytes(), moving.new.convert('RGB').tobytes())
            self._still(p)

    def test_back_plays_what_opened_it_the_other_way(self):
        with Previewed(self.BODY, '') as p:
            p.app.render_screen(p.ns['detail'], transition='shared_x')
            self._still(p)
            p.app.go_back()
            moving = p.app._screen_motion
            self.assertEqual((moving.kind, moving.back), ('shared_x', True))
            self._still(p)
            self.assertIs(p.app._active_screen, p.ns['home'])

    def test_a_second_navigation_ends_the_first(self):
        with Previewed(self.BODY, '') as p:
            p.app.render_screen(p.ns['detail'], transition='slide')
            first = p.app._screen_motion
            p.app.render_screen(p.ns['other'], transition='slide')
            self.assertIsNot(p.app._screen_motion, first)
            self.assertIsNone(first.cover)
            self._still(p)
            self.assertIs(p.app._active_screen, p.ns['other'])

    def test_drawing_the_same_screen_again_is_no_movement(self):
        with Previewed(self.BODY, '') as p:
            p.app.render_screen(p.ns['home'], transition='slide')
            self.assertFalse(screen_motion.running(p.app))

    def test_no_transition_no_cover(self):
        with Previewed(self.BODY, '') as p:
            p.app.render_screen(p.ns['detail'])
            self.assertFalse(screen_motion.running(p.app))

    def test_motion_none_plays_nothing(self):
        with self._themed('motion="none"') as p:
            p.app.render_screen(p.ns['detail'], transition='slide')
            self.assertFalse(screen_motion.running(p.app))

    def test_the_theme_is_what_a_plain_navigation_plays(self):
        with self._themed('transition="zoom"') as p:
            ui.on_click_navigate(p.ns['detail'])
            self.assertEqual(p.app._screen_motion.kind, 'zoom')
            self._still(p)


HERO_APP = """from apkpy_lib import *
home = Screen(id="home")
detail = Screen(id="detail")
image("a.png", id="small", hero="cover", screen=home)
button("Go", id="go", screen=home, command=lambda: on_click_navigate(detail%s))
image("a.png", id="big", hero="cover", screen=detail)
button("Back", id="bk", screen=detail, command=lambda: back())
run(start_screen=home%s)
"""

ROW_APP = """from apkpy_lib import *
home = Screen(id="home")
album = Screen(id="album")
def open_album(item):
    on_click_navigate(album)
def song(row):
    image("{pic}", id="pic", hero="art", parent=row)
    label("{title}", id="name", parent=row)
virtual_collection([{"title": "One", "pic": "a.png"}, {"title": "Two", "pic": "b.png"}],
                   row=song, id="songs", on_click=open_album, screen=home)
image("a.png", id="big", hero="art", screen=album)
run(start_screen=home)
"""


class TheHeroOnThePhone(unittest.TestCase):

    def test_both_screens_are_named_and_the_navigation_flies(self):
        files = translate_python_to_android(HERO_APP % ('', ''))
        self.assertNotIn('error.txt', files)
        home, detail = files['java/Screen_homeActivity.java'], files['java/Screen_detailActivity.java']
        for java in (home, detail):
            self.assertIn('.setTransitionName("apkpy_hero_cover");', java)
            self.assertIn('requestFeature(android.view.Window.FEATURE_ACTIVITY_TRANSITIONS)', java)
            self.assertLess(java.index('requestFeature('), java.index('super.onCreate('))
        self.assertIn('ApkpyScreenMotion.hero(Screen_homeActivity.this, ', home)
        self.assertIn('"apkpy_hero_cover"', home)

    def test_back_lets_it_fly_home(self):
        java = translate_python_to_android(HERO_APP % ('', ''))['java/Screen_detailActivity.java']
        self.assertIn('finishAfterTransition();', java)

    def test_a_name_on_one_screen_alone_changes_nothing(self):
        source = HERO_APP.replace('hero="cover", screen=detail', 'screen=detail') % ('', '')
        files = translate_python_to_android(source)
        self.assertNotIn('error.txt', files)
        self.assertNotIn('java/ApkpyScreenMotion.java', files)
        self.assertNotIn('requestFeature(android.view.Window.FEATURE_ACTIVITY',
                         files['java/Screen_homeActivity.java'])

    def test_motion_none_has_no_flight(self):
        files = translate_python_to_android(HERO_APP % ('', ', theme=Theme(motion="none")'))
        self.assertNotIn('java/ApkpyScreenMotion.java', files)
        self.assertNotIn('ApkpyScreenMotion', files['java/Screen_homeActivity.java'])

    def test_with_no_hero_on_screen_it_falls_back_to_its_transition(self):
        java = translate_python_to_android(
            HERO_APP % (', transition="slide"', ''))['java/Screen_homeActivity.java']
        at = java.index('ApkpyScreenMotion.hero(')
        self.assertLess(at, java.index('ApkpyScreenMotion.open(', at))

    def test_a_row_has_a_name_of_its_own_and_says_it_was_tapped(self):
        files = translate_python_to_android(ROW_APP)
        self.assertNotIn('error.txt', files)
        java = files['java/Screen_homeActivity.java']
        self.assertIn('view.setTransitionName(value + ":" + position);', java)
        self.assertIn('ApkpyScreenMotion.tapped(holder.itemView);', java)

    def test_rows_of_an_app_with_no_hero_are_as_they_were(self):
        java = translate_python_to_android(
            ROW_APP.replace(' hero="art",', ''))['java/Screen_homeActivity.java']
        self.assertNotIn('setTransitionName', java)
        self.assertNotIn('ApkpyScreenMotion', java)

    def test_an_avatar_stays_round_at_every_size_on_the_way(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'avatar("a.png", size=56, id="face", hero="face", screen=home, describe="x")\n'
            'detail = Screen(id="detail")\n'
            'avatar("a.png", size=160, id="big", hero="face", screen=detail, describe="x")\n'
            'run(start_screen=home)\n')
        shapes = files['res/values/image_shapes.xml']
        self.assertEqual(shapes.count('<item name="cornerSize">50%</item>'), 2)

    def test_what_it_refuses(self):
        for hero in ('"has space"', 'which', '7'):
            files = translate_python_to_android(
                'which = "a"\n' + HERO_APP.replace('"cover"', hero, 1) % ('', ''))
            self.assertIn('U2055', files.get('error.txt', ''), hero)

    def test_a_label_has_no_hero(self):
        files = translate_python_to_android(HERO_APP.replace(
            'button("Go", id="go", screen=home,',
            'label("x", hero="cover", screen=home)\nbutton("Go", id="go", screen=home,') % ('', ''))
        self.assertIn('hero', files.get('error.txt', ''))


class TheHeroInThePreviewer(unittest.TestCase):

    BODY = ('home = Screen(id="home")\ndetail = Screen(id="detail")\n'
            'small = container(id="small", hero="cover", screen=home)\n'
            'big = container(id="big", hero="cover", screen=detail)\n')
    CSS = ('small { background-color: #FF0000; width: 80px; height: 80px; }\n'
           'big { background-color: #FF0000; width: 300px; height: 200px; margin-top: 200px; }\n')

    def _still(self, p):
        p.until(lambda: not screen_motion.running(p.app))

    def test_it_flies_from_one_place_to_the_other(self):
        with Previewed(self.BODY, self.CSS) as p:
            p.app.render_screen(p.ns['detail'])
            moving = p.app._screen_motion
            self.assertEqual(moving.kind, rules.HERO_KIND)
            self.assertEqual(len(moving.flights), 1)
            flight = moving.flights[0]
            self.assertEqual(flight['start'][2:], (80, 80))
            self.assertEqual(flight['end'][2:], (300, 200))
            middle = rules.hero_box(flight['start'], flight['end'], 0.5)
            self.assertTrue(80 < middle[2] < 300)
            frame = moving.frame_at(moving.ms / 2).convert('RGB')
            x, y = int(middle[0] + middle[2] / 2), int(middle[1] + middle[3] / 2)
            self.assertEqual(frame.getpixel((x, y)), (255, 0, 0))
            self._still(p)

    def test_back_takes_it_home(self):
        with Previewed(self.BODY, self.CSS) as p:
            p.app.render_screen(p.ns['detail'])
            self._still(p)
            p.app.go_back()
            moving = p.app._screen_motion
            self.assertTrue(moving.back)
            self.assertEqual(len(moving.flights), 1)
            self.assertEqual(moving.flights[0]['start'][2:], (300, 200))
            self.assertEqual(moving.flights[0]['end'][2:], (80, 80))
            self._still(p)

    def test_its_place_is_empty_while_it_flies(self):
        with Previewed(self.BODY, self.CSS) as p:
            p.app.render_screen(p.ns['detail'])
            moving = p.app._screen_motion
            x, y, w, h = moving.flights[0]['start']
            self.assertNotEqual(moving.old.convert('RGB').getpixel((x + w // 2, y + h // 2)),
                                (255, 0, 0))
            self._still(p)

    def test_many_rows_only_the_one_under_the_finger(self):
        body = ('home = Screen(id="home")\ndetail = Screen(id="detail")\n'
                'def row(r):\n    container(id="cell", hero="art", parent=r)\n'
                'virtual_collection([{"a": 1}, {"a": 2}, {"a": 3}], row=row, id="rows", screen=home)\n'
                'big = container(id="big", hero="art", screen=detail)\n')
        css = ('cell { background-color: #00FF00; height: 60px; }\n'
               'big { background-color: #00FF00; height: 200px; }\n')
        with Previewed(body, css) as p:
            widgets = [motion_layer.outer_of(c) for c in p.app._hero_widgets['art']]
            widgets = [w for w in widgets if w.winfo_ismapped()]
            self.assertGreaterEqual(len(widgets), 2)
            second = widgets[1]
            at = (second.winfo_rootx() + 5, second.winfo_rooty() + 5)
            top = max(0, p.app.body.winfo_rooty() - p.app.root.winfo_rooty())
            expected = second.winfo_rooty() - p.app.root.winfo_rooty() - top
            with mock.patch.object(screen_motion, '_pointer', lambda root: at):
                p.app.render_screen(p.ns['detail'])
            moving = p.app._screen_motion
            self.assertEqual(len(moving.flights), 1)
            self.assertEqual(moving.flights[0]['start'][1], expected)
            self._still(p)

    def test_a_name_that_is_not_one(self):
        with self.assertRaises(Exception) as caught:
            rules.hero_name('has space')
        self.assertIn('not a name', str(caught.exception))


class AnEmptyBoxOfAFixedWidth(unittest.TestCase):
    """It was 1px wide in the Previewer and layout_width wide on the phone."""

    def _width(self, css):
        with Previewed('home = Screen(id="home")\nbox = container(id="box", screen=home)\n', css) as p:
            return motion_layer.outer_of(p.ns['box']).winfo_width()

    def test_it_is_as_wide_as_it_says(self):
        self.assertEqual(self._width('box { width: 80px; height: 40px; background-color: #F00; }'), 80)

    def test_with_padding_the_width_still_includes_it(self):
        self.assertEqual(self._width('box { width: 80px; height: 40px; padding: 10px; }'), 80)

    def test_rounded_too(self):
        self.assertEqual(self._width('box { width: 80px; height: 40px; border-radius: 8px; '
                                     'background-color: #F00; }'), 80)


if __name__ == '__main__':
    unittest.main()
