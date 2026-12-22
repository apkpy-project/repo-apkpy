# -*- coding: utf-8 -*-
"""What an app that names no colour and no size looks like under Material 3.

Both bars of an app with no Theme() were a navy fallback from before Material 3,
and a button with a variant stood shorter than the plain one beside it. These
are the two places where "the default" was still the old one.
"""

import re
import unittest

from apkpy_lib import ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.theme import (
    NAV_FALLBACK, Theme, app_bar_colors, button_touch_band,
    button_variant_style, nav_colors,
)


def layout_of(body, css=''):
    source = (
        'from apkpy_lib import Screen, button, run\n'
        'h = Screen(id="h")\n'
        + body +
        'run(start_screen=h)\n'
        'style = """\n' + css + '\n"""\n'
    )
    files = translate_python_to_android(source)
    return next(text for path, text in files.items()
                if path.endswith('.xml') and '/layout/' in path and '<Button' in text)


def button_block(xml):
    return re.search(r'<Button.*?/>', xml, re.S).group(0)


class BarsWithNoTheme(unittest.TestCase):

    def setUp(self):
        self.tokens = Theme().tokens

    def test_the_app_bar_is_the_material_surface(self):
        self.assertEqual(app_bar_colors({}),
                         (self.tokens['surface'], self.tokens['text']))

    def test_the_bottom_bar_is_the_material_surface(self):
        bar, active, inactive, _pill = nav_colors({})
        self.assertEqual(bar, self.tokens['surface'])
        self.assertEqual(active, self.tokens['primary'])
        self.assertEqual(inactive, self.tokens['text_secondary'])

    def test_a_bar_colour_of_its_own_keeps_the_neutral_items(self):
        bar, active, inactive, _pill = nav_colors({}, '#102030')
        self.assertEqual(bar, NAV_FALLBACK['surface'])
        self.assertEqual(active, NAV_FALLBACK['primary'])
        self.assertEqual(inactive, NAV_FALLBACK['text_secondary'])

    def test_an_app_bar_of_its_own_gets_a_title_that_reads(self):
        def brightness(colour):
            return sum(int(colour[i:i + 2], 16) for i in (1, 3, 5)) / 3
        self.assertGreater(brightness(app_bar_colors({}, '#102030')[1]), 200)
        self.assertLess(brightness(app_bar_colors({}, '#FAFAFA')[1]), 60)

    def test_a_theme_still_decides(self):
        tokens = Theme(mode='dark').tokens
        self.assertEqual(app_bar_colors(tokens),
                         (tokens['surface'], tokens['text']))
        self.assertEqual(nav_colors(tokens)[0], tokens['surface'])


class VariantButtonHeight(unittest.TestCase):

    def test_every_variant_but_the_icon_is_40_tall(self):
        for variant in ('filled', 'outlined', 'tonal', 'text', 'danger'):
            self.assertEqual(button_variant_style({}, variant)['min-height'],
                             '40px', variant)
        self.assertNotIn('min-height', button_variant_style({}, 'icon'))

    def test_the_stylesheet_can_change_it(self):
        styles = {'button:tonal': {'min-height': '56px'}}
        self.assertEqual(button_variant_style(styles, 'tonal')['min-height'], '56px')

    def _drawn(self, variant, css=None):
        import tkinter as tk
        try:
            app = ui.AppPreview.__new__(ui.AppPreview)
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        root.withdraw()
        drawn = {}

        def keep(self_, *a, **kw):
            drawn.update(kw)
            return tk.Canvas(root)

        saved = dict(ui.global_styles)
        original = ui.AppPreview._draw_material_button
        proxy = ui._app
        try:
            ui.global_styles.clear()
            ui.global_styles.update(css or {})
            ui.AppPreview._draw_material_button = keep
            # It reads ui._app.root, and the proxy would build a real window.
            ui._app = type('App', (), {'root': root})()
            app.root = root
            comp = ui.ComponentDef('button', text='Go', comp_id='go', variant=variant)
            ui.AppPreview._render_button(app, comp, root, False, None, '#FFFFFF')
        finally:
            ui.AppPreview._draw_material_button = original
            ui._app = proxy
            ui.global_styles.clear()
            ui.global_styles.update(saved)
            root.destroy()
        return drawn

    def test_the_previewer_fill_is_the_min_height(self):
        # The canvas draws its fill a pixel in from each edge: 42 for a 40 fill.
        drawn = self._drawn('outlined')
        self.assertEqual(drawn['min_height'], 42)
        self.assertTrue(drawn['touch_band'])

    def test_under_a_theme_the_plain_button_is_the_same_height(self):
        themed = {'__theme__': Theme().tokens,
                  'button': {'background-color': '#6750A4', 'min-height': '40px'}}
        drawn = self._drawn(None, themed)
        self.assertEqual(drawn['min_height'], 42)
        self.assertFalse(drawn['touch_band'])

    def test_under_a_theme_the_gap_spaces_the_variants(self):
        self.assertFalse(button_touch_band('outlined', {}, themed=True))
        self.assertFalse(self._drawn('outlined', {'__theme__': Theme().tokens})['touch_band'])
        source = ('from apkpy_lib import *\n'
                  'h = Screen(id="h")\n'
                  'button("A", variant="outlined", screen=h)\n'
                  'run(start_screen=h, theme=Theme())\n')
        xml = translate_python_to_android(source)['res/layout/activity_screen_h.xml']
        self.assertNotIn('android:layout_marginTop="4dp"', button_block(xml))

    def test_a_plain_buttons_own_min_height_is_left_alone(self):
        drawn = self._drawn(None, {'button': {'background-color': '#102030',
                                              'min-height': '56px'}})
        self.assertEqual(drawn['min_height'], 56)
        self.assertFalse(drawn['touch_band'])

    def test_a_variant_takes_up_the_plain_buttons_48(self):
        self.assertTrue(button_touch_band('outlined', {}))
        self.assertFalse(button_touch_band(None, {}))
        self.assertFalse(button_touch_band('icon', {}))
        for key in ('margin', 'margin-top', 'margin-bottom', 'height'):
            self.assertFalse(button_touch_band('tonal', {key: '8px'}), key)

    def test_the_phone_gets_the_same_band(self):
        xml = button_block(layout_of('button("A", variant="outlined", screen=h)\n'))
        self.assertIn('android:minHeight="40dp"', xml)
        self.assertEqual(xml.count('android:layout_marginTop="4dp"'), 1)
        self.assertEqual(xml.count('android:layout_marginBottom="4dp"'), 1)

    def test_a_margin_of_its_own_is_never_written_twice(self):
        # Two marginTop attributes stop AAPT and the whole build.
        xml = button_block(layout_of(
            'button("A", id="a", variant="outlined", screen=h)\n',
            '#a {\n    margin-top: 12px;\n}'))
        self.assertEqual(xml.count('android:layout_marginTop='), 1)
        self.assertIn('android:layout_marginTop="12dp"', xml)
        self.assertNotIn('android:layout_marginBottom="4dp"', xml)


if __name__ == '__main__':
    unittest.main()
