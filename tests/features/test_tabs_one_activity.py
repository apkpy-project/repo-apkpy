# -*- coding: utf-8 -*-
"""The tabs of a bottom bar share one Activity (16-12-2026).

Apps made with ApkPy felt slow next to the others on the same phone. One
reason was the bottom bar: each tab was an Activity with a bar of its own, so
the first visit to a tab made a window, the screen and a new
BottomNavigationView (more than half of that work, on an emulator), and every
later visit was a window brought forward by the window manager (~150 ms). An
app made by hand swaps views in one window.

Now ApkpyTabsActivity holds the bar, made once, and a page per tab. A tab's
code keeps its class name and its body; only the parent changes, to ApkpyTab.
The old names stay in the manifest as aliases of the host, so whatever opened
Screen_<id>Activity -- a notification, a shortcut, navigate() -- still does.
"""

import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import tabs as tabs_feature

APP = '''from apkpy_lib import *
home = Screen(id="home")
other = Screen(id="other")
detail = Screen(id="detail")
label("Home", screen=home)
label("Other", screen=other)
label("Detail", screen=detail)
bottom_nav([home, other], labels=["Home", "Other"], icons=["home", "person"])
%s
run(start_screen=home%s)
'''


def _files(extra="", run_args=""):
    files = translate_python_to_android(APP % (extra, run_args))
    if "error.txt" in files:
        raise AssertionError(files["error.txt"][:600])
    return files


def _method(java, head):
    """The body of the first method whose line starts with ``head``."""
    start = java.index(head)
    start = java.index("{", start) + 1
    depth, i = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(java[i], 0)
        i += 1
    return java[start:i - 1]


