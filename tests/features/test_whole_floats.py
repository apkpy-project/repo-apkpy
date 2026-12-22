# -*- coding: utf-8 -*-
"""A whole float keeps its .0 in a list, a tuple or a dict (05-12-2026).

Found translating colorsys and statistics with apkpy translate. org.json's
toString() writes the float 1.0 as 1, and a list is kept as its JSON text:

- str([1.0, 2.5]) showed [1, 2.5], str((1.0,)) showed (1,), and
  str({'x': 3.0}) showed {'x': 3};
- read back, the item was an int: d['x'] showed 3, sum([1.0, 2.0]) 3, and
  [0.0] * 3 was [0, 0, 0]. ApkpyValues.json() writes the text now.

And a parameter one call fills with an int and another with a float was read
as a float everywhere: inc(3) showed 4.0, (x, 1.0) held 3.0, and a sum over
[x, x] stopped on Long.parseLong("3.0"). It is a number whose kind its value
says, as `t = sum(xs)` is, and so is what such a function answers: [inc(3)]
showed [4.0] on the phone (07-12-2026).
"""

import re
import unittest

from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.compiler.numeric import _mixed_numeric_params
from test_classes import HEAD, _cpython, _generated


APP = HEAD + '''
import json
import math


def pair(x):
    return (x, 1.0)


def halves(n):
    return [i / 2 for i in range(n)]


def inc(x):
    return x + 1


def twice_list(x):
    y = x * 2
    return [x, y]


def sign(x):
    total = 0
    for v in [x, x]:
        total = total + v
    return total


def hls(h, l, s):
    if s == 0.0:
        return l, l, l
    m2 = l * (1.0 + s) if l <= 0.5 else l + s - (l * s)
    return (h, m2, s, math.sqrt(l))


def literals():
    n = len(field.get_value())
    d = {"a": 1.0, "b": n}
    d["x"] = 3.0
    xs = [1.0, 2.0, 3.0]
    out.set_value(str([1.0, 2.5]) + str((1.0,)) + str(d) + str(d["x"]) + " "
                  + str(sum(xs)) + str(xs[0]) + str(max(xs)) + str(xs[1:]) + " "
                  + str([0.0] * 3) + str([1.0] + [n]) + str([[1.0], {"k": 2.0}]) + " "
                  + str(halves(n + 2)) + json.dumps([1.0, n]))


def changed():
    n = len(field.get_value())
    xs = []
    xs.append(float(n))
    xs.append(2.0)
    xs.extend([3.0, 4.0])
    xs.pop()
    ys = [x * 2 for x in xs]
    d = {"a": 1.0}
    a, b = [1.0, 2.0]
    out.set_value(str(xs) + str(ys) + str(sorted([2.0, 1.0])) + str(list(reversed(xs))) + " "
                  + str(list(d.values())) + str(list(d.items())) + str({1.0}) + " "
                  + str(a) + str(b) + str(list((1.0, 2.0))) + str(min([3.0, 2.0]))
                  + str(json.loads('[1.0, {"a": 2.0}]')))


def mixed():
    out.set_value(str(pair(3)) + str(pair(2.0)) + " " + str(inc(3)) + str(inc(2.5)) + " "
                  + str(twice_list(3)) + str(twice_list(1.5)) + " "
                  + str(sign(3)) + str(sign(1.5)) + " "
                  + str(hls(0, 1, 0)) + str(hls(0.5, 0.25, 0.5)) + " "
                  + str([inc(3)]) + str(inc(3) * 2) + str({"k": inc(2.5)}))


button("1", id="b1", command=literals, screen=home)
button("2", id="b2", command=changed, screen=home)
button("3", id="b3", command=mixed, screen=home)
run(start_screen=home)
'''


class TheAnswersTests(unittest.TestCase):
    """The generated Java shows what CPython shows, button by button."""

    def test_the_same_answers_as_cpython(self):
        inputs = ["abc", "", "abcdefg"]
        self.assertEqual(_cpython(APP, inputs), _generated(APP, inputs))


class TheGeneratedJavaTests(unittest.TestCase):

    def test_a_literal_is_written_by_apkpy_values(self):
        java = translate_python_to_android(APP)["java/Screen_homeActivity.java"]
        self.assertIn("ApkpyValues.json(_apkpyJsonArr(", java)
        self.assertNotIn("_apkpyJsonArr(1.0, 2.5).toString()", java)

    def test_a_list_local_is_still_kept_as_items(self):
        # typed_locals recognises the literal written by ApkpyValues.json().
        files = translate_python_to_android(APP)
        self.assertIn("new ApkpyList(_apkpyJsonArr(", files["java/Screen_homeActivity.java"])
        self.assertIn("text = ApkpyValues.json(items);", files["java/ApkpyList.java"])


class TheMixedParametersTests(unittest.TestCase):

    def test_an_int_and_a_float_are_mixed(self):
        self.assertEqual(_mixed_numeric_params([[False], [True]], ["x"]), {"x"})

    def test_only_floats_or_only_ints_are_not(self):
        self.assertEqual(_mixed_numeric_params([[True], [True]], ["x"]), set())
        self.assertEqual(_mixed_numeric_params([[False], [False]], ["x"]), set())

    def test_a_call_that_is_not_read_says_nothing(self):
        self.assertEqual(_mixed_numeric_params([[False], None], ["x"]), set())
        self.assertEqual(_mixed_numeric_params([[False], [None]], ["x"]), set())

    def test_each_parameter_on_its_own(self):
        self.assertEqual(_mixed_numeric_params([[False, True], [True, True]], ["a", "b"]), {"a"})

    def test_a_screen_reads_one_as_a_number_of_its_own_kind(self):
        java = translate_python_to_android(APP)["java/Screen_homeActivity.java"]
        start = java.index("String pythonCallback_inc(")
        body = java[start:java.index("\n    }\n", start)]
        self.assertNotIn("Double.parseDouble", body)

    def test_a_job_reads_one_as_a_number_of_its_own_kind(self):
        files = translate_python_to_android(JOB)
        assert "error.txt" not in files, files["error.txt"][:600]
        worker = [t for n, t in files.items() if n.endswith("JobWorker.java")][0]
        start = worker.index("String pythonCallback_pair(")
        body = worker[start:worker.index("\n    }\n", start)]
        self.assertIn("_apkpyNumberOf(String.valueOf(x))", body)
        self.assertNotIn("Double.parseDouble", body)
        # Every helper the job calls is in its own class.
        called = set(re.findall(r"\b(_apkpy\w+)\(", worker))
        defined = set(re.findall(r"(?:private|public|static)[\w\s.<>\[\]]* (_apkpy\w+)\(", worker))
        self.assertEqual(called - defined, set())

    def test_a_call_of_one_is_a_number_of_its_own_kind(self):
        # [inc(3)] showed [4.0] on the phone: inc's return counted as a float.
        java = translate_python_to_android(APP)["java/Screen_homeActivity.java"]
        self.assertIn("_apkpyNumberOf(String.valueOf(pythonCallback_inc(", java)


JOB = HEAD + '''

def pair(x):
    return [x, 1.0, x + 1]


def work():
    storage.set("a", str(pair(3)) + str(pair(2.5)))
    job.progress(100, "done")


job = background_job("calc", run=work)
button("Go", id="b1", command=lambda: job.enqueue(), screen=home)
run(start_screen=home)
'''


if __name__ == "__main__":
    unittest.main()
