"""``apkpy translate <module>``: the parts of a Python module that ApkPy translates.

An app imports the result like any helper beside ``writehere.py``::

    import colorsys_apkpy as colorsys

For each public function and class of the module, the command:

1. takes it out of the module's file, with every definition it needs
   (``extract.py``);
2. finds example calls in the module's own tests (``calls.py``);
3. writes a one-screen app that makes those calls, translates it, runs the
   Java on the PC's JVM and compares what it shows with what CPython shows
   (``jvm.py``);
4. keeps the ones with the same answers, and says why each of the others
   was left out.

The file is named ``<module>_apkpy.py`` and not ``<module>.py``: beside the
app, a part of ``functools`` or ``enum`` under its own name would take the
place of the real one for every module the Previewer's Python imports.
"""

import ast
import contextlib
import gc
import importlib.util
import io
import os
import re
import shutil
import sys
import sysconfig
import tempfile
import types
import warnings

from .calls import example_calls
from .extract import ModuleIndex
from . import jvm

#: What the first line of a file this command wrote starts with. A file
#: without it is somebody's own, and is never written over.
MARK = "# Written by apkpy translate."

#: Modules the compiler translates itself. A copy beside the app would take
#: their place.
NATIVE = {
    "math": "ApkPy translates math itself",
    "random": "ApkPy translates random itself",
    "json": "ApkPy translates json.loads and json.dumps itself",
    "re": "ApkPy translates a subset of re itself",
    "collections": "ApkPy translates Counter and defaultdict from collections itself",
    "apkpy_lib": "apkpy_lib is ApkPy",
}

#: Calls compared per function, at most.
MAX_CALLS = 3

_ADDRESS = re.compile(r" (object|at) (at )?0x[0-9a-fA-F]+>")
_HEAD = ('from apkpy_lib import Screen, button, label, run\n'
         'apkpy_probe_screen = Screen(id="home")\n'
         'apkpy_probe_out = label("", id="out", screen=apkpy_probe_screen)\n')


class Refused(Exception):
    """The module cannot be translated at all; the message says why."""


def find_module(name):
    """(the module whose file holds the Python, that file's path)."""
    if not name.isidentifier():
        raise Refused("apkpy translate reads one module, by its name: %s is not one. "
                      "A part of a package, like xml.dom, is not read yet." % name)
    if name in NATIVE:
        raise Refused("%s: write import %s in writehere.py and use it as it is. A copy "
                      "beside the app would take the place of that translation."
                      % (NATIVE[name], name))
    from ..core import unsupported
    if name in unsupported.NO_RUNTIME:
        raise Refused("%s needs Python itself, and the phone runs Java: ApkPy writes no "
                      "Python into the app. %s" % (name, unsupported.NO_RUNTIME[name]))
    spec = importlib.util.find_spec(name)
    if spec is None:
        raise Refused("Python has no module called %s here." % name)
    if spec.submodule_search_locations:
        raise Refused("%s is a package, a folder of modules. apkpy translate reads one "
                      "file for now." % name)
    # decimal and datetime keep their Python in _pydecimal and _pydatetime,
    # and answer from C.
    for candidate in ("_py" + name, name):
        found = importlib.util.find_spec(candidate)
        if found is not None and (found.origin or "").endswith(".py"):
            return candidate, found.origin
    raise Refused("%s is written in C inside Python, so there is no Python for ApkPy "
                  "to read." % name)


def _section(error_text, title):
    """One section of an ApkPy error ("What happened:"), on one line."""
    lines = error_text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == title:
            out = []
            for following in lines[i + 1:]:
                if not following.strip():
                    break
                out.append(following.strip())
            return " ".join(out)
    return ""


def _what(error_text):
    """What an ApkPy error says happened, and the first sentence of why,
    unless the why only says the vocabulary is fixed."""
    what = _section(error_text, "What happened:") or error_text.strip().splitlines()[0]
    why = _section(error_text, "Why this happened:")
    if why and not why.startswith("ApkPy reads your module and writes Java"):
        first = re.split(r"(?<=[.:;])\s", why, maxsplit=1)[0]
        what += " " + first
    return what