class TheTabsShareOneActivity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.files = _files()
        cls.manifest = cls.files["AndroidManifest.xml"]

    def test_the_host_is_in_the_manifest_and_the_tabs_are_its_aliases(self):
        self.assertIn('<activity android:name=".ApkpyTabsActivity" android:launchMode="singleTop"',
                      self.manifest)
        for sid in ("home", "other"):
            self.assertIn('<activity-alias android:name=".Screen_%sActivity" '
                          'android:targetActivity=".ApkpyTabsActivity"' % sid, self.manifest)
            self.assertNotIn('<activity android:name=".Screen_%sActivity"' % sid, self.manifest)

    def test_the_alias_of_the_first_screen_is_the_launcher(self):
        alias = re.search(r'<activity-alias android:name="\.Screen_homeActivity".*?</activity-alias>',
                          self.manifest, re.S).group(0)
        self.assertIn("android.intent.category.LAUNCHER", alias)
        self.assertIn('android:exported="true"', alias)

    def test_an_alias_comes_after_the_activity_it_names(self):
        # Android refuses a targetActivity declared further down.
        self.assertLess(self.manifest.index('android:name=".ApkpyTabsActivity"'),
                        self.manifest.index("<activity-alias"))

    def test_a_screen_off_the_bar_keeps_its_own_activity(self):
        self.assertIn('<activity android:name=".Screen_detailActivity"', self.manifest)
        detail = self.files["java/Screen_detailActivity.java"]
        self.assertIn("public class Screen_detailActivity extends AppCompatActivity {", detail)

    def test_a_tab_is_a_page_of_the_host(self):
        java = self.files["java/Screen_otherActivity.java"]
        self.assertIn("public class Screen_otherActivity extends ApkpyTab {", java)
        self.assertIn("public Screen_otherActivity(ApkpyTabsActivity host) {", java)
        self.assertIn("java/ApkpyTab.java", self.files)
        self.assertIn("java/ApkpyTabsActivity.java", self.files)

    def test_the_host_knows_every_tab_by_its_old_name(self):
        host = self.files["java/ApkpyTabsActivity.java"]
        self.assertIn('NAMES = {"Screen_homeActivity", "Screen_otherActivity"}', host)
        self.assertIn("case 1: return new Screen_otherActivity(this);", host)
        self.assertIn("case 1: return R.id.nav_other;", host)

    def test_the_bar_is_made_once_in_the_host(self):
        host_layout = self.files["res/layout/apkpy_tabs.xml"]
        self.assertIn("BottomNavigationView", host_layout)
        self.assertIn('android:layout_gravity="bottom"', host_layout)
        for sid in ("home", "other"):
            layout = self.files["res/layout/activity_screen_%s.xml" % sid]
            self.assertNotIn("BottomNavigationView", layout)
            # Its place stays, so what sat above the bar still does.
            spot = re.search(r'<View\s+android:id="@\+id/bottom_nav".*?/>', layout, re.S)
            self.assertIsNotNone(spot, layout[-800:])
            self.assertIn('android:visibility="invisible"', spot.group(0))

    def test_no_tab_touches_a_bar_of_its_own(self):
        for sid in ("home", "other"):
            java = self.files["java/Screen_%sActivity.java" % sid]
            self.assertNotIn("BottomNavigationView bottomNav", java)
            self.assertNotIn("_navReady", java)
            self.assertNotIn("setOnItemSelectedListener", java)
            self.assertNotIn("FLAG_ACTIVITY_REORDER_TO_FRONT", java)

    def test_what_came_before_super_oncreate_is_asked_for_apart(self):
        java = self.files["java/Screen_homeActivity.java"]
        early = _method(java, "protected void apkpyEarly(Bundle savedInstanceState)")
        self.assertIn("_apkpyApplyAppearance(_apkpyAppearanceShown);", early)
        self.assertNotIn("super.onCreate", early)
        create = _method(java, "protected void onCreate(Bundle savedInstanceState)")
        self.assertTrue(create.strip().startswith("super.onCreate(savedInstanceState);"), create[:200])
        self.assertNotIn("_apkpyApplyAppearance", create)

    def test_the_host_asks_the_first_tab_before_making_its_window(self):
        host = _method(self.files["java/ApkpyTabsActivity.java"],
                       "protected void onCreate(Bundle savedInstanceState)")
        self.assertLess(host.index(".apkpyEarly("), host.index("super.onCreate(savedInstanceState);"))
        self.assertLess(host.index("super.onCreate(savedInstanceState);"),
                        host.index("setContentView(R.layout.apkpy_tabs);"))

    def test_each_tab_paints_the_window_again_when_shown(self):
        java = _files(run_args=", theme=Theme(primary='#6750A4')")["java/Screen_otherActivity.java"]
        look = _method(java, "protected void apkpyWindowLook()")
        self.assertIn("getWindow().setStatusBarColor(", look)
        self.assertIn("_apkpySystemIconsFollowBackground();", look)
        create = _method(java, "protected void onCreate(Bundle savedInstanceState)")
        self.assertIn("apkpyWindowLook();", create)
        self.assertNotIn("setStatusBarColor", create)
        self.assertIn("coming.apkpyWindowLook();", self.files["java/ApkpyTabsActivity.java"])

    def test_a_page_made_late_is_given_the_system_bars_room(self):
        # Seen on an emulator: every tab but the first drew under the clock.
        self.assertIn("ViewCompat.requestApplyInsets(coming.apkpyPage);",
                      self.files["java/ApkpyTabsActivity.java"])

    def test_back_walks_the_tabs_as_the_previewer_does(self):
        show = _method(self.files["java/ApkpyTabsActivity.java"], "void apkpyShow(int index, Intent intent)")
        self.assertIn("int at = history.indexOf(index);", show)
        self.assertIn("while (history.size() > at) history.remove(history.size() - 1);", show)
        self.assertIn("history.add(current);", show)

    def test_a_tab_named_by_a_tabs_code_is_shown_not_opened(self):
        host = self.files["java/ApkpyTabsActivity.java"]
        start = _method(host, "public void startActivity(Intent intent, Bundle options)")
        self.assertIn("int index = tabOf(intent);", start)
        self.assertIn("apkpyShow(index, intent);", start)


class WhenTheTabsKeepAnActivityEach(unittest.TestCase):

    def test_a_drawer_keeps_an_activity_per_tab(self):
        files = _files(extra='drawer([home, other, detail], labels=["Home", "Other", "Detail"])')
        self.assertNotIn("java/ApkpyTabsActivity.java", files)
        self.assertIn("extends AppCompatActivity", files["java/Screen_homeActivity.java"])
        self.assertIn('<activity android:name=".Screen_otherActivity"', files["AndroidManifest.xml"])

    def test_the_rule(self):
        nav = {"screen_ids": ["a", "b"]}
        self.assertTrue(tabs_feature.applies(nav, None))
        self.assertFalse(tabs_feature.applies(None, None))
        self.assertFalse(tabs_feature.applies({"screen_ids": ["a"]}, None))
        self.assertFalse(tabs_feature.applies(nav, {"screen_ids": ["a"]}))
        # Turned different ways, two tabs cannot share a window.
        self.assertFalse(tabs_feature.applies(
            nav, None, {"a": ' android:screenOrientation="portrait"', "b": ""}))
        self.assertTrue(tabs_feature.applies(
            nav, None, {"a": ' android:screenOrientation="portrait"',
                        "b": ' android:screenOrientation="portrait"'}))


