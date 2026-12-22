"""Example calls of a module's public units, taken from its own tests.

Without a call, nothing says whether a parameter holds a number or text, and
there is nothing to compare with CPython. The module's tests make calls with
real arguments: this runs them (``test.test_<module>``, and the module's
doctests) in a Python of their own, watches the calls into the module's file
with ``sys.setprofile``, and keeps the ones whose arguments can be written
back as Python literals.

Run as a script by :func:`example_calls`, with ``-I`` so that nothing of
ApkPy or of the current folder is on its path; it uses the standard library
only. The answer is kept in ``~/.apkpy/translate/`` for that Python and that
version of the file, so the tests run once.
"""

import ast
import contextlib
import doctest
import hashlib
import importlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

#: Calls kept per unit, and the longest argument text kept.
LIMIT = 10
LONGEST = 300


def _literal(value, depth=0):
    """True when repr(value) is a literal Python reads back as the same value."""
    kind = type(value)
    if value is None or kind is bool:
        return True
    if kind is str or kind is bytes:
        return len(value) < 200
    if kind is int:
        return -2 ** 63 <= value < 2 ** 63
    if kind is float:
        return value == value and value not in (float("inf"), float("-inf"))
    if depth > 3:
        return False
    if kind is list or kind is tuple:
        return len(value) <= 20 and all(_literal(x, depth + 1) for x in value)
    if kind is dict:
        return len(value) <= 20 and all(
            type(k) in (str, int) and _literal(k, depth + 1) and _literal(x, depth + 1)
            for k, x in value.items())
    return False


def _targets(tree, public):
    """{first line of a code object: unit} for the public functions and the
    __init__/__new__ of the public classes. A decorated function's code starts
    at its first decorator, so both lines are kept."""
    found = {}

    def lines(node):
        return {node.lineno} | {d.lineno for d in node.decorator_list}

    for node in tree.body:
        nodes = [node]
        if isinstance(node, ast.Try):
            nodes = [s for h in node.handlers for s in h.body]
        for sub in nodes:
            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and sub.name in public:
                for line in lines(sub):
                    found[line] = (sub.name, False)
            elif isinstance(sub, ast.ClassDef) and sub.name in public:
                for method in sub.body:
                    if isinstance(method, ast.FunctionDef) \
                            and method.name in ("__init__", "__new__"):
                        for line in lines(method):
                            found[line] = (sub.name, True)
    return found


def _call_text(code, local_values, method):
    """The arguments of one call, as Python source, or None."""
    names = code.co_varnames
    positional, keyword_only = code.co_argcount, code.co_kwonlyargcount
    flags = code.co_flags
    pos = list(names[:positional])
    kw = list(names[positional:positional + keyword_only])
    i = positional + keyword_only
    star = names[i] if flags & 0x04 else None
    if star:
        i += 1
    double_star = names[i] if flags & 0x08 else None
    if method:
        pos = pos[1:]
    parts = []
    for name in pos:
        value = local_values[name]
        if not _literal(value):
            return None
        parts.append(repr(value))
    for value in (local_values[star] if star else ()):
        if not _literal(value):
            return None
        parts.append(repr(value))
    for name in kw:
        value = local_values[name]
        if not _literal(value):
            return None
        parts.append("%s=%r" % (name, value))
    for key, value in (local_values[double_star].items() if double_star else ()):
        if not (isinstance(key, str) and key.isidentifier()) or not _literal(value):
            return None
        parts.append("%s=%r" % (key, value))
    text = ", ".join(parts)
    return text if len(text) <= LONGEST else None


