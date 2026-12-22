# -*- coding: utf-8 -*-
"""The bottom bar: one colour rule for both runtimes, and room for the label.

Seen on a phone in dark mode, in an app with no Theme(): the bar was the dark
fallback (#1E293B) while the pill and the labels came from the light palette
-- a lilac pill and dark-grey labels on a navy bar -- and the 32dp pill
covered the top of the active label. The Previewer drew the same bar with
colours that belonged to it and the label clear of the pill.
"""

import re
import unittest

from apkpy_lib import theme
from apkpy_lib.core.compiler import translate_python_to_android

APP = '''from apkpy_lib import *
home = Screen(id="home")
other = Screen(id="other")
label("Home", screen=home)
label("Other", screen=other)
bottom_nav([home, other], labels=["Home", "Other"], icons=["home", "person"])
run(start_screen=home%s)
'''


def _files(theme_arg="", app=APP):
    files = translate_python_to_android(app % theme_arg)
    if "error.txt" in files:
        raise AssertionError(files["error.txt"][:400])
    return files


# With a drawer beside it, each screen of the bar stays an Activity with a
# bar of its own.
OWN_APP = APP.replace("run(", 'drawer([home, other], labels=["Home", "Other"])\nrun(')


def _own(theme_arg=""):
    files = _files(theme_arg, OWN_APP)
    assert "java/ApkpyTabsActivity.java" not in files
    return files


def _bar_layout(files):
    """The layout the bar is drawn in: the tabs' own when the screens share
    one Activity, the screen's when it is an Activity of its own."""
    return files.get("res/layout/apkpy_tabs.xml") or files["res/layout/activity_screen_home.xml"]


def _android_colors(files):
    """The bar's four colours, each read through the app's colour table."""
    table = dict(re.findall(r'<color name="(apkpy_\w+)">(#[0-9A-Fa-f]+)<',
                            files["res/values/apkpy_theme.xml"]))

    def value(colour):
        return table[colour[len("@color/"):]] if colour.startswith("@color/") else colour

    shade = r'(#[0-9A-Fa-f]+|@color/\w+)'
    layout = _bar_layout(files)
    bar = re.search(r'bottom_nav"[^/]*?android:background="' + shade + '"', layout,
                    re.S).group(1)
    selector = files["res/color/nav_item_color.xml"]
    active = re.search(r'state_checked="true" android:color="' + shade + '"', selector).group(1)
    inactive = re.findall(r'android:color="' + shade + '"', selector)[-1]
    pill = re.search(r'name="android:color">' + shade + '<',
                     files["res/values/apkpy_nav.xml"]).group(1)
    return tuple(value(color).upper() for color in (bar, active, inactive, pill))


class OneRuleForTheBar(unittest.TestCase):

    def test_without_a_theme_the_phone_uses_the_previewers_colours(self):
        expected = tuple(c.upper() for c in theme.nav_colors({}))
        self.assertEqual(_android_colors(_files()), expected)
        self.assertEqual(_android_colors(_own()), expected)
        # Material's surface, not the navy bar it replaced
        self.assertNotEqual(expected[0], theme.NAV_FALLBACK["surface"].upper())

    def test_a_theme_still_decides(self):
        """With a Theme() the colours stay resource references, so the night
        variant of each one keeps working."""
        files = _files(', theme=Theme(mode="light", primary="#0F766E")')
        self.assertIn('android:background="@color/apkpy_surface"', _bar_layout(files))
        selector = files["res/color/nav_item_color.xml"]
        self.assertIn('state_checked="true" android:color="@color/apkpy_primary"', selector)
        self.assertIn('android:color="@color/apkpy_text_secondary"', selector)
        self.assertIn(">@color/apkpy_nav_indicator<", files["res/values/apkpy_nav.xml"])

    def test_the_pill_is_materials_secondary_container(self):
        tokens = theme.Theme().tokens
        self.assertEqual(theme.nav_colors({})[3], tokens["secondary_container"])
        self.assertEqual(theme.nav_colors(tokens)[3], tokens["secondary_container"])

    def test_a_bar_of_its_own_gets_a_pill_tinted_from_it(self):
        bar, active, _inactive, pill = theme.nav_colors({}, "#102030")
        self.assertEqual(pill, theme._mix_color(bar, active, 0.22))


