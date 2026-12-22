"""The tabs of a bottom_nav in one Activity.

Each tab of a bottom bar used to be an Activity of its own, with a bar of its
own. The first visit to a tab made a window, the screen and a new
BottomNavigationView (more than half of the inflating, measured on an
emulator); every later visit was a window brought forward by the window
manager (~150 ms). An app made by hand swaps views in one window: one frame.

Now one Activity, ApkpyTabsActivity, holds the bar -- made once -- and a page
for each tab. A tab's code is the code its screen always had: the class keeps
its name, Screen_<id>Activity, and its body, and only its parent changes, to
ApkpyTab. ApkpyTab is a Context (the host's) that answers what the code asks
an Activity for: its views are looked for in its own page first (every tab
has a lbl1), and what only an Activity can do is passed to the host.

The old names stay in the manifest as <activity-alias> of the host. A
notification, a shortcut or a navigate() that opens Screen_searchActivity
reaches the host, which reads the name it was opened by and shows that tab.

In a tab's own layout the bar's place is kept by an empty view with the bar's
id, as tall as the real bar, so what sat above the bar (the content, a mini
player) is laid out exactly as it was.

A tab is made the first time it is shown. Hidden, it is paused and stopped;
shown, started and resumed: what an Activity covered and uncovered was told.
Back walks the tabs as the Previewer does (ui.AppPreview._remember_for_back).
"""

import re
NAME = "ApkpyTabsActivity"
BASE = "ApkpyTab"
LAYOUT = "apkpy_tabs"
PAGES_ID = "apkpy_pages"


# Libraries that take the screen's Activity only to reach the phone with it --
# a window, a theme, a trampoline Activity for a result. The host is that
# Activity for every tab, so a tab hands them the host.
HOST_LIBRARIES = (
    "ApkpyBilling", "ApkpyBrowser", "ApkpyCalendar", "ApkpyCall", "ApkpyClipboard",
    "ApkpyClock", "ApkpyDownloads", "ApkpyGallery", "ApkpyHandoff", "ApkpyHaptics",
    "ApkpyHealth", "ApkpyIncoming", "ApkpyKit", "ApkpyPrinting", "ApkpyRecorder",
    "ApkpySaveFile", "ApkpyScreenMotion", "ApkpySpeech", "ApkpyTile", "ApkpyUpdates",
    "ApkpyWidget", "ApkpyZoom",
)

# Libraries that keep a screen's state under its Activity, or follow the
# Activity's life (a timer runs while its screen is on show). Two tabs would
# be one screen to them: an app whose tabs use one keeps an Activity per tab.
SCREEN_LIBRARIES = (
    "ApkpyAds", "ApkpyAppLock", "ApkpyAuth", "ApkpyDisplay", "ApkpyNetwork",
    "ApkpyNfc", "ApkpyTimers", "ApkpyWallpaper",
)

# What else in a screen's code is only an Activity's: the app's own Java with
# `activity` in hand (native.use), and Android's calls that want an Activity.
# ActivityCompat is a ContextCompat too: what it has from there takes a Context.
_CONTEXT_COMPAT = (
    "checkSelfPermission", "createDeviceProtectedStorageContext", "getAttributionTag",
    "getCodeCacheDir", "getColor", "getColorStateList", "getContextForLanguage", "getDataDir",
    "getDisplayOrDefault", "getDrawable", "getExternalCacheDirs", "getExternalFilesDirs",
    "getMainExecutor", "getNoBackupFilesDir", "getObbDirs", "getString", "getSystemService",
    "getSystemServiceName", "isDeviceProtectedStorage", "registerReceiver", "startActivities",
    "startActivity", "startForegroundService",
)
_ACTIVITY_ONLY = re.compile(
    r"android\.app\.Activity\s+activity\s*=\s*this\b"
    r"|\bActivityCompat\.(?!(?:%s)\()\w+\(\s*(?:this|Screen_\w+Activity\.this)\b"
    r"|\bnew\s+BiometricPrompt\(\s*(?:this|Screen_\w+Activity\.this)\b"
    r"|\bActivityOptions(?:Compat)?\.makeSceneTransitionAnimation\(\s*(?:this|Screen_\w+Activity\.this)\b"
    % "|".join(_CONTEXT_COMPAT))


