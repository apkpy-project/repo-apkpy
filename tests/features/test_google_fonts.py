# -*- coding: utf-8 -*-
"""Google's typefaces and Material Symbols, fetched once and checked.

Nothing here touches the network: ``pinned_files._download`` is replaced by a
dictionary, and ``~/.apkpy`` by a temporary folder. What is tested is what
the code does with whatever arrives -- the right file is kept, anything else
is refused, and no network means one calm line and the system's own.
"""

import base64
import os
import struct
import tempfile
import unittest
import urllib.error

from apkpy_lib import google_fonts, icons, material_symbols, pinned_files
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.fonts import FontRegistry
from apkpy_lib.theme import Theme

COMMIT = "a" * 40


def _sfnt(family, style=None):
    """A font file with a name table: the family, and the style if given."""
    names = [(1, family.encode('utf-16-be'))]
    if style:
        names.append((2, style.encode('utf-16-be')))
    strings = b''.join(text for _, text in names)
    table = struct.pack('>HHH', 0, len(names), 6 + 12 * len(names))
    offset = 0
    for name_id, text in names:
        table += struct.pack('>HHHHHH', 3, 1, 0x409, name_id, len(text), offset)
        offset += len(text)
    table += strings
    header = struct.pack('>IHHHH', 0x00010000, 1, 16, 0, 0)
    record = b'name' + struct.pack('>III', 0, 12 + 16, len(table))
    return header + record + table


def _packed(data):
    return base64.b85encode(bytes.fromhex(pinned_files.git_sha1(data))).decode()


DRAWING = (
    b'<?xml version="1.0" encoding="utf-8"?>\n'
    b'<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
    b'    android:width="24dp" android:height="24dp"\n'
    b'    android:viewportWidth="960" android:viewportHeight="960"\n'
    b'    android:tint="?attr/colorControlNormal">\n'
    b'  <path android:fillColor="@android:color/white"\n'
    b'      android:pathData="M480,840L200,560L480,280L760,560Z"/>\n'
    b'</vector>\n'
)


