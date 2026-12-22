# -*- coding: utf-8 -*-
"""Shapes the standard library writes, found by translating it (plans/vocab/stdlib/).

Each one translated, compiled and answered something else than CPython, or
stopped javac, before:

* a parameter only changed by ``-=`` (calendar.leapdays, decimal's
  min_width) was taken for a set: ``y -= 1`` read as a set difference with
  nothing but itself to say otherwise (features/sets.py);
* a helper's float parameters were not numbers while the numeric pre-scan
  worked out its locals, so ``_v(m1, m2, h)`` went into the tuple as text
  (colorsys.hls_to_rgb; numeric._local_numeric_names);
* ``data = sorted(data)`` as a function's first line kept the call's unknown
  kind, and str() of the answer showed the JSON (statistics.quantiles);
* ``key(x)`` with key only ever None wrote ``_apkpyCall`` and never defined
  it, in the screen and in a job's Worker (bisect);
* ``def f()`` twice with ``_f = f`` between: the second called itself until
  the stack ran out (locale.localeconv; features/redefinitions.py);
* a helper the job calls with a number refused ``x * 2``: the Worker did not
  know what the screen knew about its parameters;
* ``d = f()`` with f a function kept in a value: str(d) showed the JSON,
  though every function f can be answers a dict (kinds._return_kinds);
* ``f = red if n else blue`` left both names bare, and javac stopped on
  ``String.valueOf(red)`` (features/function_values.py).
"""

import sys
import unittest

from apkpy_lib.core.compiler import translate_python_to_android
from test_classes import HEAD, _cpython, _generated
from test_runtime_arithmetic import HAVE_ANDROID, helpers_compile


APP = HEAD + '''
ONE_THIRD = 1.0 / 3.0
_extra = {}


def leapdays(y1, y2):
    y1 -= 1
    y2 -= 1
    return (y2 // 4 - y1 // 4) - (y2 // 100 - y1 // 100) + (y2 // 400 - y1 // 400)


def _v(m1, m2, hue):
    hue = hue % 1.0
    if hue < 1.0 / 6.0:
        return m1 + (m2 - m1) * hue * 6.0
    if hue < 0.5:
        return m2
    if hue < 2.0 / 3.0:
        return m1 + (m2 - m1) * (2.0 / 3.0 - hue) * 6.0
    return m1


def hls_to_rgb(h, l, s):
    if s == 0.0:
        return l, l, l
    if l <= 0.5:
        m2 = l * (1.0 + s)
    else:
        m2 = l + s - (l * s)
    m1 = 2.0 * l - m2
    return (_v(m1, m2, h + ONE_THIRD), _v(m1, m2, h), _v(m1, m2, h - ONE_THIRD))


def ends(data):
    data = sorted(data)
    n = len(data)
    return [data[0], data[n // 2], data[-1]]


def find(xs, x, key=None):
    lo, hi = 0, len(xs)
    if key is None:
        while lo < hi:
            mid = (lo + hi) // 2
            if xs[mid] < x:
                lo = mid + 1
            else:
                hi = mid
    else:
        while lo < hi:
            mid = (lo + hi) // 2
            if key(xs[mid]) < x:
                lo = mid + 1
            else:
                hi = mid
    return lo


def call_it(f=None):
    try:
        return f()
    except TypeError as e:
        return str(e)


def pad(digits, min_width=1):
    min_width -= 3
    if not digits and min_width <= 0:
        return "short"
    return str(min_width)


def conv():
    return {"point": ".", "sep": ""}


_conv = conv


def conv():
    d = _conv()
    if _extra:
        d.update(_extra)
    return d


def atoi(text):
    c = conv()
    if c["sep"]:
        text = text.replace(c["sep"], "")
    return int(text)


def red():
    return {"r": 1}


def blue():
    return {"b": 2}


def pick(n):
    f = red if n % 2 else blue
    d = f()
    return d


def go():
    n = len(field.get_value())
    out.set_value(str(leapdays(1900 + n, 2030)) + " " + str(hls_to_rgb(0.3, 0.25, 0.5))
                  + " " + str(ends([5, n, 3, 9])) + " " + str(find([1, 3, 5, 7], n))
                  + " " + call_it() + " " + pad("", n) + " " + str(atoi("5000" + str(n)) + 1)
                  + " " + conv()["point"] + " " + str(pick(n)))


button("Go", id="b1", command=go, screen=home)
'''


