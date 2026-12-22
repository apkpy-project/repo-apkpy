# -*- coding: utf-8 -*-
"""Custom typefaces, and the one thing that keeps them honest.

A font is the last big reason an app built with ApkPy looked like every other
app built with ApkPy. What makes it tractable is that both sides read the same
table: a file per weight from 100 to 900, upright and italic. Android maps them
with fontWeight/fontStyle rows; Tk asks for each by the face the file names.

The tests that carry weight here are the arithmetic ones -- which file answers
a request, and what still has to be faked when the app did not supply it.
Getting that wrong means the phone picks a different file than the desktop,
and nobody notices until the APK is installed.
"""

import os
import struct
import tempfile
import unittest

from apkpy_lib import fonts
from apkpy_lib.core.compiler import (
    _generate_font_family_xml,
    translate_python_to_android,
)
from apkpy_lib.core.compiler.resources_xml import _emit_font_resources
from apkpy_lib.diagnostics import ApkpyError


def _sfnt(family):
    """The smallest font file that still says what it is called.

    Only the `name` table, because that is all the parser reads. Building it
    here rather than checking in a real font keeps the test self-contained and
    proves the parser walks a real table directory.
    """
    text = family.encode('utf-16-be')
    # format 0, one record, strings start right after the record array
    name_table = struct.pack('>HHH', 0, 1, 6 + 12)
    name_table += struct.pack(
        '>HHHHHH', 3, 1, 0x409, 1, len(text), 0)   # platform 3 = Windows
    name_table += text
    header = struct.pack('>IHHHH', 0x00010000, 1, 16, 0, 0)
    record = b'name' + struct.pack('>III', 0, 12 + 16, len(name_table))
    return header + record + name_table


class SlotTests(unittest.TestCase):
    def test_every_weight_upright_and_italic(self):
        self.assertEqual(set(fonts.SLOTS), set(fonts.SLOT_ORDER))
        self.assertEqual(len(fonts.SLOT_ORDER), 18)
        self.assertEqual(fonts.SLOT_ORDER[:len(fonts.KEYWORDS)], fonts.KEYWORDS)
        self.assertEqual(fonts.slot_name(500), 'medium')
        self.assertEqual(fonts.slot_name(600, True), 'w600_italic')
        self.assertEqual(fonts.slot_name(900), 'w900')
        files = fonts.normalise_files({'regular': 'a.ttf', 'medium': 'b.ttf'})
        self.assertEqual(list(files), ['regular', 'medium'])

    def test_a_slot_nobody_can_draw_is_refused(self):
        with self.assertRaises(ValueError):
            fonts.normalise_files({'regular': 'a.ttf', 'heavy': 'b.ttf'})

    def test_empty_slots_are_dropped_and_the_order_is_stable(self):
        files = fonts.normalise_files(
            {'bold': 'b.ttf', 'regular': 'a.ttf', 'italic': None})
        self.assertEqual(list(files), ['regular', 'bold'])

    def test_a_supplied_slot_is_used_and_nothing_is_faked(self):
        self.assertEqual(
            fonts.resolve_slot({'regular', 'bold'}, bold=True),
            ('bold', False, False))

    def test_a_missing_slot_falls_back_and_says_what_to_fake(self):
        # The Previewer and Android both synthesise; what matters is that they
        # synthesise the same thing.
        self.assertEqual(
            fonts.resolve_slot({'regular'}, bold=True),
            ('regular', True, False))
        self.assertEqual(
            fonts.resolve_slot({'regular'}, bold=True, italic=True),
            ('regular', True, True))
        self.assertEqual(
            fonts.resolve_slot({'regular', 'bold'}, bold=True, italic=True),
            ('bold', False, True))

    def test_a_family_with_no_files_answers_nothing(self):
        self.assertEqual(fonts.resolve_slot(set(), bold=True),
                         (None, True, False))