def _calls(names, class_name):
    """`Lib.method(this` and `new Lib(this`, `this` or the class's own."""
    me = r"(?:this|%s\.this)\b" % re.escape(class_name)
    libs = "|".join(names)
    return re.compile(r"((?<![\w.])(?:[a-z][\w]*\.)*(?:%s)(?:\.\w+)?\(\s*)%s" % (libs, me)
                      + r"|(\bnew\s+(?:[a-z][\w]*\.)*(?:%s)\(\s*)%s" % (libs, me))


def adapt_tab_java(java, class_name):
    """A tab's Java, where it still asked for itself as an Activity.

    The code of a screen is written once for both: what only an Activity can
    ask is asked by the tab, which hands it to the host and routes the answer
    back to the tab that asked; a library that only reaches the phone through
    the Activity is given the host.
    """
    for call in ("requestPermissions", "shouldShowRequestPermissionRationale"):
        java = java.replace("ActivityCompat.%s(this, " % call, "%s(" % call)
        java = java.replace("ActivityCompat.%s(%s.this, " % (call, class_name),
                            "%s.this.%s(" % (class_name, call))
    return _calls(HOST_LIBRARIES, class_name).sub(
        lambda m: (m.group(1) or m.group(2)) + "host", java)


def needs_an_activity(java, class_name):
    """What in a tab's adapted Java still needs the tab to be an Activity
    ("" when nothing does)."""
    found = _calls(SCREEN_LIBRARIES, class_name).search(java) or _ACTIVITY_ONLY.search(java)
    return found.group(0) if found else ""


class KeepActivities(Exception):
    """A tab uses what needs an Activity of its own: every tab keeps one."""


def applies(bottom_nav, drawer, orientations=None):
    """Whether this app's tabs go in one Activity.

    A drawer wraps each screen's whole layout, bar and all, and carries its
    own Back; tabs that turn the phone different ways cannot share a window.
    Those apps keep an Activity per tab.
    """
    if not bottom_nav or drawer:
        return False
    ids = list(bottom_nav.get('screen_ids') or [])
    if len(ids) < 2 or len(set(ids)) != len(ids):
        return False
    if orientations:
        if len({orientations.get(sid, '') for sid in ids}) > 1:
            return False
    return True


def base_java(package):
    """ApkpyTab: what a tab's code finds where its Activity used to be."""
    return _BASE_JAVA.replace("__PACKAGE__", package)


def host_java(package, tab_ids, start_index, bar_lines, look_lines=(), switch_lines=(),
              heroes=False):
    """ApkpyTabsActivity for these tabs.

    ``bar_lines`` make the bar ready (`bottomNav` is the bar, `first` the tab
    shown first); ``look_lines`` are the bar's say over the window, said after
    each tab's own; ``switch_lines`` run each time another tab is shown
    (`index` is its place on the bar).
    """
    makers = "\n".join(
        "            case %d: return new Screen_%sActivity(this);" % (i, sid)
        for i, sid in enumerate(tab_ids))
    menu_ids = "\n".join(
        "            case %d: return R.id.nav_%s;" % (i, sid) for i, sid in enumerate(tab_ids))
    names = ", ".join('"Screen_%sActivity"' % sid for sid in tab_ids)
    early = ("        getWindow().requestFeature(android.view.Window.FEATURE_ACTIVITY_TRANSITIONS);\n"
             if heroes else "")
    return (_HOST_JAVA
            .replace("__PACKAGE__", package)
            .replace("__NAMES__", names)
            .replace("__START__", str(int(start_index)))
            .replace("__MAKERS__", makers)
            .replace("__MENU_IDS__", menu_ids)
            .replace("__EARLY__", early)
            .replace("__BAR__", "\n".join(bar_lines))
            .replace("__LOOK__", "\n".join(look_lines))
            .replace("__SWITCH__", "\n".join(switch_lines)))


def host_layout_xml(bar_xml_lines):
    """The host's window: the pages, and the bar over their bottom edge."""
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"',
        '    xmlns:app="http://schemas.android.com/apk/res-auto"',
        '    android:layout_width="match_parent"',
        '    android:layout_height="match_parent"',
        # A glass bar swells past its edges when pressed.
        '    android:clipChildren="false"',
        '    android:clipToPadding="false">',
        '',
        '    <FrameLayout',
        '        android:id="@+id/%s"' % PAGES_ID,
        '        android:layout_width="match_parent"',
        '        android:layout_height="match_parent" />',
        '',
    ] + list(bar_xml_lines) + ['</FrameLayout>', ''])