def _record(module, source_module, out_path, test_name, budget, folder=""):
    """The script's work: run the tests, write {unit: [argument text, ...]}.

    *folder* holds the module's file. ``-I`` leaves the user's own
    site-packages off the path, so it is put back, at the end.
    """
    if folder and folder not in sys.path:
        sys.path.append(folder)
    source = importlib.util.find_spec(source_module).origin
    wanted = os.path.normcase(os.path.abspath(source))
    with open(source, "rb") as handle:
        tree = ast.parse(handle.read())
    public = set(json.loads(os.environ.get("APKPY_TRANSLATE_UNITS", "[]")))
    targets = _targets(tree, public)
    seen, files = {}, {}

    def watch(frame, event, arg):
        if event != "call":
            return
        code = frame.f_code
        ours = files.get(code.co_filename)
        if ours is None:
            ours = files[code.co_filename] = bool(code.co_filename) \
                and not code.co_filename.startswith("<") \
                and os.path.normcase(os.path.abspath(code.co_filename)) == wanted
        if not ours:
            return
        target = targets.get(code.co_firstlineno)
        if target is None:
            return
        unit, method = target
        kept = seen.setdefault(unit, [])
        if len(kept) >= LIMIT:
            return
        try:
            text = _call_text(code, frame.f_locals, method)
        except Exception:                            # noqa: BLE001 - a frame we cannot read
            return
        if text is not None and text not in kept:
            kept.append(text)

    def dump(note):
        with io.open(out_path, "w", encoding="utf-8") as handle:
            json.dump({"calls": seen, "note": note}, handle, ensure_ascii=False, indent=1)

    class Budget(unittest.TestResult):
        def __init__(self):
            super(Budget, self).__init__()
            self.started = time.time()
            self.count = 0

        def startTest(self, test):
            super(Budget, self).startTest(test)
            self.count += 1
            if time.time() - self.started > budget:
                self.stop()

    try:
        import test.support
        test.support.use_resources = []      # no network, no large files
    except Exception:                            # noqa: BLE001 - no test package
        pass
    suite = unittest.TestSuite()
    sink = io.StringIO()
    result = Budget()
    sys.setprofile(watch)
    try:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            if test_name:
                try:
                    suite.addTest(unittest.defaultTestLoader.loadTestsFromName(test_name))
                except Exception:                    # noqa: BLE001
                    pass
            try:
                suite.addTest(doctest.DocTestSuite(importlib.import_module(source_module)))
            except Exception:                        # noqa: BLE001 - no doctests
                pass
            try:
                suite.run(result)
            except BaseException:                    # noqa: BLE001 - a test that exits
                pass
    finally:
        sys.setprofile(None)
    dump("%d tests in %.0f s" % (result.count, time.time() - result.started))


def _cache_path(module, source):
    with open(source, "rb") as handle:
        digest = hashlib.sha1(handle.read()).hexdigest()[:12]
    folder = os.path.join(os.path.expanduser("~"), ".apkpy", "translate",
                          "python%d.%d" % sys.version_info[:2])
    return os.path.join(folder, "%s-%s.json" % (module, digest))


def example_calls(module, source_module, source, units, budget=60, log=None):
    """{unit: [argument text, ...]} from the module's tests. ``(calls, note)``."""
    cached = _cache_path(module, source)
    if os.path.isfile(cached):
        with io.open(cached, encoding="utf-8") as handle:
            data = json.load(handle)
        if set(data.get("units", [])) == set(units):
            return data["calls"], data.get("note", "") + " (kept from an earlier run)"
    test_name = "test.test_" + module
    try:
        if importlib.util.find_spec(test_name) is None:
            test_name = ""
    except ImportError:                              # no test package at all
        test_name = ""
    if log:
        log("Running %s's own tests for example calls (up to %d s)..."
            % (module, budget) if test_name else
            "Python has no tests for %s here; reading its doctests only." % module)
    work = tempfile.mkdtemp(prefix="apkpy-translate-")
    out_path = os.path.join(work, "calls.json")
    env = dict(os.environ, APKPY_TRANSLATE_UNITS=json.dumps(sorted(units)))
    try:
        subprocess.run([sys.executable, "-I", os.path.abspath(__file__), module,
                        source_module, out_path, test_name, str(budget),
                        os.path.dirname(os.path.abspath(source))],
                       cwd=work, env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=budget + 120)
    except subprocess.TimeoutExpired:
        pass
    calls, note = {}, "the tests did not finish"
    if os.path.isfile(out_path):
        with io.open(out_path, encoding="utf-8") as handle:
            data = json.load(handle)
        calls, note = data["calls"], data["note"]
    try:
        os.makedirs(os.path.dirname(cached), exist_ok=True)
        with io.open(cached, "w", encoding="utf-8") as handle:
            json.dump({"units": sorted(units), "calls": calls, "note": note}, handle,
                      ensure_ascii=False, indent=1)
    except OSError:
        pass
    return calls, note


if __name__ == "__main__":
    _record(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]),
            sys.argv[6] if len(sys.argv) > 6 else "")
    os._exit(0)                                      # a test may have left a thread running