class WeightTests(unittest.TestCase):
    """The nearest weight, the way Android matches a font and CSS breaks a tie."""

    def test_the_nearest_weight(self):
        self.assertEqual(fonts.resolve({'regular', 'bold'}, 500)[0], 'regular')
        self.assertEqual(fonts.resolve({'regular', 'bold'}, 600)[0], 'bold')
        self.assertEqual(fonts.resolve({'medium', 'bold'}, 400)[0], 'medium')

    def test_a_tie_goes_lighter_below_600_and_heavier_from_it(self):
        self.assertEqual(fonts.resolve({'light', 'bold'}, 500)[0], 'light')
        self.assertEqual(fonts.resolve({'regular', 'semibold'}, 500)[0], 'regular')
        self.assertEqual(fonts.resolve({'regular', 'medium', 'bold'}, 600)[0], 'bold')

    def test_a_bold_is_faked_only_from_200_lighter(self):
        self.assertEqual(fonts.resolve({'regular'}, 600), ('regular', True, False))
        self.assertEqual(fonts.resolve({'medium'}, 600), ('medium', False, False))
        # textStyle tops out at bold, so a real bold is never made bolder.
        self.assertEqual(fonts.resolve({'bold'}, 900), ('bold', False, False))

    def test_a_slant_counts_two_steps(self):
        self.assertEqual(fonts.resolve({'regular', 'italic'}, 400, True)[0], 'italic')
        # Bold upright is 2 away, the regular italic 3: bold, slanted.
        self.assertEqual(fonts.resolve({'bold', 'italic'}, 700, True), ('bold', False, True))
        self.assertEqual(fonts.resolve({'bold'}, 400, True), ('bold', False, True))

    def test_css_weights(self):
        for given, weight in (('bold', 700), ('500', 500), (550, 600), ('', 400),
                              (None, 400), ('lighter', 300), ('1000', 900), ('x', 400)):
            self.assertEqual(fonts.css_weight(given), weight, given)

    def test_a_weight_between_regular_and_bold_is_a_family_of_its_own(self):
        entry = {'name': 'Tiempos', 'resource': 'tiempos',
                 'files': {'regular': 'r', 'medium': 'm', 'bold': 'b'}}
        self.assertEqual(fonts.android_text(entry, 500), ('tiempos_weight_500', None))
        self.assertEqual(fonts.android_text(entry, 700), ('tiempos', 'bold'))
        self.assertEqual(fonts.android_text(entry, 900, True), ('tiempos', 'bold|italic'))
        self.assertEqual(entry['used'], {500})
        plain = {'name': 'Tiempos', 'resource': 'tiempos', 'files': {'regular': 'r'}}
        self.assertEqual(fonts.android_text(plain, 500), ('tiempos', None))
        self.assertFalse(plain.get('used'))


class ResourceNameTests(unittest.TestCase):
    def test_a_family_becomes_a_legal_android_resource(self):
        # Resource names carry no capitals, spaces or dashes.
        self.assertEqual(fonts.resource_name('Tiempos Text'), 'tiempos_text')
        self.assertEqual(fonts.resource_name('Inter-Display'), 'inter_display')

    def test_a_name_that_cannot_start_a_resource_is_prefixed(self):
        self.assertEqual(fonts.resource_name('2Cool'), 'f_2cool')
        self.assertEqual(fonts.resource_name(''), 'apkpy_font')

    def test_a_slot_never_collides_with_its_family(self):
        self.assertNotEqual(fonts.resource_name('Tiempos'),
                            fonts.slot_resource_name('Tiempos', 'regular'))


class NameTableTests(unittest.TestCase):
    def test_a_font_file_is_read_for_the_family_it_calls_itself(self):
        # Tk is asked for a family by name, not by path: a file called
        # Inter-Bold.ttf may introduce itself as "Inter" or as "Inter Bold",
        # and those are different families as far as Tk is concerned.
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'Whatever-Bold.ttf')
            with open(path, 'wb') as handle:
                handle.write(_sfnt('Tiempos Headline'))
            self.assertEqual(fonts.family_name_from_file(path),
                             'Tiempos Headline')

    def test_something_that_is_not_a_font_is_none_rather_than_a_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'not.ttf')
            with open(path, 'wb') as handle:
                handle.write(b'this is not a font')
            self.assertIsNone(fonts.family_name_from_file(path))
        self.assertIsNone(fonts.family_name_from_file('/no/such/file.ttf'))


