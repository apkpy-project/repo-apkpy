"""What the first look at Material 3 on a real phone found.

Under Theme(dynamic=True) the filled card and the plain list stayed the default
lilac in an app the colour of the wallpaper, a pressed row or button flashed
the light palette's shade, the dialogs were the old square white ones, and the
snackbar covered the bottom bar.
"""

import re
import unittest

from apkpy_lib import theme as T
from apkpy_lib.core.compiler import translate_python_to_android

APP = '''from apkpy_lib import *
one = Screen(id="one", scroll=True)
two = Screen(id="two", scroll=True)
card(title="Filled", variant="filled", id="k2", screen=one)
list_row("Profile", icon="person", screen=one)
list_view(["First", "Second"], id="l1", screen=one)
inputs("Wi-Fi", id="w", type="switch", screen=one)
button("Tonal", id="b3", variant="tonal", screen=one)
button("Danger", id="b5", variant="danger", screen=one)
def tell():
    snackbar("Saved", action="Undo")
    alert("A dialog", "Text")
def ask():
    confirm("Delete it?", "Text")
button("Tell", id="o1", command=tell, screen=two)
button("Ask", id="o2", command=ask, screen=two)
%s
run(start_screen=one, theme=%s)
'''
NAV = 'bottom_nav([one, two], labels=["A", "B"], icons=["home", "star"])'


def _files(theme="Theme(dynamic=True)", nav=NAV):
    files = translate_python_to_android(APP % (nav, theme))
    assert "error.txt" not in files, files["error.txt"][:600]
    return files


class TheColoursFollowTheThemeTests(unittest.TestCase):

    def test_the_filled_card_is_materials_role(self):
        layout = _files()["res/layout/activity_screen_one.xml"]
        self.assertIn('cardBackgroundColor="@color/apkpy_surface_container_highest"', layout)

    def test_a_surface_of_its_own_keeps_a_tint_of_it(self):
        style = T.card_variant_style(
            {"__theme__": dict(T._default_tokens(), surface="#102030", primary="#FF8800")}, "filled")
        self.assertEqual(style["background-color"], T._mix_color("#102030", "#FF8800", 0.10))

    def test_a_seed_gets_its_own_container(self):
        theme = T.Theme(seed="#7D5700")
        style = T.card_variant_style({"__theme__": theme.tokens}, "filled")
        self.assertEqual(str(style["background-color"]),
                         str(theme.tokens["surface_container_highest"]))

    def test_the_plain_list_and_the_switch_read_the_theme(self):
        java = _files()["java/Screen_oneActivity.java"]
        for name, token in (("textColor", "text"), ("subtitleColor", "text_secondary"),
                            ("bgColor", "surface"), ("dividerColor", "border")):
            self.assertIn("int %s = androidx.core.content.ContextCompat.getColor(this, "
                          "R.color.apkpy_%s);" % (name, token), java)
        self.assertRegex(java, r"final int inp\w*_acc = androidx\.core\.content\.ContextCompat"
                               r"\.getColor\(this, R\.color\.apkpy_primary\);")


class ThePressedStateTests(unittest.TestCase):

    def test_a_shade_of_the_theme_is_a_state_layer(self):
        files = _files()
        for name in ("res/drawable/list_row_1_shape.xml", "res/drawable/b3_shape.xml",
                     "res/drawable/b5_shape.xml"):
            drawable = files[name]
            self.assertIn('<layer-list android:paddingMode="stack">', drawable, name)
            self.assertIn('@color/apkpy_state_layer', drawable, name)

    def test_only_the_first_layer_has_the_padding(self):
        drawable = _files()["res/drawable/b3_shape.xml"]
        layers = re.search(r"<layer-list.*?</layer-list>", drawable, re.S).group(0)
        self.assertEqual(layers.count("<padding"), 1)

    def test_it_is_in_both_tables_from_the_text_colour(self):
        files = _files('Theme(text="#112233")')
        self.assertIn('<color name="apkpy_state_layer">#1F112233</color>',
                      files["res/values/apkpy_theme.xml"])
        self.assertIn('name="apkpy_state_layer"', files["res/values-night/apkpy_theme.xml"])

    def test_a_pressed_colour_you_wrote_stays_yours(self):
        source = APP % (NAV, "Theme()")
        source = 'style = """\n#b3 { pressed-color: #FF0000; }\n"""\n' + source
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:400])
        drawable = files["res/drawable/b3_shape.xml"]
        self.assertIn('android:color="#FF0000"', drawable)
        self.assertNotIn("apkpy_state_layer", drawable)