class TheBarReachesTheBottomEdge(unittest.TestCase):
    """On a phone the gesture area under the bar showed the page's colour --
    a black strip below a navy bar. The bar's parent took that area as
    padding; now the bar does, so its own colour runs to the edge."""

    def test_the_bar_takes_the_bottom_inset(self):
        files = _files()
        page = files["java/Screen_homeActivity.java"]
        self.assertIn("_hv.setPadding(_bars.left, _bars.top, _bars.right, 0);", page)
        self.assertIn("return androidx.core.view.WindowInsetsCompat.CONSUMED;", page)
        self.assertIn("_bv.setPadding(_bars.left, _bv.getPaddingTop(), _bars.right, "
                      "apkpyTyping ? 0 : _bars.bottom);", files["java/ApkpyTabsActivity.java"])

    def test_the_bar_takes_the_bottom_inset_on_a_screen_of_its_own(self):
        activity = _own()["java/Screen_homeActivity.java"]
        self.assertIn("_hv.setPadding(_bars.left, _bars.top, _bars.right, 0);", activity)
        self.assertIn("bottomNav.getPaddingRight(), _bars.bottom);", activity)
        self.assertIn("return androidx.core.view.WindowInsetsCompat.CONSUMED;", activity)

    def test_only_where_the_parent_was_handling_it(self):
        self.assertIn("if (_apkpyNavHost != null && _apkpyNavHost.getFitsSystemWindows()) {",
                      _files()["java/Screen_homeActivity.java"])
        self.assertIn("if (_apkpyNavHost.getFitsSystemWindows()) {",
                      _own()["java/Screen_homeActivity.java"])

    def test_older_phones_paint_their_own_bar_to_match(self):
        # Material replaces the bar's ColorDrawable, so asking the view for
        # its colour never ran. The build knows the colour.
        for activity in (_files()["java/ApkpyTabsActivity.java"],
                         _own()["java/Screen_homeActivity.java"]):
            self.assertNotIn("instanceof android.graphics.drawable.ColorDrawable) {\n"
                             "            int _apkpyNavBg", activity)
            self.assertRegex(activity, r"int _apkpyNavBg = \S+")
            self.assertIn("getWindow().setNavigationBarColor(_apkpyNavBg);", activity)
            self.assertIn("setNavigationBarContrastEnforced(false)", activity)
            self.assertIn("calculateLuminance(_apkpyNavBg) > 0.5", activity)

    def test_a_themed_bar_keeps_following_night_mode(self):
        for activity in (_files(', theme=Theme()')["java/ApkpyTabsActivity.java"],
                         _own(', theme=Theme()')["java/Screen_homeActivity.java"]):
            self.assertIn("int _apkpyNavBg = androidx.core.content.ContextCompat.getColor("
                          "this, R.color.apkpy_surface);", activity)


BARS_APP = '''from apkpy_lib import *
home = Screen(id="home")
other = Screen(id="other")
app_bar("Home", screen=home)
label("Hi", screen=home)
label("Other", screen=other)
bottom_nav([home, other], labels=["A", "B"], icons=["home", "star"])
%s
run(start_screen=home, theme=Theme())
'''


