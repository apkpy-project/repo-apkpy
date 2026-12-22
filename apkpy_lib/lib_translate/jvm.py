"""Run the Java of a one-screen app on the PC's JVM, button by button.

The phone is not needed to know what a translated function answers: the
methods a button reaches are copied into one class with a ``main`` that
presses every button in turn and prints what the label then shows. The
values classes ApkPy writes (``ApkpyValues``, ``ApkpyList``, ...) come along;
``android.util.Log`` is a stub.

The Java needs org.json, which Android has and a JDK does not: Android's own
is fetched once from Maven Central (:data:`ANDROID_JSON`), or one is named
with ``APKPY_ORG_JSON_JAR``. With no JDK, or no jar and no connection,
:func:`tools` answers None and nothing is run.
"""

import glob
import hashlib
import io
import os
import re
import shutil
import subprocess
import tempfile

_FIELD = re.compile(r"^    (?:private |public |protected )?(?:static )?(?:final )?"
                    r"([\w.]+(?:<[^;=]*>)?(?:\[\])*) (\w+)( = .*)?;$")
_PLAIN_TYPES = ("String", "int", "long", "double", "boolean", "Object", "String[]",
                "Integer", "Long", "Double", "Boolean")
_LOG = ("package android.util;\npublic final class Log {\n"
        "    public static int i(String tag, String message) { return 0; }\n"
        "    public static int d(String tag, String message) { return 0; }\n"
        "    public static int w(String tag, String message) { return 0; }\n"
        "    public static int e(String tag, String message) { return 0; }\n}\n")


#: Android's org.json, as Google published it with the SDK in 2013 (Apache
#: License 2.0): 18 KB on Maven Central, fetched once into ~/.apkpy/translate.
#: It has Android's methods and not the others of the org.json of
#: json.org, so Java the phone could not compile does not compile here
#: either. Like that one, it keeps a dict's keys in a HashMap: the order is
#: compared apart (see _only_dict_order).
ANDROID_JSON = ("com.vaadin.external.google", "android-json", "0.0.20131108.vaadin1")
ANDROID_JSON_SIZE = 18279
ANDROID_JSON_SHA1 = "fa26d351fe62a6a17f5cda1287c1c6110dec413f"


def _android_json(log=None, fetch=True):
    """The path of Android's org.json, fetched the first time; None offline.
    With *fetch* False, only a copy already kept is used."""
    from .. import pinned_files
    target = os.path.join(pinned_files.home(), "translate",
                          "%s-%s.jar" % ANDROID_JSON[1:])

    def accept(data):
        return len(data) == ANDROID_JSON_SIZE \
            and hashlib.sha1(data).hexdigest() == ANDROID_JSON_SHA1

    if not fetch:
        try:
            with open(target, "rb") as handle:
                return target if accept(handle.read(ANDROID_JSON_SIZE + 1)) else None
        except OSError:
            return None

    def announce():
        if log:
            log("Fetching Android's org.json (18 KB, Maven Central) once, to run the "
                "Java on this computer...")

    try:
        pinned_files.fetch_maven(*ANDROID_JSON, target=target, limit=ANDROID_JSON_SIZE,
                                 accept=accept, announce=announce)
    except pinned_files.Unavailable as exc:
        if log:
            log("Android's org.json could not be fetched: %s." % exc)
        return None
    return target


def _org_json_jar(log=None, fetch=True):
    """APKPY_ORG_JSON_JAR, Android's org.json, or the one Gradle keeps."""
    named = os.environ.get("APKPY_ORG_JSON_JAR")
    if named and os.path.isfile(named):
        return named
    android = _android_json(log, fetch)
    if android:
        return android
    cache = os.path.join(os.path.expanduser("~"), ".gradle", "caches", "modules-2",
                         "files-2.1", "org.json", "json")
    jars = sorted(glob.glob(os.path.join(cache, "*", "*", "json-*.jar")))
    return jars[-1] if jars else None


def tools(log=None, fetch=True):
    """(javac, java, org.json jar), or None when one of them is missing.
    *log* hears about a jar that has to be fetched; with *fetch* False
    nothing is (the tests)."""
    javac = java = None
    try:
        from .. import native_build
        home, _major = native_build.find_jdk()
    except Exception:                                # noqa: BLE001
        home = None
    if home:
        suffix = ".exe" if os.name == "nt" else ""
        javac = os.path.join(home, "bin", "javac" + suffix)
        java = os.path.join(home, "bin", "java" + suffix)
        if not (os.path.isfile(javac) and os.path.isfile(java)):
            javac = java = None
    javac = javac or shutil.which("javac")
    java = java or shutil.which("java")
    if not (javac and java):
        return None
    jar = _org_json_jar(log, fetch)
    if not (javac and java and jar):
        return None
    return javac, java, jar


def _method_starts(java):
    found = {}
    for m in re.finditer(r"^    (?:(?:private|public|protected|static|final|synchronized)\s+)*"
                         r"(?:<[^>]+>\s+)?[\w.]+(?:<[^\n]*?>)?(?:\[\])*\s+(\w+)\(", java, re.M):
        found.setdefault(m.group(1), []).append(m.start())
    return found


def _method_text(java, start):
    return java[start:java.index("\n    }\n", start) + 7]