class WhatATabAsksOfAnActivity(unittest.TestCase):
    """A screen's code was written for an Activity: a tab answers for one."""

    def test_a_permission_is_asked_by_the_tab_and_answered_to_it(self):
        java = tabs_feature.adapt_tab_java(
            "ActivityCompat.requestPermissions(this, new String[]{p}, 7);\n"
            "ActivityCompat.requestPermissions(Screen_homeActivity.this, new String[]{p}, 8);\n",
            "Screen_homeActivity")
        self.assertIn("requestPermissions(new String[]{p}, 7);", java)
        self.assertIn("Screen_homeActivity.this.requestPermissions(new String[]{p}, 8);", java)
        self.assertNotIn("ActivityCompat", java)

    def test_a_library_that_only_reaches_the_phone_is_given_the_host(self):
        files = _files(extra='button("b", command=lambda: browser.open("https://example.com"), screen=home)')
        self.assertIn("java/ApkpyTabsActivity.java", files)
        java = files["java/Screen_homeActivity.java"]
        self.assertIn("ApkpyBrowser.open(host", java)
        self.assertNotIn("ApkpyBrowser.open(this", java)

    def test_a_library_that_keeps_a_screen_keeps_an_activity_per_tab(self):
        # A timer runs while its screen is on show, and is known by its screen:
        # two tabs would be one screen to it.
        files = _files(extra='def tick():\n    pass\n\n\n'
                             'button("t", command=lambda: timer.after(2, tick), screen=home)')
        self.assertNotIn("java/ApkpyTabsActivity.java", files)
        java = files["java/Screen_homeActivity.java"]
        self.assertIn("public class Screen_homeActivity extends AppCompatActivity", java)
        self.assertIn("ApkpyTimers.after(this", java)
        self.assertIn('<activity android:name=".Screen_otherActivity"', files["AndroidManifest.xml"])

    def test_what_takes_any_context_is_no_reason_to_keep_activities(self):
        cls = "Screen_homeActivity"
        self.assertEqual(tabs_feature.needs_an_activity(
            "if (ActivityCompat.checkSelfPermission(this, p) == 0) {}", cls), "")
        self.assertEqual(tabs_feature.needs_an_activity(
            "int c = ActivityCompat.getColor(Screen_homeActivity.this, R.color.x);", cls), "")
        self.assertTrue(tabs_feature.needs_an_activity("ActivityCompat.recreate(this);", cls))
        self.assertTrue(tabs_feature.needs_an_activity(
            "ApkpyTimers.after(Screen_homeActivity.this, s, n);", cls))
        self.assertTrue(tabs_feature.needs_an_activity("final android.app.Activity activity = this;", cls))

    def test_the_second_try_says_nothing_twice(self):
        import contextlib
        import io as _io
        err = _io.StringIO()
        source = APP.replace('icons=["home", "person"]', 'icons=["home", "no_such_icon_xyz"]') % (
            'def tick():\n    pass\n\n\nbutton("t", command=lambda: timer.after(2, tick), screen=home)', "")
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(_io.StringIO()):
            files = translate_python_to_android(source)
        self.assertNotIn("java/ApkpyTabsActivity.java", files)
        self.assertEqual(err.getvalue().count("no_such_icon_xyz' was drawn"), 1, err.getvalue()[:400])

    def test_notifications_are_told_apart_by_the_tab_that_posted_them(self):
        files = _files(extra='def tapped():\n    pass\n\n\n'
                             'button("n", command=lambda: notify("a", "b", on_tap=tapped), screen=home)')
        self.assertIn("java/ApkpyTabsActivity.java", files)
        java = files["java/Screen_homeActivity.java"]
        self.assertIn("ApkpyNotifications.attach(this, this::_apkpyNotificationDispatch);", java)
        library = files["java/ApkpyNotifications.java"]
        self.assertIn("public static void attach(ContextWrapper owner,Dispatch callback)", library)
        self.assertIn("private static Dispatch screen(Activity a,String target)", library)
        # A tap that opens the window reaches the tab it names.
        self.assertIn("setIntent(intent);", _method(files["java/ApkpyTabsActivity.java"],
                                                    "protected void onNewIntent(Intent intent)"))

    def test_what_a_tab_kept_over_a_rotation_waits_for_it(self):
        host = self.host = _files()["java/ApkpyTabsActivity.java"]
        self.assertIn("Object last = getLastCustomNonConfigurationInstance();", host)
        self.assertIn("tabs[i].onRetainCustomNonConfigurationInstance() : handed[i]", host)
        base = _files()["java/ApkpyTab.java"]
        self.assertIn("return host.apkpyKept(apkpyIndex);", base)