@unittest.skipUnless((3, 9) <= sys.version_info[:2] <= (3, 13),
                     "the reference answers are CPython 3.9-3.13's")
class TheAnswersTests(unittest.TestCase):
    """The generated Java answers what CPython answers."""

    def test_the_same_answers_as_cpython(self):
        inputs = ["", "ab", "abcde", "abcdefgh"]
        self.assertEqual(_generated(APP, inputs), _cpython(APP, inputs))


class TheRedefinitionTests(unittest.TestCase):
    """def f() twice: what ran between the two keeps the first."""

    def test_the_first_definition_keeps_a_name_of_its_own(self):
        files = translate_python_to_android(APP)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:600])
        java = files["java/Screen_homeActivity.java"]
        self.assertIn("pythonCallback_conv_apkpy_1(", java)
        self.assertIn('case "conv_apkpy_1"', java)
        # Its TypeError names the function the app wrote.
        self.assertIn('_apkpyArity("conv", 0, 0', java)

    def test_a_first_definition_nothing_kept_is_left_alone(self):
        source = HEAD + '''
def f():
    return 1


def f():
    return 2


def go():
    out.set_value(str(f()))


button("Go", id="b1", command=go, screen=home)
'''
        java = translate_python_to_android(source)["java/Screen_homeActivity.java"]
        self.assertNotIn("_apkpy_1", java)
        self.assertEqual(_generated(source, [""]), ["2"])

    def test_a_call_at_the_top_between_them_is_refused_by_its_own_name(self):
        # `first` is also a local of ApkpyValues: that declared nothing the
        # screen could read, and the build went on to javac.
        source = HEAD + '''
def f():
    return 1


first = f()


def f():
    return 2


def go():
    out.set_value(str(first + f()))


button("Go", id="b1", command=go, screen=home)
'''
        error = translate_python_to_android(source).get("error.txt", "")
        self.assertIn("first = f()", error)
        self.assertNotIn("_apkpy_", error)


def _worker(source):
    files = translate_python_to_android(source)
    assert "error.txt" not in files, files.get("error.txt", "")[:600]
    return [t for n, t in files.items() if n.endswith("JobWorker.java")][0]


JOB = '''from apkpy_lib import *
home = Screen(id="home")
out = label("", id="out", screen=home)


def double(x):
    return x * 2


def apply(f, v):
    return f(v)


def work():
    storage.set("a", str(apply(double, 3)))
    storage.set("b", str(double(4)))
    job.progress(100, "done")


job = background_job("calc", run=work)
button("Go", id="go", screen=home, command=lambda: job.enqueue())
run(start_screen=home)
'''


class TheWorkerTests(unittest.TestCase):
    """A job is a class of its own: what it calls has to be in it."""

    def test_a_function_value_called_in_a_job_is_dispatched_there(self):
        worker = _worker(JOB)
        self.assertIn("private String _apkpyCall(String fn, String... args)", worker)
        self.assertIn("private void _apkpyArity(", worker)
        self.assertIn('case "double"', worker)
        self.assertIn("private String pythonCallback_double(", worker)

    def test_a_helper_the_job_calls_with_a_number_does_arithmetic(self):
        worker = _worker(JOB)
        start = worker.index("private String pythonCallback_double(")
        self.assertIn("Math.multiplyExact", worker[start:worker.index("\n    }\n", start)])


@unittest.skipUnless(HAVE_ANDROID, "no JDK or no Android SDK on this machine")
class TheHelpersCompileAgainstAndroid(unittest.TestCase):

    def test_the_dispatch_with_no_function_compiles(self):
        # key(x) with key only ever None: a dispatch with nothing to call.
        source = HEAD + '''
def call_it(f=None):
    try:
        return f()
    except TypeError as e:
        return str(e)


def go():
    out.set_value(call_it())


button("Go", id="b1", command=go, screen=home)
'''
        helpers_compile(self, source, ["_apkpyCall"])


if __name__ == "__main__":
    unittest.main()