def _short(text, size=70):
    text = str(text)
    return text if len(text) <= size else text[:size - 3] + "..."


def _only_point_zero(want, got):
    """True when the two differ only by whole floats shown without their .0."""
    return re.sub(r"(?<![\w.])(-?\d+)\.0(?![\d])", r"\1", want) == got


def _canon(value):
    """A text that is the same for two values with the same items, whatever
    the order of a dict's keys. 1 and 1.0 stay apart."""
    if isinstance(value, dict):
        return "{%s}" % ",".join(sorted("%r:%s" % (k, _canon(v)) for k, v in value.items()))
    if isinstance(value, (list, tuple)):
        return "%s(%s)" % (type(value).__name__, ",".join(_canon(v) for v in value))
    return repr(value)


def _only_dict_order(want, got):
    """True when the two show the same dicts with the keys in another order.

    The PC's org.json does not keep the order of a dict's keys and Android's
    does, so on the phone the order is CPython's.
    """
    if "{" not in want:
        return False
    try:
        return _canon(ast.literal_eval(want)) == _canon(ast.literal_eval(got))
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False


def _probe_app(module, alias_file, pairs):
    """A one-screen app that imports the module's part and makes the calls
    *pairs* names, ``[(unit, argument text)]``, one button each. With no
    call, one button that only shows "ok"."""
    lines = [_HEAD, "import %s as %s\n\n" % (alias_file, module)]
    for i, pair in enumerate(pairs or [None], 1):
        lines.append("\ndef apkpy_probe_go_%d():" % i)
        if pair is None:
            lines.append('    apkpy_probe_out.set_value("ok")\n')
        else:
            lines.append("    apkpy_probe_out.set_value(str(%s.%s(%s)))\n"
                         % (module, pair[0], pair[1]))
    lines.append("")
    for i in range(1, len(pairs or [None]) + 1):
        lines.append('button("Go", id="apkpy_probe_b%d", command=apkpy_probe_go_%d, '
                     'screen=apkpy_probe_screen)' % (i, i))
    return "\n".join(lines) + "\n"


def _compare(answers, lines):
    """(status, detail) for what CPython showed, ``[(unit, arguments, text)]``,
    against the lines the Java printed for the same calls."""
    reordered = False
    for (unit, args, want), got in zip(answers, lines):
        want = _ADDRESS.sub(" object at 0x...>", want)
        got = _ADDRESS.sub(" object at 0x...>", got)
        if want != got and _only_dict_order(want, got):
            reordered = True
            continue
        if want != got:
            if got.startswith(jvm.FAILED):
                detail = "%s(%s) raises on the phone: %s" % (unit, _short(args, 30),
                                                             _short(got[1:], 60))
            else:
                detail = "%s(%s): CPython shows %s, the phone %s" % (
                    unit, _short(args, 30), _short(want, 40), _short(got, 40))
                if _only_point_zero(want, got):
                    detail += " (a whole float in a list or tuple loses its .0)"
            return "differs", detail
    return "same", "same answers as CPython (%d call%s)%s" % (
        len(answers), "" if len(answers) == 1 else "s",
        "; the PC's org.json showed a dict's keys in another order, Android keeps "
        "CPython's" if reordered else "")


def _run_java(found_tools, files):
    """("ran", lines) or ("bug", what went wrong)."""
    try:
        kind, lines = jvm.run(found_tools, files)
    except ValueError as exc:
        return "bug", str(exc)
    if kind != "ran":
        return "bug", "the Java %s: %s" % (
            "did not compile" if kind == "javac" else "failed", _short("; ".join(lines), 90))
    return "ran", lines