class FamilyXmlTests(unittest.TestCase):
    def _entry(self, *slots):
        return {'name': 'Tiempos', 'resource': 'tiempos',
                'files': {slot: slot + '.ttf' for slot in slots}}

    def test_every_row_is_written_in_both_namespaces(self):
        # The framework reads android: from API 26; AppCompat reads app: all
        # the way down to the minSdk this project generates.
        xml = _generate_font_family_xml(self._entry('regular', 'bold'))
        self.assertEqual(xml.count('android:font='), 2)
        self.assertEqual(xml.count('app:font='), 2)

    def test_the_weights_and_styles_match_the_slots(self):
        xml = _generate_font_family_xml(
            self._entry('regular', 'bold', 'italic', 'bold_italic'))
        self.assertIn('android:fontWeight="400" android:font="@font/tiempos_regular"', xml)
        self.assertIn('android:fontWeight="700" android:font="@font/tiempos_bold"', xml)
        self.assertIn('android:fontStyle="italic" android:fontWeight="400"', xml)
        self.assertIn('android:fontStyle="italic" android:fontWeight="700"', xml)

    def test_a_family_with_one_file_is_still_a_family(self):
        xml = _generate_font_family_xml(self._entry('regular'))
        self.assertEqual(xml.count('<font '), 1)
        self.assertIn('</font-family>', xml)


class CompilerTests(unittest.TestCase):
    """The compiler only checks the suffix and that the file is there."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp()
        for name in ('Regular.ttf', 'Medium.ttf', 'Bold.ttf'):
            with open(os.path.join(cls.folder, name), 'wb') as handle:
                handle.write(_sfnt('Tiempos'))
        cls.app = os.path.join(cls.folder, 'app.py')

    def _build(self, source):
        result = translate_python_to_android(source, source_name=self.app)
        self.assertNotIn('error.txt', result,
                         result.get('error.txt', '')[:400])
        return result

    APP = '''
from apkpy_lib import Screen, Theme, app_bar, font, label, run
font("Tiempos", regular="Regular.ttf", bold="Bold.ttf")
home = Screen(id="home")
app_bar("Settings", screen=home)
label("Hello", id="t", screen=home)
run(start_screen=home, theme=Theme(mode="dark", font_family="Tiempos"))
'''

    def test_the_files_are_copied_into_res_font(self):
        out = self._build(self.APP)
        for slot in ('regular', 'bold'):
            key = 'res/font/tiempos_%s.ttf' % slot
            self.assertIn(key, out)
            self.assertEqual(out[key][0], 'COPY_FILE')
            self.assertTrue(os.path.exists(out[key][1]))
        self.assertIn('res/font/tiempos.xml', out)

    def test_font_family_resolves_to_the_resource(self):
        layout = self._build(self.APP)['res/layout/activity_screen_home.xml']
        self.assertIn('app:fontFamily="@font/tiempos"', layout)
        # android:fontFamily only learned to take @font/ at API 26, and this
        # project generates minSdk 24.
        self.assertNotIn('android:fontFamily="@font/', layout)

    def test_a_generic_family_is_left_alone(self):
        layout = self._build(self.APP.replace(
            'font_family="Tiempos"', 'font_family="serif"'))[
                'res/layout/activity_screen_home.xml']
        self.assertIn('android:fontFamily="serif"', layout)
        self.assertNotIn('app:fontFamily=', layout)

    def test_the_toolbar_title_carries_the_typeface(self):
        # MaterialToolbar draws its own TextView, so there is no view in the
        # layout to put the attribute on -- it goes through a text appearance.
        out = self._build(self.APP)
        self.assertIn('res/values/apkpy_fonts.xml', out)
        self.assertIn('ApkpyFont_tiempos', out['res/values/apkpy_fonts.xml'])
        self.assertIn(
            'app:titleTextAppearance="@style/ApkpyFont_tiempos"',
            out['res/layout/activity_screen_home.xml'])

    def test_an_app_with_no_font_writes_no_font_resources(self):
        out = self._build('''
from apkpy_lib import Screen, label, run
home = Screen(id="home")
label("Hello", id="t", screen=home)
run(start_screen=home)
''')
        self.assertFalse([k for k in out if k.startswith('res/font/')])
        self.assertNotIn('res/values/apkpy_fonts.xml', out)

    def test_a_broken_slot_does_not_take_the_family_down_with_it(self):
        out = self._build(self.APP.replace('bold="Bold.ttf"',
                                           'bold="Missing.ttf"'))
        self.assertIn('res/font/tiempos_regular.ttf', out)
        self.assertNotIn('res/font/tiempos_bold.ttf', out)
        family = out['res/font/tiempos.xml']
        self.assertEqual(family.count('<font '), 1)

    WEIGHTS = """