class ATopBarAndABottomBar(unittest.TestCase):
    """With an app_bar too, the gesture area was left twice: inside the bar in
    its colour, and below it in the screen's -- a pale strip on a phone."""

    _FLOATING = 'style = """' + chr(10) + 'bottom_nav { margin: 12px; border-radius: 24px; }' + chr(10) + '"""'

    def _files(self, style="", own=False):
        source = BARS_APP % style
        if own:
            source = source.replace("run(", 'drawer([home, other], labels=["A", "B"])' + chr(10) + "run(")
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files)
        self.assertEqual("java/ApkpyTabsActivity.java" in files, not own)
        return files

    def _activity(self, style="", own=False):
        return self._files(style, own)["java/Screen_homeActivity.java"]

    def test_only_the_bar_takes_the_gesture_area(self):
        files = self._files()
        page, host = files["java/Screen_homeActivity.java"], files["java/ApkpyTabsActivity.java"]
        self.assertIn("view.setPadding(apkpyEdges.left, 0, apkpyEdges.right, "
                      "apkpyTyping ? apkpyEdges.bottom : 0);", page)
        # The bar is the host's: it leaves the gesture area over the keyboard
        # and is lifted to where the page keeps its place.
        self.assertIn("apkpyTyping = _bi.isVisible(androidx.core.view.WindowInsetsCompat.Type.ime());", host)
        self.assertIn("_bars.right, apkpyTyping ? 0 : _bars.bottom);", host)
        self.assertIn("apkpyBar.setTranslationY(lift);", host)

    def test_only_the_bar_takes_the_gesture_area_on_a_screen_of_its_own(self):
        activity = self._activity(own=True)
        self.assertIn("view.setPadding(apkpyEdges.left, 0, apkpyEdges.right, "
                      "apkpyTyping ? apkpyEdges.bottom : 0);", activity)
        self.assertIn("bottomNav.getPaddingRight(), apkpyTyping ? 0 : apkpyEdges.bottom);", activity)
        self.assertIn("ViewCompat.setOnApplyWindowInsetsListener(bottomNav, "
                      "(view, windowInsets) -> windowInsets);", activity)

    def test_a_floating_bar_stays_above_it(self):
        for own in (False, True):
            activity = self._activity(self._FLOATING, own)
            self.assertIn("view.setPadding(apkpyEdges.left, 0, apkpyEdges.right, apkpyEdges.bottom);", activity)
            self.assertNotIn("apkpyTyping", activity)
            self.assertNotIn("_apkpyNavBg", activity)
        self.assertIn("ViewCompat.setOnApplyWindowInsetsListener(bottomNav, "
                      "(view, windowInsets) -> windowInsets);", self._activity(self._FLOATING, True))
        host = self._files(self._FLOATING)["java/ApkpyTabsActivity.java"]
        self.assertIn("_apkpyBarAt.bottomMargin = _apkpyBottom + _bars.bottom;", host)
        self.assertNotIn("_apkpyNavBg", host)

    def test_without_a_bottom_bar_the_root_still_keeps_clear(self):
        files = translate_python_to_android(
            'from apkpy_lib import *' + chr(10) + 'home = Screen(id="home")' + chr(10)
            + 'app_bar("Home", screen=home)' + chr(10) + 'label("Hi", screen=home)' + chr(10)
            + 'run(start_screen=home)' + chr(10))
        activity = files["java/Screen_homeActivity.java"]
        self.assertIn("view.setPadding(apkpyEdges.left, 0, apkpyEdges.right, apkpyEdges.bottom);", activity)
        self.assertNotIn("bottomNav", activity)


class AColourIsTheColourDrawn(unittest.TestCase):

    def test_material_does_not_tint_raised_surfaces(self):
        # A white bar beside an orange primary was pink on the phone, and
        # white in the Previewer.
        files = _files(', theme=Theme(primary="#C96442", surface="#FFFFFF")')
        for name in ("res/values/themes.xml", "res/values-night/themes.xml"):
            self.assertIn('<item name="elevationOverlayEnabled">false</item>', files[name])


class TheLabelSitsBelowThePill(unittest.TestCase):

    def test_the_spacing_is_written(self):
        layout = _bar_layout(_files())
        bar = layout[layout.index("BottomNavigationView"):]
        bar = bar[:bar.index("/>")]
        for attribute in ('app:itemPaddingTop="6dp"', 'app:itemPaddingBottom="6dp"',
                          'app:activeIndicatorLabelPadding="4dp"'):
            self.assertIn(attribute, bar)


class TheBarIsAsTallAsThePreviewers(unittest.TestCase):
    """Measured on a phone: the Material 2 bar kept its own 56dp while the
    Previewer drew 64, and the label sat on the bar's bottom edge. What the
    bar carries adds up to 64; the phone now gets the same number."""

    def test_the_height_is_written(self):
        layout = _bar_layout(_files())
        bar = layout[layout.index("BottomNavigationView"):]
        bar = bar[:bar.index("/>")]
        self.assertIn(f'android:minHeight="{theme.NAV_BAR_DP}dp"', bar)
        self.assertEqual(theme.NAV_BAR_DP, 64)

    def test_what_the_bar_carries_adds_up_to_its_height(self):
        pill, label = 32, 16   # the 32dp pill; a 12sp label is ~16dp tall
        self.assertEqual(
            theme.NAV_ITEM_PAD_DP + pill + theme.NAV_LABEL_GAP_DP + label
            + theme.NAV_ITEM_PAD_DP,
            theme.NAV_BAR_DP)

    def test_the_previewer_reads_the_same_numbers(self):
        from apkpy_lib import ui
        self.assertIs(ui.NAV_BAR_DP, theme.NAV_BAR_DP)
        self.assertIs(ui.NAV_LABEL_GAP_DP, theme.NAV_LABEL_GAP_DP)


if __name__ == "__main__":
    unittest.main()