def bundle(files, screen="home"):
    """(the class H, {file name: text} of the values classes) for *files*."""
    java = files["java/Screen_%sActivity.java" % screen]
    clicks = {}
    for m in re.finditer(r"(\w+)\.setOnClickListener\(new View\.OnClickListener\(\) \{\n"
                         r"\s*@Override\n\s*public void onClick\(View \w+\) \{\n(.*?)\n"
                         r"            \}\n        \}\);", java, re.S):
        clicks[m.group(1)] = m.group(2)
    if not clicks:
        raise ValueError("no button found in the generated Java")
    starts = _method_starts(java)
    skip = {"onCreate", "_apkpyRememberText", "onResume", "onPause", "onDestroy"}
    done, order = set(), []
    todo = [n for code in clicks.values() for n in re.findall(r"\b(\w+)\(", code)]
    while todo:
        name = todo.pop()
        if name in done or name in skip or name not in starts:
            continue
        done.add(name)
        for start in starts[name]:
            text = _method_text(java, start)
            order.append(text)
            todo.extend(re.findall(r"\b(\w+)\(", text))
    for m in re.finditer(r"^    (?:private |public )?(?:static )?(?:final )?class (\w+)",
                         java, re.M):
        if any(re.search(r"\b%s\b" % m.group(1), t) for t in order):
            order.append(java[m.start():java.index("\n    }\n", m.start()) + 7])
    fields = []
    for line in java.splitlines():
        found = _FIELD.match(line)
        if found and (found.group(1) in _PLAIN_TYPES
                      or found.group(1).startswith(("java.", "org.json.", "Apkpy"))):
            fields.append(line)
    buttons = sorted(clicks, key=lambda b: int(re.sub(r"\D", "", b) or 0))
    order += ["    void click_%s() throws Exception {\n%s\n    }\n" % (b, clicks[b])
              for b in buttons]
    body = "\n".join(fields + order)
    body = re.sub(r"\(\(android\.widget\.TextView\)findViewById\(R\.id\.\w+\)\)\.setText\(",
                  "show(", body)
    body = re.sub(r"\b(lbl\d+)\.setText\(", "show(", body)
    body = re.sub(r"_apkpyRememberText\(R\.id\.\w+\);", "", body)
    main = ('    String SHOWN = "";\n'
            '    void show(Object v) { SHOWN = String.valueOf(v); }\n'
            '    static String line(String s) {\n'
            '        return s.replace("\\\\", "\\\\\\\\").replace("\\n", "\\\\n").replace("\\r", "\\\\r");\n'
            '    }\n'
            '    public static void main(String[] args) throws Exception {\n'
            '        H app = new H();\n'
            '        java.io.PrintStream o = new java.io.PrintStream(System.out, true, "UTF-8");\n'
            + "".join('        try { app.SHOWN = ""; app.click_%s(); o.println(line(app.SHOWN)); }\n'
                      '        catch (Throwable t) { o.println("\\u0000" + line(String.valueOf(t))); }\n'
                      % b for b in buttons)
            + '    }\n')
    extra = {}
    for key, text in files.items():
        name = os.path.basename(key)
        if key.startswith("java/") and name.startswith("Apkpy") and name.endswith(".java") \
                and "android." not in text.replace("android.util.Log", ""):
            extra[name] = text.replace("package com.apkpy.app;", "")
    return "public class H {\n%s\n%s}\n" % (body, main), extra


def _unescape(line):
    out, i = [], 0
    while i < len(line):
        if line[i] == "\\" and i + 1 < len(line):
            out.append({"n": "\n", "r": "\r"}.get(line[i + 1], line[i + 1]))
            i += 2
        else:
            out.append(line[i])
            i += 1
    return "".join(out)


FAILED = "\u0000"      # a button whose code threw: the line starts with this


def run(found_tools, files, screen="home"):
    """("ran", [one line per button]) or ("javac" | "jvm-error", [lines])."""
    javac, java_bin, jar = found_tools
    h_class, extra = bundle(files, screen)
    work = tempfile.mkdtemp(prefix="apkpy-translate-jvm-")
    try:
        os.makedirs(os.path.join(work, "android", "util"))
        with io.open(os.path.join(work, "android", "util", "Log.java"), "w",
                     encoding="utf-8") as handle:
            handle.write(_LOG)
        for name, text in extra.items():
            with io.open(os.path.join(work, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        with io.open(os.path.join(work, "H.java"), "w", encoding="utf-8") as handle:
            handle.write(h_class)
        sources = [os.path.join(work, n) for n in os.listdir(work) if n.endswith(".java")]
        built = subprocess.run([javac, "-encoding", "UTF-8", "-nowarn", "-cp", jar, "-d", work]
                               + sources + [os.path.join(work, "android", "util", "Log.java")],
                               capture_output=True, text=True, timeout=180)
        if built.returncode != 0:
            errors = [l for l in (built.stdout + built.stderr).splitlines() if "error:" in l]
            return "javac", errors[:4] or [(built.stdout + built.stderr)[-600:]]
        try:
            ran = subprocess.run([java_bin, "-cp", work + os.pathsep + jar, "H"],
                                 capture_output=True, text=True, encoding="utf-8", timeout=30)
        except subprocess.TimeoutExpired:
            return "jvm-error", ["it ran for more than 30 seconds"]
        if ran.returncode != 0:
            return "jvm-error", [l for l in ran.stderr.splitlines() if l.strip()][:3]
        return "ran", [_unescape(l) for l in ran.stdout.splitlines()]
    finally:
        shutil.rmtree(work, ignore_errors=True)