class Network(unittest.TestCase):
    """A fake commit to fetch from, and a fake ~/.apkpy to keep things in."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.files = {}
        self.asked = []
        self._saved = (pinned_files._download, pinned_files.home)

        def download(repo, commit, path, limit):
            self.asked.append(path)
            answer = self.files.get(path)
            if isinstance(answer, Exception):
                raise answer
            if answer is None:
                raise OSError("unreachable")
            return answer[:limit + 1]

        pinned_files._download = download
        pinned_files.home = lambda: self.home
        pinned_files._failed_at[0] = None
        material_symbols._DRAWN.clear()
        material_symbols.MISSING.clear()
        os.environ.pop('APKPY_OFFLINE', None)

    def tearDown(self):
        pinned_files._download, pinned_files.home = self._saved
        pinned_files._failed_at[0] = None
        material_symbols._DRAWN.clear()
        material_symbols.MISSING.clear()
        icons.use_set(None)
        os.environ.pop('APKPY_OFFLINE', None)


class PinnedFileTests(Network):
    def fetch(self, path='ofl/x/X.ttf', accept=lambda data: data == b'right'):
        target = os.path.join(self.home, 'kept', 'X.ttf')
        return pinned_files.fetch('google/fonts', COMMIT, path, target, 16, accept), target

    def test_the_expected_file_is_kept_and_read_back_without_asking(self):
        self.files['ofl/x/X.ttf'] = b'right'
        data, target = self.fetch()
        self.assertEqual(data, b'right')
        self.assertTrue(os.path.exists(target))
        self.fetch()
        self.assertEqual(len(self.asked), 1)

    def test_a_kept_file_that_changed_is_fetched_again(self):
        self.files['ofl/x/X.ttf'] = b'right'
        _, target = self.fetch()
        with open(target, 'wb') as handle:
            handle.write(b'wrong')
        self.assertEqual(self.fetch()[0], b'right')
        self.assertEqual(len(self.asked), 2)

    def test_another_file_is_refused_and_not_kept(self):
        self.files['ofl/x/X.ttf'] = b'other'
        with self.assertRaises(pinned_files.Unavailable) as caught:
            self.fetch()
        self.assertTrue(caught.exception.lasting)
        self.assertFalse(os.path.exists(os.path.join(self.home, 'kept', 'X.ttf')))

    def test_more_than_the_limit_is_refused(self):
        self.files['ofl/x/X.ttf'] = b'right' * 10
        with self.assertRaises(pinned_files.Unavailable):
            self.fetch(accept=lambda data: True)

    def test_an_answer_that_the_file_is_not_there_does_not_stop_the_rest(self):
        self.files['ofl/x/X.ttf'] = urllib.error.HTTPError('u', 404, 'Not Found', {}, None)
        with self.assertRaises(pinned_files.Unavailable) as caught:
            self.fetch()
        self.assertTrue(caught.exception.lasting)
        self.assertIsNone(pinned_files._failed_at[0])

    def test_no_connection_rests_before_trying_again(self):
        with self.assertRaises(pinned_files.Unavailable) as caught:
            self.fetch()
        self.assertFalse(caught.exception.lasting)
        self.files['ofl/x/X.ttf'] = b'right'
        with self.assertRaises(pinned_files.Unavailable):
            self.fetch()
        self.assertEqual(len(self.asked), 1)

    def test_offline_asks_nobody(self):
        os.environ['APKPY_OFFLINE'] = '1'
        self.files['ofl/x/X.ttf'] = b'right'
        with self.assertRaises(pinned_files.Unavailable):
            self.fetch()
        self.assertEqual(self.asked, [])

    def test_only_a_pinned_commit_and_plain_names(self):
        for commit, path in ((COMMIT, '../secret'), ('main', 'ofl/x/X.ttf'),
                             (COMMIT[:-1], 'ofl/x/X.ttf'), (COMMIT, 'ofl//X.ttf')):
            with self.assertRaises(ValueError):
                pinned_files.fetch('google/fonts', commit, path,
                                   os.path.join(self.home, 'x'), 16, lambda d: True)
        self.assertEqual(self.asked, [])

    def test_a_redirect_is_not_followed(self):
        self.assertIsNone(pinned_files._NoRedirect().redirect_request(
            None, None, 302, 'Found', {}, 'https://elsewhere.example/'))

    def test_the_name_git_gives_a_file(self):
        # `git hash-object` of an empty file.
        self.assertEqual(pinned_files.git_sha1(b''),
                         'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')


class PlanTests(unittest.TestCase):
    """Which files answer for a family, read off the list in the package."""

    def test_a_variable_family_is_one_file(self):
        found = google_fonts.plan('Inter')
        self.assertEqual(list(found['variable']), [False])
        self.assertEqual(found['static'], {})
        self.assertEqual(found['licence'], 'ofl')

    def test_its_italic_comes_only_when_asked_for(self):
        self.assertEqual(sorted(google_fonts.plan('Inter', italic=True)['variable']),
                         [False, True])

    def test_a_family_of_one_file_per_weight_brings_400_to_700(self):
        self.assertEqual(sorted(google_fonts.plan('Poppins')['static']),
                         ['bold', 'medium', 'regular', 'semibold'])
        self.assertEqual(sorted(google_fonts.plan('Poppins', (100, 900))['static']),
                         ['w100', 'w900'])

    def test_names_are_written_any_way(self):
        self.assertEqual(google_fonts.plan('open sans')['folder'], 'opensans')
        self.assertEqual(google_fonts.plan('Open-Sans')['folder'], 'opensans')

    def test_a_weight_the_family_does_not_have(self):
        with self.assertRaises(google_fonts.NoSuchWeight):
            google_fonts.plan('Lobster', (700,))

    def test_weights_are_hundreds_from_100_to_900(self):
        for wrong in ([450], [1000], [], 'bold', True, [True]):
            with self.assertRaises(ValueError):
                google_fonts.check_weights(wrong)
        self.assertEqual(google_fonts.check_weights(600), (600,))
        self.assertEqual(google_fonts.check_weights([700, 400, 700]), (400, 700))

    def test_an_unknown_family_and_the_one_it_may_have_meant(self):
        with self.assertRaises(google_fonts.UnknownFamily):
            google_fonts.plan('Inetr')
        self.assertEqual(google_fonts.suggest('Inetr'), 'Inter')
        self.assertIsNone(google_fonts.suggest('zzzzqqq'))


class LoadTests(Network):
    """A family with one file per weight, from a list made for the test."""

    def setUp(self):
        super().setUp()
        self.regular = _sfnt('Tiempos', 'Regular')
        self.bold = _sfnt('Tiempos', 'Bold')
        self.licence = b'SIL Open Font License'
        self._index = google_fonts._INDEX[0]
        google_fonts._INDEX[0] = {"repo": "google/fonts", "commit": COMMIT, "families": {
            "tiempos": ["ofl", [
                ["Tiempos-Bold.ttf", len(self.bold), _packed(self.bold)],
                ["Tiempos-Regular.ttf", len(self.regular), _packed(self.regular)],
            ], ["OFL.txt", len(self.licence), _packed(self.licence)]]}}
        self.files.update({
            'ofl/tiempos/Tiempos-Regular.ttf': self.regular,
            'ofl/tiempos/Tiempos-Bold.ttf': self.bold,
            'ofl/tiempos/OFL.txt': self.licence,
        })
        self.said = []

    def tearDown(self):
        google_fonts._INDEX[0] = self._index
        super().tearDown()

    def test_fetched_once_said_once_and_kept(self):
        found = google_fonts.load('Tiempos', say=self.said.append)
        self.assertEqual(sorted(found['files']), ['bold', 'regular'])
        self.assertEqual(len(self.said), 1)
        self.assertIn('This happens once', self.said[0])
        self.assertTrue(found['files']['bold'].startswith(
            os.path.join(self.home, 'fonts', 'tiempos')))
        with open(found['licence'], 'rb') as handle:
            self.assertEqual(handle.read(), self.licence)
        asked = len(self.asked)
        google_fonts.load('Tiempos', say=self.said.append)
        self.assertEqual(len(self.asked), asked)
        self.assertEqual(len(self.said), 1)

    def test_only_the_weights_asked_for(self):
        found = google_fonts.load('Tiempos', [700], say=self.said.append)
        self.assertEqual(list(found['files']), ['bold'])
        self.assertNotIn('ofl/tiempos/Tiempos-Regular.ttf', self.asked)

    def test_a_file_that_is_not_the_one_on_the_list_is_not_used(self):
        self.files['ofl/tiempos/Tiempos-Bold.ttf'] = self.regular
        found = google_fonts.load('Tiempos', say=self.said.append)
        self.assertEqual(list(found['files']), ['regular'])
        self.assertEqual(found['missing'], ['Tiempos-Bold.ttf'])

    def test_declared_from_the_app(self):
        registry = FontRegistry()
        entry = google_fonts.declare(registry, '', 'Tiempos', None, False, self.said.append)
        self.assertIs(registry.lookup('Tiempos'), entry)
        self.assertEqual(entry['google'], 'Tiempos')
        self.assertTrue(entry['licence'])

    def test_with_no_network_one_line_and_the_system_font(self):
        os.environ['APKPY_OFFLINE'] = '1'
        registry = FontRegistry()
        entry = google_fonts.declare(registry, 'Body', 'Tiempos', None, False, self.said.append)
        self.assertEqual(entry['files'], {})
        self.assertIs(registry.lookup('Body'), entry)
        self.assertEqual(len(self.said), 1)
        self.assertIn('could not be fetched', self.said[0])
        self.assertEqual(self.asked, [])


class DeclareRefusalTests(unittest.TestCase):
    def refused(self, *args):
        with self.assertRaises(ApkpyError) as caught:
            google_fonts.declare(FontRegistry(), *args, say=lambda line: None)
        self.assertEqual(caught.exception.code, 'U2057')
        return caught.exception

    def test_a_family_google_does_not_have(self):
        error = self.refused('', 'Inetr')
        self.assertIn('font(google="Inter")', error.suggestions)

    def test_a_weight_that_is_not_one(self):
        self.refused('', 'Inter', [450])

    def test_a_weight_the_family_does_not_have(self):
        self.refused('', 'Lobster', [700])

    def test_italic_is_true_or_false(self):
        self.refused('', 'Inter', None, 'yes')

    def test_no_name(self):
        self.refused('', '')


class DrawingTests(unittest.TestCase):
    """What arrives for a symbol has to be a drawing and nothing else."""

    def refused(self, data):
        with self.assertRaises(material_symbols.NotADrawing):
            material_symbols.drawing(data)

    def test_a_drawing_comes_out_on_the_24_grid(self):
        self.assertEqual(material_symbols.drawing(DRAWING), 'M 12 21 L 5 14 L 12 7 L 19 14 Z')

    def test_a_document_type_an_entity_or_an_instruction(self):
        self.refused(DRAWING.replace(b'<vector', b'<!DOCTYPE v [<!ENTITY x "y">]><vector'))
        self.refused(DRAWING.replace(b'M480', b'&#77;480'))
        self.refused(DRAWING.replace(b'<vector', b'<?xml-stylesheet href="x"?><vector'))
        self.refused(DRAWING.replace(b'<path', b'<!-- note --><path'))

    def test_an_attribute_that_is_not_part_of_a_shape(self):
        self.refused(DRAWING.replace(b'android:fillColor', b'android:onClick="x" android:fillColor'))
        self.refused(DRAWING.replace(b'<path ', b'<path extra="1" '))

    def test_an_element_that_is_not_a_path(self):
        self.refused(DRAWING.replace(b'<path', b'<group><path').replace(b'</vector>', b'</group></vector>'))
        self.refused(DRAWING.replace(b'<vector', b'<shape').replace(b'</vector>', b'</shape>'))
        self.refused(DRAWING.replace(b'560Z"/>', b'560Z">text</path>'))

    def test_a_path_that_is_not_a_shape(self):
        self.refused(DRAWING.replace(b'M480,840', b'javascript:480,840'))
        self.refused(DRAWING.replace(b'M480,840L200,560L480,280L760,560Z', b''))

    def test_a_second_path_cannot_start_from_the_first(self):
        second = b'<path android:pathData="m10,10l5,5z"/></vector>'
        self.refused(DRAWING.replace(b'</vector>', second))
        material_symbols.drawing(DRAWING.replace(b'</vector>', second.replace(b'm10', b'M10')))

    def test_the_size_it_is_drawn_on_and_where(self):
        self.refused(DRAWING.replace(b'android:viewportWidth="960"', b'android:viewportWidth="24"'))
        self.refused(DRAWING.replace(b'L760,560', b'L9000,560'))

    def test_not_text_or_too_long(self):
        self.refused(b'\xff\xfe' + DRAWING)
        self.refused(DRAWING + b' ' * material_symbols.LIMIT)
        self.refused(b'<vector')


class SymbolTests(Network):
    PATH = 'symbols/android/favorite/materialsymbolsrounded/favorite_24px.xml'

    def test_fetched_once_and_kept(self):
        self.files[self.PATH] = DRAWING
        path = material_symbols.path_for('rounded', False, 'favorite')
        self.assertEqual(path, material_symbols.drawing(DRAWING))
        material_symbols._DRAWN.clear()
        material_symbols.path_for('rounded', False, 'favorite')
        self.assertEqual(self.asked, [self.PATH])

    def test_one_that_cannot_be_fetched_is_written_down(self):
        self.assertIsNone(material_symbols.path_for('rounded', False, 'favorite'))
        self.assertIn('rounded:favorite', material_symbols.MISSING)

    def test_one_the_server_does_not_have_is_not_asked_for_again(self):
        self.files[self.PATH] = urllib.error.HTTPError('u', 404, 'Not Found', {}, None)
        material_symbols.path_for('rounded', False, 'favorite')
        material_symbols.path_for('rounded', False, 'favorite')
        self.assertEqual(len(self.asked), 1)

    def test_a_set_before_the_colon(self):
        self.files[self.PATH] = DRAWING
        self.assertEqual(icons.resolve('rounded:favorite'), material_symbols.drawing(DRAWING))
        self.assertEqual(icons.resolve('Rounded : Favorite'), material_symbols.drawing(DRAWING))
        self.assertIsNone(icons.resolve('roundd:favorite'))
        self.assertIsNone(icons.resolve('rounded:no_such_symbol'))
        self.assertEqual(icons.suggest('roundd:favorite'), 'rounded:favorite')

    def test_the_filled_set(self):
        self.files['symbols/android/favorite/materialsymbolssharp/favorite_fill1_24px.xml'] = DRAWING
        self.assertEqual(icons.resolve('sharp-filled:favorite'),
                         material_symbols.drawing(DRAWING))

    def test_not_fetched_is_drawn_with_apkpy_own(self):
        self.assertEqual(icons.resolve('rounded:home'), icons.resolve('classic:home'))
        self.assertIsNotNone(icons.resolve('rounded:2d'))   # a circle, not a typo

    def test_the_theme_set_draws_plain_names(self):
        icons.use_set('rounded')
        self.files['symbols/android/home/materialsymbolsrounded/home_fill1_24px.xml'] = DRAWING
        self.files['symbols/android/home/materialsymbolsrounded/home_24px.xml'] = DRAWING
        icons.resolve('home', 'filled')
        icons.resolve('home', 'outlined')
        self.assertEqual(self.asked, [
            'symbols/android/home/materialsymbolsrounded/home_fill1_24px.xml',
            'symbols/android/home/materialsymbolsrounded/home_24px.xml'])
        # The classic set stays reachable by name.
        self.assertEqual(icons.resolve('classic:home'), icons._own_path('home'))

    def test_apkpy_names_the_symbols_call_something_else(self):
        icons.use_set('outlined')
        for name in ('notifications', 'bar_chart'):
            self.files['symbols/android/%s/materialsymbolsoutlined/%s_24px.xml' % (name, name)] = DRAWING
        icons.resolve('bell')
        icons.resolve('chart')
        self.assertEqual([path.split('/')[2] for path in self.asked],
                         ['notifications', 'bar_chart'])

    def test_search_finds_the_symbols_too(self):
        own = set(icons.all_names())
        only = next(name for name in material_symbols.names() if name not in own)
        self.assertIn('rounded:' + only, icons.search(only, limit=50))
        icons.use_set('sharp')
        self.assertIn('sharp:' + only, icons.search(only, limit=50))

    def test_scaled_curves_and_all(self):
        self.assertEqual(icons.scale_path('M0 0 A10 10 30 0 1 20 20 L4 8', 0.5),
                         'M 0 0 A 5 5 30 0 1 10 10 L 2 4')


class BuildKeepsThePreviewersSetTests(unittest.TestCase):
    SOURCE = ('from apkpy_lib import *\nhome = Screen(id="home")\n'
              'label("Hi", screen=home)\n'
              'run(start_screen=home, theme=Theme(icons="sharp"))\n')

    def setUp(self):
        os.environ['APKPY_OFFLINE'] = '1'
        icons.use_set('rounded')

    def tearDown(self):
        icons.use_set(None)
        os.environ.pop('APKPY_OFFLINE', None)
        material_symbols.MISSING.clear()

    def test_a_build_gives_the_set_back(self):
        from apkpy_lib.core.compiler import translate_python_to_android
        translate_python_to_android(self.SOURCE)
        self.assertEqual(icons.theme_set(), 'rounded')

    def test_reading_an_app_gives_it_back_too(self):
        from apkpy_lib.core import compile_to_ir
        compile_to_ir(self.SOURCE, source_name='writehere.py', project_root='.')
        self.assertEqual(icons.theme_set(), 'rounded')


class ThemeIconTests(unittest.TestCase):
    def test_the_sets_a_theme_takes(self):
        self.assertIsNone(Theme().icons)
        self.assertIsNone(Theme(icons='classic').icons)
        self.assertEqual(Theme(icons='Rounded_Filled').icons, 'rounded-filled')

    def test_one_it_does_not(self):
        with self.assertRaises(ApkpyError) as caught:
            Theme(icons='round')
        self.assertEqual(caught.exception.code, 'U2056')

    def test_the_other_mode_keeps_it(self):
        theme = Theme(icons='sharp')
        self.assertEqual(theme.counterpart().icons, 'sharp')
        self.assertEqual(theme.with_seed('#3B6CF6').icons, 'sharp')


if __name__ == '__main__':
    unittest.main()