def _cpython(helper, alias_file, unit, calls):
    """[(arguments, what str() shows)] for the calls CPython answers.

    The calls run in this Python, so what a module's ``main()`` reaches for
    is set aside while they do: ``sys.argv`` and ``sys.stdin`` are empty, and
    the ``SystemExit`` of an argparse that did not like them is one more call
    that raises.
    """
    # A module of its own, in sys.modules while it runs: calendar's enums
    # look themselves up there by name.
    module = types.ModuleType(alias_file)
    module.__file__ = alias_file + ".py"
    space = module.__dict__
    saved = sys.modules.get(alias_file)
    saved_argv, saved_stdin = sys.argv, sys.stdin
    sys.modules[alias_file] = module
    sys.argv, sys.stdin = [alias_file + ".py"], io.StringIO()
    answers = []
    try:
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            try:
                exec(compile(helper, alias_file + ".py", "exec"), space)
            except SystemExit as exc:
                raise RuntimeError("it exits while the module loads (%s)" % exc)
            for args in calls:
                try:
                    answers.append((args, str(eval("%s(%s)" % (unit, args), space))))
                except (Exception, SystemExit):      # noqa: BLE001 - a call that raises
                    continue
            # What the module made (a coroutine never awaited, an open
            # file) goes now, while its warnings are still silenced.
            space.clear()
            gc.collect()
    finally:
        sys.argv, sys.stdin = saved_argv, saved_stdin
        if saved is None:
            sys.modules.pop(alias_file, None)
        else:
            sys.modules[alias_file] = saved
    return answers


def _translate(app, work):
    """The probe app's files. Every definition of the module's part is
    translated, called or not: an app leaves out what it never reaches, and
    "translated" here has to mean that each one went through the compiler."""
    from ..core import dead_methods
    from ..core.compiler import translate_python_to_android
    with dead_methods.everything_kept():
        return translate_python_to_android(app, source_name=os.path.join(work, "writehere.py"))


def check_unit(index, module, unit, calls, found_tools, work):
    """{"unit", "status", "detail"} for one function or class.

    status: "same", "unchecked" (translated, not compared), "differs",
    "refused" (ApkPy cannot translate it yet), "bug" (the Java failed),
    "skipped" (it cannot be taken out of the module on its own).
    """
    verdict = {"unit": unit}
    alias_file = module + "_apkpy"
    try:
        helper = index.source(unit)
    except ValueError as exc:
        verdict.update(status="skipped", detail=str(exc))
        return verdict
    with io.open(os.path.join(work, alias_file + ".py"), "w", encoding="utf-8") as handle:
        handle.write(helper)
    try:
        answers = _cpython(helper, alias_file, unit, calls[:MAX_CALLS * 3])[:MAX_CALLS]
    except Exception as exc:                         # noqa: BLE001
        verdict.update(status="skipped",
                       detail="it does not run on its own in CPython either (%s: %s); "
                              "the module makes something it needs while it runs"
                              % (type(exc).__name__, _short(exc, 60)))
        return verdict
    answers = [(unit, args, want) for args, want in answers]
    try:
        files = _translate(_probe_app(module, alias_file,
                                      [(unit, args) for _, args, _ in answers]), work)
    except Exception as exc:                         # noqa: BLE001
        verdict.update(status="bug", detail="the translation stopped with %s: %s"
                       % (type(exc).__name__, _short(exc)))
        return verdict
    if "error.txt" in files:
        verdict.update(status="refused", detail=_what(files["error.txt"]))
        return verdict
    if not answers:
        verdict.update(status="unchecked", detail="translated; no example call to compare"
                       if not calls else "translated; its example calls raise in CPython")
        return verdict
    if found_tools is None:
        verdict.update(status="unchecked", detail="translated; no JDK with org.json to run it")
        return verdict
    kind, lines = _run_java(found_tools, files)
    if kind != "ran":
        verdict.update(status="bug", detail=lines)
        return verdict
    status, detail = _compare(answers, lines)
    verdict.update(status=status, detail=detail)
    if status == "same":
        verdict["answers"] = answers
    return verdict


def _together(module, alias_file, text, kept, found_tools, work):
    """None when the kept parts translate in one file and make the compared
    calls with the same answers there, or what went wrong.

    A name two parts define differently, or a parameter one part makes a
    number and another text, would show here and not in the app.
    """
    answers = [a for v in kept for a in v.get("answers", [])]
    with io.open(os.path.join(work, alias_file + ".py"), "w", encoding="utf-8") as handle:
        handle.write(text)
    files = _translate(_probe_app(module, alias_file,
                                  [(unit, args) for unit, args, _ in answers]), work)
    if "error.txt" in files:
        return _what(files["error.txt"])
    if not answers or found_tools is None:
        return None
    kind, lines = _run_java(found_tools, files)
    if kind != "ran":
        return lines
    status, detail = _compare(answers, lines)
    return None if status == "same" else detail