def spot_xml(indent, margins=None, height_dp=64):
    """The bar's place in a tab's layout: nothing to see, the bar's size."""
    lines = [
        f'{indent}<View',
        f'{indent}    android:id="@+id/bottom_nav"',
        f'{indent}    android:layout_width="match_parent"',
        f'{indent}    android:layout_height="{int(height_dp)}dp"',
        f'{indent}    android:layout_alignParentBottom="true"',
    ]
    if margins:
        lines += [
            f'{indent}    android:layout_marginLeft="{int(margins)}dp"',
            f'{indent}    android:layout_marginRight="{int(margins)}dp"',
            f'{indent}    android:layout_marginBottom="{int(margins)}dp"',
        ]
    lines += [
        f'{indent}    android:visibility="invisible"',
        f'{indent}    android:importantForAccessibility="no" />',
    ]
    return lines


def page_insets_lines(indent="        "):
    """A page beside a docked bar leaves the gesture area to the bar.

    What the screen's root did when the bar was its child: the system bars'
    top and sides as its padding, not the bottom, which the bar -- the host's
    now -- takes as its own. The bar's place is as tall as the bar.
    """
    return [
        f"{indent}final android.view.View _apkpySpot = apkpyPage.findViewById(R.id.bottom_nav);",
        f"{indent}final android.view.View _apkpyNavHost = _apkpySpot == null ? null"
        " : (android.view.View) _apkpySpot.getParent();",
        f"{indent}if (_apkpyNavHost != null && _apkpyNavHost.getFitsSystemWindows()) {{",
        f"{indent}    androidx.core.view.ViewCompat.setOnApplyWindowInsetsListener(_apkpyNavHost, (_hv, _hi) -> {{",
        f"{indent}        androidx.core.graphics.Insets _bars = _hi.getInsets(",
        f"{indent}                androidx.core.view.WindowInsetsCompat.Type.systemBars()",
        f"{indent}                | androidx.core.view.WindowInsetsCompat.Type.displayCutout());",
        f"{indent}        _hv.setPadding(_bars.left, _bars.top, _bars.right, 0);",
        f"{indent}        return androidx.core.view.WindowInsetsCompat.CONSUMED;",
        f"{indent}    }});",
        f"{indent}    androidx.core.view.ViewCompat.requestApplyInsets(_apkpyNavHost);",
        f"{indent}}}",
    ]


def manifest_lines(tab_ids, start_screen_id, launch_attrs=''):
    """The host, and each tab's old name as an alias of it."""
    lines = [
        f'        <activity android:name=".{NAME}" android:launchMode="singleTop"'
        f'{launch_attrs} android:exported="false" />',
        '',
    ]
    for sid in tab_ids:
        alias = f".Screen_{sid}Activity"
        if sid == start_screen_id:
            lines += [
                f'        <activity-alias android:name="{alias}" android:targetActivity=".{NAME}"'
                ' android:exported="true">',
                '            <intent-filter>',
                '                <action android:name="android.intent.action.MAIN" />',
                '                <category android:name="android.intent.category.LAUNCHER" />',
                '            </intent-filter>',
                '        </activity-alias>',
                '',
            ]
        else:
            lines += [
                f'        <activity-alias android:name="{alias}" android:targetActivity=".{NAME}"'
                ' android:exported="false" />',
                '',
            ]
    return lines