from apkpy_lib import Screen, Theme, bottom_nav, button, font, label, run
font("Tiempos", regular="Regular.ttf", medium="Medium.ttf", bold="Bold.ttf")
style = \"\"\"
#m { font-weight: 500; }
#l { font-weight: 300; }
#b { font-weight: bold; }
\"\"\"
home = Screen(id="home")
other = Screen(id="other")
label("Medium", id="m", screen=home)
label("Light", id="l", screen=home)
label("Bold", id="b", screen=home)
button("Go", screen=home)
label("Other", id="t", screen=other)
bottom_nav([home, other], labels=["Home", "Other"], icons=["home", "settings"])
run(start_screen=home, theme=Theme(font_family="Tiempos"))
"""

    def test_a_weight_between_regular_and_bold_is_its_own_family(self):
        out = self._build(self.WEIGHTS)
        layout = out['res/layout/activity_screen_home.xml']
        self.assertIn('app:fontFamily="@font/tiempos_weight_500"', layout)
        self.assertIn('@font/tiempos_medium', out['res/font/tiempos_weight_500.xml'])
        # 300 is nearest the regular, which is the family itself.
        self.assertNotIn('res/font/tiempos_weight_300.xml', out)
        self.assertIn('android:textStyle="bold"', layout)

    def test_the_family_has_the_medium_material_asks_for(self):
        family = self._build(self.WEIGHTS)['res/font/tiempos.xml']
        for weight in ('400', '500', '700'):
            self.assertIn('android:fontWeight="%s"' % weight, family)

    def test_a_button_is_medium_in_the_apps_typeface(self):
        layout = self._build(self.WEIGHTS)['res/layout/activity_screen_home.xml']
        button = layout[layout.index('<Button'):]
        button = button[:button.index('/>')]
        self.assertIn('app:fontFamily="@font/tiempos_weight_500"', button)

    def test_the_theme_carries_the_typeface_to_every_text(self):
        out = self._build(self.WEIGHTS)
        for name in ('res/values/themes.xml', 'res/values-night/themes.xml'):
            self.assertIn('<item name="android:fontFamily">@font/tiempos</item>', out[name])
            # AppCompat would put the app: one over a layout's own family.
            self.assertNotIn('<item name="fontFamily">', out[name])

    def test_the_bottom_bar_labels_take_it_too(self):
        out = self._build(self.WEIGHTS)
        # The bar is drawn once, in the layout of the tabs.
        self.assertIn('app:itemTextAppearanceInactive="@style/ApkpyNavLabel"',
                      out['res/layout/apkpy_tabs.xml'])
        styles = out['res/values/apkpy_fonts.xml']
        self.assertIn('<style name="ApkpyNavLabel"', styles)
        self.assertIn('<item name="android:textFontWeight">500</item>', styles)
        self.assertNotIn('ApkpyNavLabel', self._build(self.APP)['res/values/apkpy_fonts.xml'])

    def test_a_generic_theme_family_reaches_the_theme(self):
        out = self._build(self.APP.replace('font_family="Tiempos"', 'font_family="serif"'))
        self.assertIn('<item name="android:fontFamily">serif</item>',
                      out['res/values/themes.xml'])

    def test_no_typeface_writes_nothing_in_the_theme(self):
        out = self._build(self.APP.replace(', font_family="Tiempos"', ''))
        self.assertNotIn('android:fontFamily', out['res/values/themes.xml'])

    def test_a_google_family_is_refused_with_files_of_its_own(self):
        out = translate_python_to_android(
            'from apkpy_lib import *\nfont(google="Inter", bold="Bold.ttf")\n'
            'home = Screen(id="home")\nrun(start_screen=home)\n', source_name=self.app)
        self.assertIn('U2057', out.get('error.txt', ''))

    def test_a_web_font_format_is_refused_rather_than_shipped(self):
        # AAPT rejects .woff outright; better to say so at build time.
        out = self._build(self.APP.replace('regular="Regular.ttf"',
                                           'regular="Regular.woff2"'))
        self.assertNotIn('res/font/tiempos_regular.woff2', out)


class VariableEmitTests(unittest.TestCase):
    """One variable file turned to each weight, and what 7.x gets instead."""

    def setUp(self):
        self.registry = fonts.FontRegistry()
        path = '/fonts/Inter[opsz,wght].ttf'
        slots = ('regular', 'medium', 'semibold', 'bold')
        self.entry = self.registry.register(
            'Inter', {slot: path for slot in slots}, google='Inter',
            licence='/fonts/OFL.txt',
            variations={slot: "'wght' %d" % fonts.SLOTS[slot][0] for slot in slots})
        self.entry['used'].add(600)
        self.out = {}
        _emit_font_resources(self.registry, self.out, '@font/inter')

    def test_the_file_is_copied_once(self):
        copied = [name for name in self.out if name.endswith('.ttf')]
        self.assertEqual(copied, ['res/font/inter_variable.ttf'])

    def test_8_0_and_later_turn_the_file_to_each_weight(self):
        family = self.out['res/font-v26/inter.xml']
        self.assertIn('android:fontVariationSettings="\'wght\' 500"', family)
        self.assertIn('app:fontVariationSettings="\'wght\' 700"', family)
        self.assertIn("'wght' 600", self.out['res/font-v26/inter_weight_600.xml'])

    def test_7_x_gets_one_plain_row(self):
        family = self.out['res/font/inter.xml']
        self.assertEqual(family.count('<font '), 1)
        self.assertNotIn('fontVariationSettings', family)
        self.assertIn('android:fontWeight="400"', family)

    def test_the_licence_travels_with_it(self):
        self.assertEqual(self.out['app/src/main/assets/licenses/inter.txt'],
                         ('COPY_FILE', '/fonts/OFL.txt'))

    def test_a_style_nobody_uses_is_not_written(self):
        self.assertNotIn('ApkpyNavLabel', self.out['res/values/apkpy_fonts.xml'])


class PreviewerFaceTests(unittest.TestCase):
    """Tk asks for each weight by the face its file names."""

    def setUp(self):
        from apkpy_lib import ui
        self.ui = ui
        self._saved = (ui._tk_families, dict(ui.global_styles))
        self.known = {'poppins', 'poppins medium'}
        ui._tk_families = lambda: self.known
        entry = ui._preview_fonts.register(
            'Pop', {'regular': 'r.ttf', 'medium': 'm.ttf', 'bold': 'b.ttf'})
        entry['tk'] = {'regular': ('Poppins', False, False),
                       'medium': ('Poppins Medium', False, False),
                       'bold': ('Poppins', True, False)}

    def tearDown(self):
        self.ui._tk_families = self._saved[0]
        self.ui.global_styles.clear()
        self.ui.global_styles.update(self._saved[1])
        self.ui._preview_fonts.drop('pop')

    def test_a_bold_file_named_like_the_regular_is_asked_for_in_bold(self):
        # Poppins-Bold.ttf calls itself "Poppins", "Bold": asking for
        # ("Poppins", -20) drew the regular, and the bold never showed.
        self.assertEqual(self.ui._tk_font('Pop', 20, 700), ('Poppins', -20, 'bold'))

    def test_a_weight_with_a_family_of_its_own(self):
        self.assertEqual(self.ui._tk_font('Pop', 20, 500), ('Poppins Medium', -20))
        self.assertEqual(self.ui._build_tk_font(
            {'font-family': 'Pop', 'font-size': '18px', 'font-weight': '600'}),
            ('Poppins', -18, 'bold'))

    def test_what_is_missing_is_faked(self):
        self.assertEqual(self.ui._tk_font('Pop', 20, 400, True), ('Poppins', -20, 'italic'))

    def test_a_face_tk_does_not_have_is_not_asked_for(self):
        self.known = {'poppins'}
        self.assertEqual(self.ui._tk_font('Pop', 20, 500), ('Poppins', -20))

    def test_the_apps_own_parts_and_the_bottom_bar(self):
        self.ui.global_styles['body'] = {'font-family': 'Pop'}
        self.assertEqual(self.ui._app_font(11, 'bold'), ('Poppins', 11, 'bold'))
        self.assertEqual(self.ui._tk_font('', 14), ('Poppins', -14))
        self.assertEqual(self.ui._nav_label_font(False), ('Poppins Medium', -12))
        self.assertEqual(self.ui._nav_label_font(True), ('Poppins', -12, 'bold'))

    def test_google_and_files_of_its_own_do_not_mix(self):
        for call in (lambda: self.ui.font(google='Inter', bold='Bold.ttf'),
                     lambda: self.ui.font('X', regular='a.ttf', weights=[400])):
            with self.assertRaises(ApkpyError) as caught:
                call()
            self.assertEqual(caught.exception.code, 'U2057')


if __name__ == '__main__':
    unittest.main()