class TheOverlaysTests(unittest.TestCase):

    def test_alert_and_confirm_are_materials_dialogs(self):
        java = _files()["java/Screen_twoActivity.java"]
        self.assertEqual(java.count("new com.google.android.material.dialog."
                                    "MaterialAlertDialogBuilder(this)"), 2)
        self.assertNotIn("new AlertDialog.Builder(this)", java)

    def test_the_snackbar_sits_above_the_bottom_bar(self):
        java = _files()["java/Screen_twoActivity.java"]
        self.assertIn("_apkpyBar.setAnchorView(_apkpyNavBar);", java)

    def test_without_a_bar_there_is_nothing_to_sit_on(self):
        java = _files(nav="")["java/Screen_twoActivity.java"]
        self.assertNotIn("setAnchorView", java)
        self.assertNotIn("R.id.bottom_nav", java)


ROWS_APP = '''from apkpy_lib import *
one = Screen(id="one", scroll=True)
card(title="Above", id="k1", screen=one)
list_row("Profile", icon="person", screen=one)
list_row("Billing", icon="star", screen=one)
card(title="Below", id="k2", screen=one)
inputs("Agree", id="a", type="checkbox", screen=one)
inputs("Option", id="o", type="radio", screen=one)
run(start_screen=one, theme=Theme())
'''


def _opening(layout, tag, view_id):
    found = re.search(r'<%s\s+android:id="@\+id/%s".*?>' % (tag, view_id), layout, re.S)
    assert found, view_id
    return found.group(0)


class RowsAndChoicesInAColumnTests(unittest.TestCase):

    def setUp(self):
        files = translate_python_to_android(ROWS_APP)
        self.assertNotIn("error.txt", files)
        self.layout = files["res/layout/activity_screen_one.xml"]

    def test_a_row_is_not_pushed_sideways_by_the_gap(self):
        for row in ("lrow1", "lrow2"):
            self.assertNotIn("layout_marginLeft", _opening(self.layout, "LinearLayout", row))

    def test_the_first_row_keeps_the_gap_and_the_next_touches_it(self):
        self.assertIn('layout_marginTop="12dp"', _opening(self.layout, "LinearLayout", "lrow1"))
        self.assertNotIn("layout_marginTop", _opening(self.layout, "LinearLayout", "lrow2"))

    def test_a_choice_takes_the_column(self):
        self.assertIn('layout_width="match_parent"', _opening(self.layout, "CheckBox", "inp1"))
        self.assertIn('layout_width="match_parent"', _opening(self.layout, "RadioGroup", "inp2Group"))

    def test_a_column_that_centres_keeps_its_choices_centred(self):
        app = ROWS_APP.replace('run(', 'style = """\none { align-items: center; }\n"""\nrun(')
        layout = translate_python_to_android(app)["res/layout/activity_screen_one.xml"]
        self.assertIn('layout_width="wrap_content"', _opening(layout, "CheckBox", "inp1"))

    def test_the_previewer_lays_them_out_the_same(self):
        from apkpy_lib import ui
        from test_real_screens import Previewed
        body = ('from apkpy_lib import ui as _ui\n'
                '_theme = Theme(mode="light")\n'
                '_ui._active_theme = _theme\n'
                '_ui._declared_theme[0] = _theme\n'
                'one = Screen(id="one", scroll=True)\n'
                'card(title="Above", id="k1", screen=one)\n'
                'r1 = list_row("Profile", id="r1", screen=one)\n'
                'r2 = list_row("Billing", id="r2", screen=one)\n'
                'inputs("Option", id="o", type="radio", screen=one)\n')
        saved = (ui._active_theme, ui._declared_theme[0])

        def _restore():
            ui._active_theme, ui._declared_theme[0] = saved
        self.addCleanup(_restore)
        with Previewed(body, "", screen="one") as view:
            base = view.app._container
            first, second = view.widget("r1").master, view.widget("r2").master
            self.assertEqual(second.winfo_rooty(), first.winfo_rooty() + first.winfo_height())
            self.assertEqual(first.pack_info()["pady"], (12, 0))
            radio = base.pack_slaves()[-1]
            self.assertEqual(radio.winfo_rootx(), base.winfo_rootx())