_BASE_JAVA = r'''package __PACKAGE__;

import android.app.Activity;
import android.content.ComponentName;
import android.content.ContextWrapper;
import android.content.Intent;
import android.content.res.Configuration;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.LayoutInflater;
import android.view.MenuInflater;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import androidx.activity.OnBackPressedDispatcher;
import androidx.activity.result.ActivityResultCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.ActivityResultRegistry;
import androidx.activity.result.contract.ActivityResultContract;
import androidx.fragment.app.FragmentManager;
import androidx.lifecycle.Lifecycle;
import androidx.lifecycle.LifecycleOwner;
import androidx.lifecycle.LifecycleRegistry;

/** One tab of the bottom bar, in ApkpyTabsActivity's window.
 *
 *  The screen's code was written for an Activity of its own and still reads
 *  as one: this stands in for the Activity it no longer is. It is a Context
 *  (the host's); its views are found in its own page first, because every
 *  tab has a lbl1; what only an Activity can do goes to the host. */
public abstract class ApkpyTab extends ContextWrapper
        implements LifecycleOwner, androidx.activity.result.ActivityResultCaller {
    public static final int RESULT_OK = Activity.RESULT_OK;
    public static final int RESULT_CANCELED = Activity.RESULT_CANCELED;
    public static final int RESULT_FIRST_USER = Activity.RESULT_FIRST_USER;

    /** The Activity, for what has to be one. */
    protected final ApkpyTabsActivity host;
    final FrameLayout apkpyPage;
    int apkpyIndex = -1;
    boolean apkpyEarlyDone, apkpyCreated, apkpyStarted, apkpyResumed;
    private final LifecycleRegistry apkpyLife = new LifecycleRegistry(this);
    private Intent apkpyIntent;
    private int apkpyKeys;

    protected ApkpyTab(ApkpyTabsActivity host) {
        super(host);
        this.host = host;
        this.apkpyIntent = host.getIntent();
        apkpyPage = new FrameLayout(host);
        // Every tab has a lbl1: kept by the window, one tab's views would be
        // given back to another's. The host keeps each page's on its own.
        apkpyPage.setSaveFromParentEnabled(false);
    }

    @Override
    public Lifecycle getLifecycle() {
        return apkpyLife;
    }

    final void apkpyMove(Lifecycle.Event event) {
        apkpyLife.handleLifecycleEvent(event);
    }

    // An Activity's life, told by the host. ------------------------------

    /** What onCreate did before super.onCreate (the appearance, the language). */
    protected void apkpyEarly(Bundle savedInstanceState) {}
    /** The window's bars and colours, as this tab wants them. */
    protected void apkpyWindowLook() {}
    protected void onCreate(Bundle savedInstanceState) {}
    protected void onPostCreate(Bundle savedInstanceState) {}
    protected void onStart() {}
    protected void onResume() {}
    protected void onPostResume() {}
    protected void onPause() {}
    protected void onStop() {}
    protected void onDestroy() {}
    protected void onSaveInstanceState(Bundle outState) {}
    protected void onRestoreInstanceState(Bundle savedInstanceState) {}
    protected void onNewIntent(Intent intent) {}
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {}
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {}
    public void onWindowFocusChanged(boolean hasFocus) {}
    public void onConfigurationChanged(Configuration newConfig) {}
    public void onUserInteraction() {}
    public boolean dispatchTouchEvent(MotionEvent event) {
        return host.apkpyTouch(event);
    }
    public boolean dispatchKeyEvent(KeyEvent event) {
        return host.apkpyKey(event);
    }

    // What the code asks an Activity for. --------------------------------

    @SuppressWarnings("unchecked")
    public <T extends View> T findViewById(int id) {
        if (id == android.R.id.content) return (T) apkpyPage;
        if (id == R.id.bottom_nav && host.apkpyBar != null) return (T) host.apkpyBar;
        View found = apkpyPage.findViewById(id);
        if (found != null) return (T) found;
        // Android's own views (the window's), never another tab's.
        return (id >>> 24) == 0x01 ? (T) host.findViewById(id) : null;
    }

    public <T extends View> T requireViewById(int id) {
        T found = findViewById(id);
        if (found == null) throw new IllegalArgumentException("ID does not reference a View inside this tab");
        return found;
    }

    public void setContentView(int layoutResID) {
        apkpyPage.removeAllViews();
        host.getLayoutInflater().inflate(layoutResID, apkpyPage, true);
        host.apkpyFitBar(this);
    }

    public void setContentView(View view) {
        apkpyPage.removeAllViews();
        apkpyPage.addView(view);
    }

    public void addContentView(View view, ViewGroup.LayoutParams params) {
        apkpyPage.addView(view, params);
    }

    public Window getWindow() { return host.getWindow(); }
    public WindowManager getWindowManager() { return host.getWindowManager(); }
    public View getCurrentFocus() { return host.getCurrentFocus(); }
    public LayoutInflater getLayoutInflater() { return host.getLayoutInflater(); }
    public MenuInflater getMenuInflater() { return host.getMenuInflater(); }
    public void runOnUiThread(Runnable action) { host.runOnUiThread(action); }
    public FragmentManager getSupportFragmentManager() { return host.getSupportFragmentManager(); }
    public OnBackPressedDispatcher getOnBackPressedDispatcher() { return host.getOnBackPressedDispatcher(); }
    public ActivityResultRegistry getActivityResultRegistry() { return host.getActivityResultRegistry(); }
    public android.app.Application getApplication() { return host.getApplication(); }
    public androidx.appcompat.app.ActionBar getSupportActionBar() { return host.getSupportActionBar(); }
    public ComponentName getComponentName() { return new ComponentName(host, getClass()); }

    /** Registered with the host under a name of this tab's, so a result that
     *  comes back after the app was rebuilt finds the same callback. */
    @Override
    public final <I, O> ActivityResultLauncher<I> registerForActivityResult(
            ActivityResultContract<I, O> contract, ActivityResultCallback<O> callback) {
        return registerForActivityResult(contract, host.getActivityResultRegistry(), callback);
    }

    @Override
    public final <I, O> ActivityResultLauncher<I> registerForActivityResult(
            ActivityResultContract<I, O> contract, ActivityResultRegistry registry,
            ActivityResultCallback<O> callback) {
        return registry.register(
                "apkpy_tab_" + getClass().getSimpleName() + "_" + (apkpyKeys++), this, contract, callback);
    }

    /** What this tab hands over when the window is rebuilt (a rotation). */
    public Object onRetainCustomNonConfigurationInstance() { return null; }
    /** What it handed over before, kept by the host for it. */
    public Object getLastCustomNonConfigurationInstance() { return host.apkpyKept(apkpyIndex); }

    public void requestPermissions(String[] permissions, int requestCode) {
        host.apkpyAsk(this, permissions, requestCode);
    }

    public boolean shouldShowRequestPermissionRationale(String permission) {
        return host.shouldShowRequestPermissionRationale(permission);
    }

    public void startActivityForResult(Intent intent, int requestCode) {
        host.apkpyStartForResult(this, intent, requestCode, null);
    }

    public void startActivityForResult(Intent intent, int requestCode, Bundle options) {
        host.apkpyStartForResult(this, intent, requestCode, options);
    }

    /** A tab's finish() is Back from it: the tab before, or out of the app. */
    public void finish() { host.apkpyFinish(this); }
    public void finishAfterTransition() { host.apkpyFinish(this); }
    public void finishAffinity() { host.finishAffinity(); }
    public boolean isFinishing() { return host.isFinishing(); }
    public boolean isDestroyed() { return host.isDestroyed(); }
    public boolean isChangingConfigurations() { return host.isChangingConfigurations(); }
    public void recreate() { host.recreate(); }
    public Intent getIntent() { return apkpyIntent; }
    public void setIntent(Intent intent) { apkpyIntent = intent; }
    public void setTitle(CharSequence title) { host.setTitle(title); }
    public void setResult(int resultCode) { host.setResult(resultCode); }
    public void setResult(int resultCode, Intent data) { host.setResult(resultCode, data); }
    public void overridePendingTransition(int enterAnim, int exitAnim) { host.overridePendingTransition(enterAnim, exitAnim); }
    public void setRequestedOrientation(int orientation) { host.setRequestedOrientation(orientation); }
    public int getRequestedOrientation() { return host.getRequestedOrientation(); }
    public boolean moveTaskToBack(boolean nonRoot) { return host.moveTaskToBack(nonRoot); }
    public int getTaskId() { return host.getTaskId(); }
    public void invalidateOptionsMenu() { host.invalidateOptionsMenu(); }
    public void postponeEnterTransition() { host.postponeEnterTransition(); }
    public void startPostponedEnterTransition() { host.startPostponedEnterTransition(); }
}
'''


