# -*- coding: utf-8 -*-
"""Material's corners and heights: Theme(shape=), var(--radius-*), elevation: 0..5."""

import re
import unittest

from apkpy_lib import theme_roles as roles
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.theme import Theme, apply_theme


def card_xml(css, theme=''):
    source = (
        'from apkpy_lib import *\n'
        'h = Screen(id="h")\n'
        'c = card(id="c", screen=h)\n'
        'label("x", parent=c)\n'
        'run(start_screen=h%s)\n'
        'style = """\n%s\n"""\n' % (theme, css)
    )
    files = translate_python_to_android(source)
    assert 'error.txt' not in files, files.get('error.txt', '')[:500]
    return files


class TheShape(unittest.TestCase):

    def test_the_default_changes_nothing(self):
        tokens = Theme().tokens
        self.assertEqual(tokens['radius'], '14px')
        self.assertEqual(tokens['button-radius'], '999px')

    def test_materials_scale(self):
        tokens = Theme().tokens
        self.assertEqual([tokens[n] for n in roles.RADIUS_TOKENS],
                         ['0px', '4px', '8px', '12px', '16px', '28px', '999px'])

    def test_sharp_has_no_corners_at_all(self):
        tokens = Theme(shape='sharp').tokens
        self.assertEqual(tokens['radius'], '0px')
        self.assertEqual(tokens['button-radius'], '0px')
        self.assertEqual(tokens['radius-full'], '0px')

    def test_soft_and_round(self):
        self.assertEqual(Theme(shape='soft').tokens['radius'], '7px')
        self.assertEqual(Theme(shape='soft').tokens['button-radius'], '7px')
        self.assertEqual(Theme(shape='round').tokens['radius'], '21px')
        self.assertEqual(Theme(shape='round').tokens['button-radius'], '999px')
        self.assertEqual(Theme(shape='round').tokens['radius-xl'], '42px')

    def test_a_radius_of_the_authors_wins(self):
        tokens = Theme(shape='round', radius=6).tokens
        self.assertEqual((tokens['radius'], tokens['button-radius']), ('6px', '6px'))

    def test_the_other_mode_keeps_it(self):
        self.assertEqual(Theme(shape='sharp').counterpart().tokens['radius'], '0px')
        self.assertEqual(Theme(shape='sharp', dynamic=True).with_seed('#2E7D32').shape, 'sharp')

    def test_a_wrong_name_is_refused(self):
        with self.assertRaises(ApkpyError) as caught:
            Theme(shape='wobbly')
        self.assertEqual(caught.exception.code, roles.CODE)

    def test_a_stylesheet_can_name_a_corner(self):
        styles = apply_theme({'card': {'border-radius': 'var(--radius-lg)'}}, Theme())
        self.assertEqual(styles['card']['border-radius'], '16px')


class TheElevation(unittest.TestCase):

    def test_each_level_is_materials(self):
        self.assertEqual([roles.elevation_shadow(n).split()[1] if n else 'none' for n in range(6)],
                         ['none', '1px', '3px', '6px', '8px', '12px'])

    def test_it_becomes_a_shadow_and_a_surface(self):
        theme = Theme()
        styles = apply_theme({'card': {'elevation': '3'}}, theme)
        self.assertNotIn('elevation', styles['card'])
        self.assertEqual(styles['card']['box-shadow'], '0 6px 12px #33000000')
        self.assertEqual(styles['card']['background-color'], theme.tokens['surface_container_high'])

    def test_level_zero_is_flat(self):
        styles = apply_theme({'card': {'elevation': '0'}}, Theme())
        self.assertEqual(styles['card']['box-shadow'], 'none')

    def test_a_background_of_its_own_stays(self):
        styles = apply_theme({'card': {'elevation': '2', 'background-color': '#123456'}}, Theme())
        self.assertEqual(styles['card']['background-color'], '#123456')

    def test_a_card_rule_keeps_its_colour_on_an_id(self):
        styles = apply_theme({'card': {'background-color': '#123456'},
                              '#c': {'elevation': '2'}}, Theme())
        self.assertNotIn('background-color', styles['#c'])

    def test_a_shadow_of_its_own_stays(self):
        styles = apply_theme({'card': {'elevation': '2', 'box-shadow': '0 2px 4px #FF0000'}}, Theme())
        self.assertEqual(styles['card']['box-shadow'], '0 2px 4px #FF0000')

    def test_without_a_theme_too(self):
        styles = apply_theme({'card': {'elevation': '1'}}, None)
        self.assertEqual(styles['card']['box-shadow'], '0 1px 2px #33000000')

    def test_a_level_it_does_not_have_is_refused(self):
        for value in ('6', '-1', '2.5', 'high'):
            with self.assertRaises(ApkpyError) as caught:
                apply_theme({'card': {'elevation': value}}, Theme())
            self.assertEqual(caught.exception.code, roles.CODE)

    def test_the_phone_gets_it(self):
        files = card_xml('card {\n    elevation: 3;\n}')
        layout = files['res/layout/activity_screen_h.xml']
        self.assertIn('app:cardElevation="6dp"', layout)
        self.assertIn('app:cardBackgroundColor="@color/apkpy_surface_container_high"', layout)
        self.assertNotIn('outlineSpotShadowColor', layout)     # black, the default

    def test_a_card_rule_is_not_dropped_by_the_default_variant(self):
        from apkpy_lib.theme import component_style
        for theme in (None, Theme()):
            styles = apply_theme({'card': {'background-color': '#123456', 'border-radius': '3px',
                                           'box-shadow': 'none', 'padding': '2px'}}, theme)
            got = component_style(styles, 'card', None, include_body=False)
            self.assertEqual((got['background-color'], got['border-radius'],
                              got['box-shadow'], got['padding']),
                             ('#123456', '3px', 'none', '2px'))

    def test_a_variant_asked_for_still_decides(self):
        from apkpy_lib.theme import component_style
        styles = apply_theme({'card': {'box-shadow': '0 9px 9px #FF0000'}}, Theme())
        self.assertEqual(component_style(styles, 'card', None, variant='outlined',
                                         include_body=False)['box-shadow'], 'none')

    def test_card_elevated_beats_card(self):
        from apkpy_lib.theme import component_style
        styles = apply_theme({'card': {'padding': '2px'}, 'card:elevated': {'padding': '9px'}}, Theme())
        self.assertEqual(component_style(styles, 'card', None, include_body=False)['padding'], '9px')

    def test_the_stylesheet_checker_knows_it(self):
        from apkpy_lib.core.style_parser import KNOWN_PROPERTIES
        self.assertIn('elevation', KNOWN_PROPERTIES)


if __name__ == '__main__':
    unittest.main()