if __name__ == "__main__":
    unittest.main()


RIPPLE_APP = '''from apkpy_lib import *
one = Screen(id="one")
def go():
    print("hi")
box = container(id="box", on_click=go, screen=one)
label("Tap me", parent=box)
plain = container(id="plain", screen=one)
own = container(id="own", on_click=go, screen=one)
flat = container(id="flat", on_click=go, screen=one)
inked = container(id="inked", on_click=go, screen=one)
c = card(title="Card", id="k", on_click=go, screen=one)
style = """
box { border-radius: 16px 16px 4px 4px; padding: 12px; }
own { pressed-color: #FF0000; }
flat { press: none; }
inked { color: #0055AA; }
"""
run(start_screen=one, theme=%s)
'''


class TappedContainersShowTheStateLayerTests(unittest.TestCase):
    """A container with on_click showed nothing while it was pressed, on
    either side, unless it named a pressed colour."""

    def _java(self, theme="Theme()"):
        files = translate_python_to_android(RIPPLE_APP % theme)
        self.assertNotIn("error.txt", files)
        return [v for k, v in files.items() if k.endswith("Screen_oneActivity.java")][0]

    def test_a_tapped_container_ripples_inside_its_corners(self):
        self.assertIn('_apkpyRipple(findViewById(R.id.cnt1), androidx.core.content.ContextCompat'
                      '.getColor(this, R.color.apkpy_state_layer), 16f, 16f, 4f, 4f);', self._java())

    def test_its_own_text_colour_makes_its_own_layer(self):
        self.assertIn('_apkpyRipple(findViewById(R.id.cnt5), android.graphics.Color.parseColor('
                      '"#1F0055AA"), 0f, 0f, 0f, 0f);', self._java())

    def test_only_where_it_answers_and_names_no_pressed_colour(self):
        java = self._java()
        for quiet in ("cnt2", "cnt3", "cnt4", "card1"):
            self.assertNotIn("_apkpyRipple(findViewById(R.id.%s)" % quiet, java)
        self.assertEqual(java.count("private void _apkpyRipple("), 1)

    def test_no_method_when_nothing_ripples(self):
        java = translate_python_to_android(
            'from apkpy_lib import *\none = Screen(id="one")\nlabel("Hi", screen=one)\n'
            'run(start_screen=one)\n')
        java = [v for k, v in java.items() if k.endswith("Screen_oneActivity.java")][0]
        self.assertNotIn("_apkpyRipple", java)

    def test_the_rule(self):
        from apkpy_lib import state_rules
        self.assertTrue(state_rules.tap_layer({}))
        self.assertFalse(state_rules.tap_layer({"pressed-color": "#FF0000"}))
        self.assertFalse(state_rules.tap_layer({"press": "none"}))
        self.assertFalse(state_rules.tap_layer({"press": "scale"}))
        self.assertEqual(state_rules.layer_colour("#1c1b1f"), "#1F1C1B1F")

    def test_the_previewer_shows_the_same_layer(self):
        from apkpy_lib import ui, state_rules
        from apkpy_lib.core.css_colors import over
        from test_real_screens import Previewed
        body = ('from apkpy_lib import ui as _ui\n'
                '_theme = Theme(mode="light")\n'
                '_ui._active_theme = _theme\n'
                '_ui._declared_theme[0] = _theme\n'
                'one = Screen(id="one")\n'
                'def go():\n'
                '    pass\n'
                'box = container(id="box", on_click=go, screen=one)\n'
                'label("Tap me", parent=box)\n'
                'k = card(title="Card", id="k", on_click=go, screen=one)\n')
        saved = (ui._active_theme, ui._declared_theme[0])

        def _restore():
            ui._active_theme, ui._declared_theme[0] = saved
        self.addCleanup(_restore)
        with Previewed(body, "box { background-color: #FFFFFF; }", screen="one") as view:
            text = ui._active_theme.tokens["text"]
            pressed = ui._box_press_of(view.ns["box"], "#FFFFFF")
            self.assertIsNotNone(pressed)
            self.assertEqual(pressed.colour.lower(),
                             over(state_rules.layer_colour(str(text)), "#FFFFFF").lower())
            self.assertIsNotNone(ui._box_press_of(view.ns["k"], "#FFFFFF"))