class EveryLibraryIsSorted(unittest.TestCase):
    """A library that takes an Activity is either given the host by a tab or
    keeps an Activity per tab. One that is neither would not compile in a tab."""

    TYPES = (r"(?:android\.app\.)?(?:androidx\.\w+(?:\.\w+)*\.)?"
             r"(?:Activity|AppCompatActivity|ComponentActivity|FragmentActivity)")

    def test_none_is_left_out(self):
        root = Path(tabs_feature.__file__).resolve().parent
        public = re.compile(r"public\s+(?:static\s+)?(?:final\s+)?(?:synchronized\s+)?(?:<[^>]+>\s*)?"
                            r"(?:[\w.<>\[\]]+\s+)?(\w+)\s*\(\s*(?:final\s+)?" + self.TYPES + r"\s+\w+")
        sorted_ = set(tabs_feature.HOST_LIBRARIES) | set(tabs_feature.SCREEN_LIBRARIES)
        # Activities of their own, never given a screen by a tab.
        own = {"ApkpyKitActivity", "ApkpyIncomingActivity", "ApkpyHealthPolicyActivity",
               "ApkpyAppLockStart", "ApkpyTabsActivity"}
        left = []
        for path in sorted(list(root.rglob("*.java")) + list(root.rglob("*.py"))):
            if path.name == "tabs.py":
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for found in public.finditer(text):
                classes = re.findall(r"\bclass\s+(\w+)", text[:found.start()])
                top = [c for c in classes if c.startswith("Apkpy")]
                owner = top[-1] if top else (classes[-1] if classes else "?")
                if owner not in sorted_ and owner not in own and found.group(1) not in (
                        "onActivityCreated", "onActivityStarted", "onActivityResumed",
                        "onActivityPaused", "onActivityStopped", "onActivitySaveInstanceState",
                        "onActivityDestroyed", "onActivityPreCreated", "onActivityPostCreated"):
                    left.append("%s: %s.%s" % (path.name, owner, found.group(1)))
        self.assertEqual(left, [])


class TheBarOfTheHost(unittest.TestCase):

    def test_a_docked_bar_takes_the_gesture_area_and_the_page_leaves_it(self):
        files = _files()
        host = files["java/ApkpyTabsActivity.java"]
        self.assertIn("_bv.setPadding(_bars.left, _bv.getPaddingTop(), _bars.right, "
                      "apkpyTyping ? 0 : _bars.bottom);", host)
        self.assertIn("getWindow().setNavigationBarColor(_apkpyNavBg);", _method(host, "private void barLook()"))
        page = files["java/Screen_homeActivity.java"]
        self.assertIn("apkpyPage.findViewById(R.id.bottom_nav)", page)
        self.assertIn("_hv.setPadding(_bars.left, _bars.top, _bars.right, 0);", page)

    def test_over_the_keyboard_the_bar_goes_where_the_page_keeps_it(self):
        # A screen with an app bar lifted its own bar over the keyboard; the
        # host's bar follows the place the page keeps for it, never lower.
        host = _files()["java/ApkpyTabsActivity.java"]
        self.assertIn("apkpyTyping = _bi.isVisible(androidx.core.view.WindowInsetsCompat.Type.ime());", host)
        follow = _method(host, "void apkpyFollowSpot()")
        self.assertIn("if (apkpyTyping && spot != null", follow)
        self.assertIn("lift = Math.min(0f, at[1] + spot.getHeight() - resting);", follow)
        self.assertIn("apkpyBar.setTranslationY(lift);", follow)
        # After the page moves, after the bar changes and after each tab.
        self.assertIn("spot.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> apkpyFollowSpot());", host)
        self.assertIn("apkpyFollowSpot();", _method(host, "private void show(int index)"))

    def test_a_floating_bar_keeps_clear_of_the_gesture_bar(self):
        files = _files(extra='style = """\nbottom_nav {\n    margin: 16px;\n    border-radius: 28px;\n}\n"""')
        host = files["java/ApkpyTabsActivity.java"]
        self.assertIn("_apkpyBarAt.bottomMargin = _apkpyBottom + _bars.bottom;", host)
        self.assertNotIn("_apkpySpot", files["java/Screen_homeActivity.java"])
        spot = re.search(r'<View\s+android:id="@\+id/bottom_nav".*?/>',
                         files["res/layout/activity_screen_home.xml"], re.S).group(0)
        self.assertIn('android:layout_marginBottom="16dp"', spot)

    def test_the_glass_drop_slides_on_the_one_bar(self):
        files = _files(extra='style = """\nbottom_nav {\n    glass: liquid;\n    margin: 16px;\n'
                             '    border-radius: 28px;\n}\n"""')
        host = files["java/ApkpyTabsActivity.java"]
        self.assertIn("ApkpyGlass.bar(bottomNav, first, ", host)
        self.assertIn("ApkpyGlass.barTo(apkpyBar, index);", host)
        self.assertIn("static void barTo(View view, int index)", files["java/ApkpyGlass.java"])


