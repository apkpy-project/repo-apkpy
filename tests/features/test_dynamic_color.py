# -*- coding: utf-8 -*-
"""Theme(dynamic=True): Material You, from the phone's wallpaper.

The table has to name resources that exist in the Material library on every
Android from 12: a name that exists only from 14 links fine and then crashes a
phone on 12 or 13 the moment a layout reads it.
"""

import glob
import os
import re
import unittest
import zipfile

from apkpy_lib import theme_roles as roles
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.theme import Theme


APP = (
    'from apkpy_lib import *\n'
    'h = Screen(id="h")\n'
    'label("x", screen=h)\n'
    'run(start_screen=h, theme=Theme(%s))\n'
)


def build(args):
    files = translate_python_to_android(APP % args)
    assert 'error.txt' not in files, files.get('error.txt')
    return files


def table_of(xml):
    return dict(re.findall(r'<color name="apkpy_(\w+)">@color/(\w+)<', xml))


class TheTable(unittest.TestCase):

    def test_both_modes_name_their_own_resources(self):
        day, night = roles.dynamic_table(False), roles.dynamic_table(True)
        self.assertEqual(day['primary'], 'm3_sys_color_dynamic_light_primary')
        self.assertEqual(night['primary'], 'm3_sys_color_dynamic_dark_primary')
        self.assertEqual(day['text'], 'm3_sys_color_dynamic_light_on_surface')
        self.assertEqual(night['border_subtle'], 'm3_sys_color_dynamic_dark_outline_variant')

    def test_a_surface_is_the_same_rung_as_without_a_wallpaper(self):
        self.assertEqual(roles.dynamic_table(False)['surface'],
                         'm3_sys_color_dynamic_light_surface_container_low')
        self.assertEqual(roles.dynamic_table(True)['surface'],
                         'm3_sys_color_dynamic_dark_surface_container')

    def test_the_red_is_not_left_to_the_version(self):
        for dark in (False, True):
            table = roles.dynamic_table(dark)
            for name in ('error', 'on_error', 'error_container', 'on_error_container'):
                self.assertNotIn(name, table)

    def test_every_name_exists_on_android_12(self):
        found = glob.glob(os.path.expanduser(
            '~/.gradle/caches/modules-2/files-2.1/com.google.android.material/'
            'material/1.12.0/*/material-1.12.0.aar'))
        if not found:
            self.skipTest('the Material library has not been downloaded')
        with zipfile.ZipFile(found[0]) as aar:
            v31 = aar.read('res/values-v31/values-v31.xml').decode('utf-8')
        there = set(re.findall(r'<color name="(m3_sys_color_dynamic_\w+)"', v31))
        for dark in (False, True):
            missing = set(roles.dynamic_table(dark).values()) - there
            self.assertEqual(missing, set())


class TheBuild(unittest.TestCase):

    def test_nothing_is_written_unless_asked(self):
        files = build('primary="#0F766E"')
        self.assertFalse([path for path in files if 'v31' in path and 'dynamic' in path])

    def test_both_tables_are_written(self):
        files = build('dynamic=True')
        day = table_of(files['res/values-v31/apkpy_dynamic.xml'])
        night = table_of(files['res/values-night-v31/apkpy_dynamic.xml'])
        self.assertEqual(day['primary'], 'm3_sys_color_dynamic_light_primary')
        self.assertEqual(night['primary'], 'm3_sys_color_dynamic_dark_primary')
        self.assertEqual(night['nav_indicator'],
                         'm3_sys_color_dynamic_dark_secondary_container')

    def test_only_colours_the_app_has_are_named(self):
        files = build('dynamic=True')
        base = set(re.findall(r'<color name="apkpy_(\w+)"', files['res/values/apkpy_theme.xml']))
        self.assertLessEqual(set(table_of(files['res/values-v31/apkpy_dynamic.xml'])), base)

    def test_a_colour_the_author_named_stays_theirs(self):
        files = build('dynamic=True, primary="#0F766E"')
        for path in ('res/values-v31/apkpy_dynamic.xml',
                     'res/values-night-v31/apkpy_dynamic.xml'):
            table = table_of(files[path])
            self.assertNotIn('primary', table)
            self.assertNotIn('on_primary', table)
            self.assertIn('secondary', table)

    def test_a_surface_named_in_one_mode_leaves_the_other_to_the_wallpaper(self):
        files = build('mode="dark", dynamic=True, surface="#111111"')
        self.assertNotIn('surface', table_of(files['res/values-night-v31/apkpy_dynamic.xml']))
        self.assertIn('surface', table_of(files['res/values-v31/apkpy_dynamic.xml']))


class TheTheme(unittest.TestCase):

    def test_it_is_off_by_default(self):
        self.assertFalse(Theme().dynamic)
        self.assertEqual(Theme().dynamic_colors(False), {})

    def test_the_other_mode_keeps_it(self):
        self.assertTrue(Theme(dynamic=True).counterpart().dynamic)

    def test_only_a_boolean(self):
        with self.assertRaises(ApkpyError) as caught:
            Theme(dynamic='yes')
        self.assertEqual(caught.exception.code, roles.CODE)

    def test_another_wallpaper_keeps_the_rest(self):
        theme = Theme(mode='dark', dynamic=True, radius=20, error='#FF0000')
        other = theme.with_seed('#2E7D32')
        self.assertEqual((other.seed, other.mode, other.radius, other.dynamic),
                         ('#2E7D32', 'dark', 20, True))
        self.assertEqual(other.tokens['error'], '#FF0000')
        self.assertNotEqual(other.tokens['primary'], theme.tokens['primary'])

    def test_the_shortcut_goes_round(self):
        seen, colour = [], None
        for _ in roles.WALLPAPERS:
            colour = roles.next_wallpaper(colour)
            seen.append(colour)
        self.assertEqual(seen, list(roles.WALLPAPERS))
        self.assertEqual(roles.next_wallpaper(seen[-1]), seen[0])


class ThePlainDefaults(unittest.TestCase):

    def test_a_tonal_button_is_the_secondary_container(self):
        from apkpy_lib.theme import button_variant_style
        tokens = Theme().tokens
        style = button_variant_style({'__theme__': tokens}, 'tonal')
        self.assertEqual(style['background-color'], tokens['secondary_container'])
        self.assertEqual(style['color'], tokens['on_secondary_container'])

    def test_without_a_theme_it_is_too(self):
        from apkpy_lib.theme import button_variant_style
        tokens = Theme().tokens
        self.assertEqual(button_variant_style({}, 'tonal')['background-color'],
                         tokens['secondary_container'])


if __name__ == '__main__':
    unittest.main()