_WORDS = {"same": "same", "unchecked": "unchecked", "differs": "differs",
          "refused": "not yet", "bug": "bug", "skipped": "skipped"}


def _header(module, path, alias_file, verdicts, kept):
    stdlib = os.path.normcase(os.path.abspath(sysconfig.get_paths()["stdlib"]))
    in_stdlib = os.path.normcase(os.path.abspath(path)).startswith(stdlib)
    origin = ("Python %d.%d's %s (Lib/%s), under the Python Software Foundation License."
              % (sys.version_info[0], sys.version_info[1], module, os.path.basename(path))
              if in_stdlib else "%s (%s). Check its licence before you ship it."
              % (module, path))
    lines = [MARK + " Use it with: import %s as %s" % (alias_file, module),
             "# The parts of %s" % origin,
             "#",
             "# Kept: %s." % ", ".join(kept)]
    left = [v for v in verdicts if v["unit"] not in kept]
    if left:
        lines.append("# Left out:")
        for v in left:
            lines.append("#   %s: %s" % (v["unit"], _short(v["detail"], 110)))
    return "\n".join(lines) + "\n\n\n"


def translate_module(name, folder=".", unchecked=False, budget=60, log=print):
    """Check every public unit of *name* and write ``<name>_apkpy.py`` into
    *folder*. Returns (path written or None, verdicts)."""
    source_module, path = find_module(name)
    index = ModuleIndex(path)
    units = index.units()
    if not units:
        star = [n.module for n in index.tree.body if isinstance(n, ast.ImportFrom)
                and (n.module or "").startswith("_") and any(a.name == "*" for a in n.names)]
        if star:
            raise Refused("%s is written in C inside Python: its file only brings in %s, "
                          "so there is no Python for ApkPy to read." % (name, star[0]))
        raise Refused("%s has no public functions or classes." % name)
    alias_file = name + "_apkpy"
    target = os.path.join(folder, alias_file + ".py")
    if os.path.isfile(target):
        with io.open(target, encoding="utf-8", errors="replace") as handle:
            if not handle.readline().startswith(MARK):
                raise Refused("%s is already there and apkpy translate did not write it. "
                              "Move it, or write somewhere else with --to." % target)
    log("Reading %s from %s: %d public functions and classes."
        % (name, path, len(units)))
    calls, note = example_calls(name, source_module, path, units, budget, log=log)
    log("Example calls for %d of them (%s)." % (sum(1 for u in units if calls.get(u)), note))
    found_tools = jvm.tools(log=log)
    if found_tools is None:
        log("No JDK here, or no org.json to run the Java with, so nothing is compared "
            "with CPython. --unchecked keeps what translates.")
    work = tempfile.mkdtemp(prefix="apkpy-translate-")
    verdicts = []
    try:
        for unit in units:
            verdict = check_unit(index, name, unit, calls.get(unit, []), found_tools, work)
            verdicts.append(verdict)
            log("  %-9s %-24s %s" % (_WORDS[verdict["status"]], _short(unit, 24),
                                     _short(verdict["detail"], 100)))
        wanted = ("same", "unchecked") if unchecked else ("same",)
        kept_verdicts = [v for v in verdicts if v["status"] in wanted]
        kept = [v["unit"] for v in kept_verdicts]
        if not kept:
            log("\nNothing to write: no function of %s translates with the same answers "
                "yet." % name)
            return None, verdicts
        text = _header(name, path, alias_file, verdicts, kept) + index.source(kept)
        wrong = _together(name, alias_file, text, kept_verdicts, found_tools, work)
        if wrong:
            log("\nThe kept parts do not work together: %s" % wrong)
            return None, verdicts
    finally:
        shutil.rmtree(work, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)
    with io.open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    log("\nWrote %s: %d of %d. In writehere.py: import %s as %s"
        % (target, len(kept), len(units), alias_file, name))
    return target, verdicts