def _androidx_classpath():
    """android.jar and the AndroidX jars a Gradle build left in its cache."""
    sdk = Path(os.environ.get("ANDROID_HOME")
               or Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk")
    platforms = sorted(sdk.glob("platforms/android-*/android.jar"),
                       key=lambda p: int(re.sub(r"\D", "", p.parent.name) or 0))
    cache = Path.home() / ".gradle" / "caches"
    jars = glob.glob(str(cache / "transforms-*" / "*" / "transformed" / "*" / "jars" / "classes.jar"))
    for group in ("androidx.*", "com.google.android.material"):
        jars += [j for j in glob.glob(str(cache / "modules-2" / "files-2.1" / group / "*" / "*" / "*" / "*.jar"))
                 if not j.endswith(("-sources.jar", "-javadoc.jar"))]
    if not platforms or not any("appcompat" in j for j in jars):
        return None
    return os.pathsep.join([str(platforms[-1])] + jars)


def _stub_r(texts):
    """An R with every R.kind.name the sources read."""
    kinds = {}
    for text in texts:
        for kind, name in re.findall(r"(?<![\w.])R\.(\w+)\.(\w+)", text):
            kinds.setdefault(kind, set()).add(name)
    out = ["package com.apkpy.app;", "public final class R {"]
    number = 0x7f000001
    for kind, names in sorted(kinds.items()):
        out.append("  public static final class %s {" % kind)
        for name in sorted(names):
            out.append("    public static final int %s = %d;" % (name, number))
            number += 1
        out.append("  }")
    out.append("}")
    return "\n".join(out)


def _javac():
    jbr = Path(r"C:\Program Files\Android\Android Studio\jbr\bin\javac.exe")
    return str(jbr) if jbr.exists() else shutil.which("javac")


@unittest.skipUnless(_javac() and _androidx_classpath(), "no JDK, Android SDK or AndroidX jars here")
class TheHostAndATabCompile(unittest.TestCase):

    def test_javac_takes_them(self):
        files = _files()
        names = ["ApkpyTab", "ApkpyTabsActivity"]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src" / "com" / "apkpy" / "app"
            src.mkdir(parents=True)
            paths = []
            for name in names:
                path = src / (name + ".java")
                path.write_text(files["java/%s.java" % name], encoding="utf-8")
                paths.append(str(path))
            # The two tabs as the host names them, and the R it reads.
            for sid in ("home", "other"):
                path = src / ("Screen_%sActivity.java" % sid)
                path.write_text("package com.apkpy.app;\npublic class Screen_%sActivity extends ApkpyTab {\n"
                                "    public Screen_%sActivity(ApkpyTabsActivity host) { super(host); }\n}\n"
                                % (sid, sid), encoding="utf-8")
                paths.append(str(path))
            r = src / "R.java"
            r.write_text(_stub_r(files["java/%s.java" % n] for n in names), encoding="utf-8")
            paths.append(str(r))
            out = Path(tmp) / "classes"
            out.mkdir()
            args = Path(tmp) / "args.txt"   # the classpath is longer than a Windows command line
            args.write_text('-cp "%s"\n' % _androidx_classpath().replace("\\", "/")
                            + "\n".join('"%s"' % p.replace("\\", "/") for p in paths), encoding="utf-8")
            result = subprocess.run(
                [_javac(), "-encoding", "UTF-8", "-source", "8", "-target", "8", "-nowarn", "-proc:none",
                 "-d", str(out), "@" + str(args)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, (result.stdout + result.stderr)[-2500:])


if __name__ == "__main__":
    unittest.main()