_HOST_JAVA = r'''package __PACKAGE__;

import android.content.Intent;
import android.content.res.Configuration;
import android.os.Bundle;
import android.os.Parcelable;
import android.util.SparseArray;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import androidx.activity.OnBackPressedCallback;
import androidx.appcompat.app.AppCompatActivity;
import androidx.lifecycle.Lifecycle;
import com.google.android.material.bottomnavigation.BottomNavigationView;
import java.util.ArrayList;

/** The bottom bar's tabs in one window.
 *
 *  The bar is made once; each tab is a page of its own, made the first time
 *  it is shown. Opened by a tab's old name (an alias in the manifest), the
 *  host shows that tab. */
public class ApkpyTabsActivity extends AppCompatActivity {
    private static final String[] NAMES = {__NAMES__};
    private static final int START = __START__;

    private final ApkpyTab[] tabs = new ApkpyTab[NAMES.length];
    /** Kept state of tabs not made yet, from before the app was rebuilt. */
    private final Bundle[] waiting = new Bundle[NAMES.length];
    private final ArrayList<Integer> history = new ArrayList<>();
    /** What each tab handed over when the window was last rebuilt. Android
     *  forgets it once the window is back, and a tab is made later. */
    private Object[] handed = new Object[NAMES.length];
    private final SparseArray<ApkpyTab> askers = new SparseArray<>();
    private int current = -1;
    private boolean started, resumed, selecting;
    BottomNavigationView apkpyBar;
    /** The keyboard is open; the bar has been lifted over it. */
    boolean apkpyTyping;
    private boolean lifted;
    private FrameLayout pages;

    private final OnBackPressedCallback back = new OnBackPressedCallback(false) {
        @Override
        public void handleOnBackPressed() {
            apkpyBack();
        }
    };

    private ApkpyTab make(int index) {
        switch (index) {
__MAKERS__
        }
        throw new IllegalArgumentException("no tab " + index);
    }

    private static int menuId(int index) {
        switch (index) {
__MENU_IDS__
        }
        return 0;
    }

    private static int indexOfMenu(int id) {
        for (int i = 0; i < NAMES.length; i++) if (menuId(i) == id) return i;
        return -1;
    }

    /** The tab an intent names: the alias it came by. */
    private static int indexOf(Intent intent) {
        if (intent == null || intent.getComponent() == null) return -1;
        String name = intent.getComponent().getClassName();
        String simple = name.substring(name.lastIndexOf('.') + 1);
        for (int i = 0; i < NAMES.length; i++) if (NAMES[i].equals(simple)) return i;
        return -1;
    }

    /** The tab a started intent names, when it names one of this window's. */
    private int tabOf(Intent intent) {
        if (intent == null || intent.getComponent() == null) return -1;
        if (!getPackageName().equals(intent.getComponent().getPackageName())) return -1;
        return indexOf(intent);
    }

    private ApkpyTab tab(int index) {
        ApkpyTab made = tabs[index];
        if (made == null) {
            made = make(index);
            made.apkpyIndex = index;
            tabs[index] = made;
        }
        return made;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        int first = savedInstanceState != null ? savedInstanceState.getInt("apkpy_tab", -1) : -1;
        if (first < 0) first = indexOf(getIntent());
        if (first < 0) first = START;
        if (savedInstanceState != null) {
            ArrayList<Integer> kept = savedInstanceState.getIntegerArrayList("apkpy_history");
            if (kept != null) history.addAll(kept);
            for (int i = 0; i < NAMES.length; i++) waiting[i] = savedInstanceState.getBundle("apkpy_tab_" + i);
        }
        // The first tab says how the app looks before the window is made.
        tab(first).apkpyEarlyDone = true;
        tabs[first].apkpyEarly(own(waiting[first]));
__EARLY__        super.onCreate(savedInstanceState);
        Object last = getLastCustomNonConfigurationInstance();
        if (last instanceof Object[] && ((Object[]) last).length == NAMES.length) handed = (Object[]) last;
        setContentView(R.layout.apkpy_tabs);
        pages = findViewById(R.id.apkpy_pages);
        BottomNavigationView bottomNav = findViewById(R.id.bottom_nav);
        apkpyBar = bottomNav;
__BAR__
        bottomNav.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            if (b - t != ob - ot) for (ApkpyTab made : tabs) if (made != null) apkpyFitBar(made);
            apkpyFollowSpot();
        });
        bottomNav.setOnItemSelectedListener(item -> {
            if (selecting) return true;
            int index = indexOfMenu(item.getItemId());
            if (index >= 0) apkpyShow(index, null);
            return true;
        });
        getOnBackPressedDispatcher().addCallback(back);
        show(first);
    }

    Object apkpyKept(int index) {
        return index >= 0 && index < handed.length ? handed[index] : null;
    }

    @SuppressWarnings("deprecation")
    @Override
    public Object onRetainCustomNonConfigurationInstance() {
        Object[] out = new Object[NAMES.length];
        for (int i = 0; i < NAMES.length; i++) {
            out[i] = tabs[i] != null && tabs[i].apkpyCreated
                    ? tabs[i].onRetainCustomNonConfigurationInstance() : handed[i];
        }
        return out;
    }

    private static Bundle own(Bundle kept) {
        return kept == null ? null : kept.getBundle("own");
    }

    /** Show a tab: from the bar, a navigate() or an intent by its name. */
    void apkpyShow(int index, Intent intent) {
        if (index == current) {
            if (intent != null) {
                tabs[index].setIntent(intent);
                tabs[index].onNewIntent(intent);
            }
            return;
        }
        // The Previewer's history: a tab already in it is gone back to,
        // anything else is stacked on the one being left.
        int at = history.indexOf(index);
        if (at >= 0) {
            while (history.size() > at) history.remove(history.size() - 1);
        } else if (current >= 0) {
            history.add(current);
        }
        if (intent != null && tabs[index] != null && tabs[index].apkpyCreated) {
            tabs[index].setIntent(intent);
            tabs[index].onNewIntent(intent);
        } else if (intent != null) {
            tab(index).setIntent(intent);
        }
        show(index);
    }

    /** Back from the tab on show: the one before it, or out of the app. */
    void apkpyBack() {
        if (history.isEmpty()) {
            finish();
            return;
        }
        show(history.remove(history.size() - 1));
    }

    void apkpyFinish(ApkpyTab from) {
        if (from == null || from.apkpyIndex == current) apkpyBack();
    }

    private void show(int index) {
        ApkpyTab leaving = current >= 0 ? tabs[current] : null;
        ApkpyTab coming = tab(index);
        if (leaving != null && leaving != coming) {
            pause(leaving);
            stop(leaving);
            leaving.apkpyPage.setVisibility(View.GONE);
        }
        current = index;
        boolean fresh = !coming.apkpyCreated;
        if (fresh) {
            if (coming.apkpyPage.getParent() == null) pages.addView(coming.apkpyPage,
                    new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            Bundle kept = waiting[index];
            waiting[index] = null;
            if (!coming.apkpyEarlyDone) {
                coming.apkpyEarlyDone = true;
                coming.apkpyEarly(own(kept));
            }
            coming.apkpyCreated = true;
            coming.onCreate(own(kept));
            coming.apkpyMove(Lifecycle.Event.ON_CREATE);
            View spot = coming.apkpyPage.findViewById(R.id.bottom_nav);
            if (spot != null && spot != apkpyBar) {
                spot.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> apkpyFollowSpot());
            }
            // The window gave out the system bars' room before this page was
            // there: without asking again, its content went under the clock.
            androidx.core.view.ViewCompat.requestApplyInsets(coming.apkpyPage);
            if (started) start(coming);
            if (kept != null) {
                SparseArray<Parcelable> views = kept.getSparseParcelableArray("views");
                if (views != null) coming.apkpyPage.restoreHierarchyState(views);
                coming.onRestoreInstanceState(own(kept));
            }
            coming.onPostCreate(own(kept));
        } else {
            coming.apkpyWindowLook();
        }
        coming.apkpyPage.setVisibility(View.VISIBLE);
        if (started) start(coming);
        if (resumed) resume(coming);
        selecting = true;
        apkpyBar.setSelectedItemId(menuId(index));
        selecting = false;
        barLook();
        apkpyFollowSpot();
__SWITCH__
        back.setEnabled(!history.isEmpty());
    }

    /** The bar's say over the window, after the tab's: the colour under it. */
    private void barLook() {
        BottomNavigationView bottomNav = apkpyBar;
__LOOK__
    }

    private void start(ApkpyTab t) {
        if (t.apkpyStarted || !t.apkpyCreated) return;
        t.apkpyStarted = true;
        t.onStart();
        t.apkpyMove(Lifecycle.Event.ON_START);
    }

    private void resume(ApkpyTab t) {
        if (t.apkpyResumed || !t.apkpyStarted) return;
        t.apkpyResumed = true;
        t.onResume();
        t.apkpyMove(Lifecycle.Event.ON_RESUME);
        t.onPostResume();
    }

    private void pause(ApkpyTab t) {
        if (!t.apkpyResumed) return;
        t.apkpyResumed = false;
        t.apkpyMove(Lifecycle.Event.ON_PAUSE);
        t.onPause();
    }

    private void stop(ApkpyTab t) {
        if (!t.apkpyStarted) return;
        t.apkpyStarted = false;
        t.apkpyMove(Lifecycle.Event.ON_STOP);
        t.onStop();
    }

    private ApkpyTab shown() {
        return current >= 0 ? tabs[current] : null;
    }

    /** Over the keyboard the bar goes where the tab on show keeps its place.
     *  A screen with an app bar keeps it above the keyboard, as it kept its
     *  own bar there; any other leaves it under the keyboard. */
    void apkpyFollowSpot() {
        if (apkpyBar == null) return;
        float lift = 0f;
        ApkpyTab t = shown();
        View spot = t == null ? null : t.apkpyPage.findViewById(R.id.bottom_nav);
        if (apkpyTyping && spot != null && spot != apkpyBar && spot.getHeight() > 0) {
            int[] at = new int[2];
            spot.getLocationInWindow(at);
            int[] bar = new int[2];
            apkpyBar.getLocationInWindow(bar);
            float resting = bar[1] - apkpyBar.getTranslationY() + apkpyBar.getHeight();
            lift = Math.min(0f, at[1] + spot.getHeight() - resting);
        }
        if (lift != 0f || lifted) {
            lifted = lift != 0f;
            apkpyBar.setTranslationY(lift);
        }
    }

    /** The bar's place in a tab's layout is as tall as the bar. */
    void apkpyFitBar(ApkpyTab t) {
        if (apkpyBar == null) return;
        View spot = t.apkpyPage.findViewById(R.id.bottom_nav);
        int height = apkpyBar.getHeight();
        if (spot == null || height <= 0) return;
        ViewGroup.LayoutParams params = spot.getLayoutParams();
        if (params != null && params.height != height) {
            params.height = height;
            spot.setLayoutParams(params);
        }
    }

    @Override
    protected void onStart() {
        super.onStart();
        started = true;
        if (shown() != null) start(shown());
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumed = true;
        if (shown() != null) resume(shown());
    }

    @Override
    protected void onPause() {
        if (shown() != null) pause(shown());
        resumed = false;
        super.onPause();
    }

    @Override
    protected void onStop() {
        if (shown() != null) stop(shown());
        started = false;
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        for (ApkpyTab t : tabs) {
            if (t == null || !t.apkpyCreated) continue;
            pause(t);
            stop(t);
            t.apkpyMove(Lifecycle.Event.ON_DESTROY);
            t.onDestroy();
        }
        super.onDestroy();
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putInt("apkpy_tab", current);
        outState.putIntegerArrayList("apkpy_history", new ArrayList<>(history));
        for (int i = 0; i < NAMES.length; i++) {
            ApkpyTab t = tabs[i];
            if (t != null && t.apkpyCreated) {
                Bundle kept = new Bundle();
                Bundle own = new Bundle();
                t.onSaveInstanceState(own);
                kept.putBundle("own", own);
                SparseArray<Parcelable> views = new SparseArray<>();
                t.apkpyPage.saveHierarchyState(views);
                kept.putSparseParcelableArray("views", views);
                outState.putBundle("apkpy_tab_" + i, kept);
            } else if (waiting[i] != null) {
                outState.putBundle("apkpy_tab_" + i, waiting[i]);
            }
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        int index = indexOf(intent);
        if (index >= 0) apkpyShow(index, intent);
    }

    /** Another tab, named by a tab's code: shown here, not opened anew. */
    @Override
    public void startActivity(Intent intent, Bundle options) {
        int index = tabOf(intent);
        if (index >= 0) {
            apkpyShow(index, intent);
            return;
        }
        super.startActivity(intent, options);
    }

    @Override
    public void startActivity(Intent intent) {
        startActivity(intent, null);
    }

    void apkpyStartForResult(ApkpyTab from, Intent intent, int requestCode, Bundle options) {
        askers.put(requestCode, from);
        super.startActivityForResult(intent, requestCode, options);
    }

    void apkpyAsk(ApkpyTab from, String[] permissions, int requestCode) {
        askers.put(requestCode, from);
        androidx.core.app.ActivityCompat.requestPermissions(this, permissions, requestCode);
    }

    private ApkpyTab askedBy(int requestCode) {
        ApkpyTab from = askers.get(requestCode);
        askers.remove(requestCode);
        return from != null && from.apkpyCreated ? from : shown();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        ApkpyTab to = askedBy(requestCode);
        if (to != null) to.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        ApkpyTab to = askedBy(requestCode);
        if (to != null) to.onRequestPermissionsResult(requestCode, permissions, grantResults);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (shown() != null) shown().onWindowFocusChanged(hasFocus);
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        for (ApkpyTab t : tabs) if (t != null && t.apkpyCreated) t.onConfigurationChanged(newConfig);
    }

    @Override
    public void onUserInteraction() {
        super.onUserInteraction();
        if (shown() != null) shown().onUserInteraction();
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        return shown() != null ? shown().dispatchTouchEvent(event) : super.dispatchTouchEvent(event);
    }

    boolean apkpyTouch(MotionEvent event) {
        return super.dispatchTouchEvent(event);
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        return shown() != null ? shown().dispatchKeyEvent(event) : super.dispatchKeyEvent(event);
    }

    boolean apkpyKey(KeyEvent event) {
        return super.dispatchKeyEvent(event);
    }
}
'''
