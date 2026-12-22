# -*- coding: utf-8 -*-
"""Material 3's fifteen text styles, on both sides and from one table."""

import glob
import os
import re
import unittest
import zipfile

from apkpy_lib import type_roles as roles
from apkpy_lib import ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.theme import Theme, apply_theme, label_variant_style


def layout(variant, css='', theme=''):
    source = (
        'from apkpy_lib import *\n'
        'h = Screen(id="h")\n'
        'label("Hello", variant="%s", screen=h)\n'
        'run(start_screen=h%s)\n'
        'style = """\n%s\n"""\n' % (variant, theme, css)
    )
    files = translate_python_to_android(source)
    assert 'error.txt' not in files, files.get('error.txt')
    return re.search(r'<TextView.*?/>', files['res/layout/activity_screen_h.xml'], re.S).group(0)


class TheTable(unittest.TestCase):

    def test_there_are_fifteen(self):
        self.assertEqual(len(roles.ROLES), 15)
        self.assertEqual(len(set(roles.TOKEN_NAMES)), 15)

    def test_it_is_materials_own(self):
        found = glob.glob(os.path.expanduser(
            '~/.gradle/caches/modules-2/files-2.1/com.google.android.material/'
            'material/1.12.0/*/material-1.12.0.aar'))
        if not found:
            self.skipTest('the Material library has not been downloaded')
        with zipfile.ZipFile(found[0]) as aar:
            values = aar.read('res/values/values.xml').decode('utf-8')
        for role, (size, _line, tracking, weight) in roles.ROLES.items():
            kind, step = role.split('_')
            block = re.search(
                r'<style name="TextAppearance\.M3\.Sys\.Typescale\.%s%s"[^>]*>(.*?)</style>'
                % (kind.title(), step.title()), values, re.S).group(1)
            items = dict(re.findall(r'name="([^"]+)">([^<]+)<', block))
            self.assertEqual(items['android:textSize'], '%dsp' % size, role)
            self.assertAlmostEqual(float(items['android:letterSpacing']), tracking, 7, role)
            self.assertEqual('medium' in items['android:fontFamily'], weight == '500', role)

    def test_a_token_is_the_short_name(self):
        self.assertEqual(roles.token_name('display_large'), 'display-lg')
        self.assertEqual(roles.token_name('label_small'), 'label-sm')

    def test_font_size_moves_them_together(self):
        self.assertEqual(roles.tokens()['title-lg'], '22px')
        self.assertEqual(roles.tokens(28)['title-lg'], '44px')
        self.assertEqual(roles.style('body_medium', 28)['line-height'], '40px')


class TheVariant(unittest.TestCase):

    def test_the_declarations(self):
        style = label_variant_style({'__theme__': Theme().tokens}, 'display_large')
        self.assertEqual(style['font-size'], '57px')
        self.assertEqual(style['line-height'], '64px')
        self.assertEqual(style['font-weight'], '400')
        self.assertEqual(style['color'], Theme().tokens['text'])

    def test_a_stylesheet_block_still_wins(self):
        styles = {'label:title_large': {'color': '#FF0000'}}
        self.assertEqual(label_variant_style(styles, 'title_large')['color'], '#FF0000')

    def test_a_wrong_name_is_refused(self):
        with self.assertRaises((ApkpyError, ValueError)):
            label_variant_style({}, 'display_huge')

    def test_the_old_four_are_untouched(self):
        self.assertEqual(label_variant_style({}, 'title')['font-size'], '20px')
        self.assertEqual(label_variant_style({}, 'overline')['font-weight'], 'bold')


class ThePhone(unittest.TestCase):

    def test_size_and_tracking(self):
        xml = layout('display_large')
        self.assertIn('android:textSize="57sp"', xml)
        self.assertIn('android:letterSpacing="-0.0044"', xml)

    def test_a_medium_is_the_systems_medium(self):
        xml = layout('title_medium')
        self.assertIn('android:fontFamily="sans-serif-medium"', xml)
        self.assertNotIn('textStyle="bold"', xml)

    def test_under_a_theme_too(self):
        self.assertIn('android:fontFamily="sans-serif-medium"',
                      layout('label_large', theme=', theme=Theme()'))

    def test_a_plain_css_weight_reaches_the_phone(self):
        source = ('from apkpy_lib import *\n'
                  'h = Screen(id="h")\n'
                  'label("Hello", id="a", screen=h)\n'
                  'run(start_screen=h)\n'
                  'style = """\n#a {\n    font-weight: 300;\n}\n"""\n')
        xml = translate_python_to_android(source)['res/layout/activity_screen_h.xml']
        self.assertIn('android:fontFamily="sans-serif-light"', xml)

    def test_a_family_of_its_own_is_left_alone(self):
        source = ('from apkpy_lib import *\n'
                  'h = Screen(id="h")\n'
                  'label("Hello", id="a", screen=h)\n'
                  'run(start_screen=h)\n'
                  'style = """\n#a {\n    font-family: monospace;\n    font-weight: 500;\n}\n"""\n')
        xml = translate_python_to_android(source)['res/layout/activity_screen_h.xml']
        self.assertIn('android:fontFamily="monospace"', xml)
        self.assertNotIn('sans-serif-medium', xml)


class ThePreviewer(unittest.TestCase):

    def test_a_medium_reads_as_bold(self):
        self.assertEqual(ui._parse_font_weight_tk({'font-weight': '500'}), ['bold'])
        self.assertEqual(ui._parse_font_weight_tk({'font-weight': '400'}), [])


class TheTokens(unittest.TestCase):

    def test_a_stylesheet_can_name_them(self):
        styles = apply_theme({'label': {'font-size': 'var(--headline-md)'}}, Theme())
        self.assertEqual(styles['label']['font-size'], '28px')

    def test_a_size_token_in_a_colour_is_refused(self):
        with self.assertRaises(ApkpyError) as caught:
            apply_theme({'label': {'color': 'var(--title-lg)'}}, Theme())
        self.assertEqual(caught.exception.code, 'U2031')


if __name__ == '__main__':
    unittest.main()
