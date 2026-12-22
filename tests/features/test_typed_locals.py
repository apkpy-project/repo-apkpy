# -*- coding: utf-8 -*-
"""Locals with a real type in the generated Java.

A list used to live in its JSON text, so ``xs.append(v)`` read the whole list
and wrote it back: building 20 000 items took longer than 25 seconds on a
desktop JVM. The pass gives a local a type only when its writes prove one, and
every answer has to stay what CPython says.
"""

import os
import re
import subprocess
import tempfile
import shutil
import time
import unittest

from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.compiler import typed_locals

from test_classes import _cpython, _generated
from test_data_rules import TOOLING


def app(body, top=""):
    lines = "".join("    %s\n" % line for line in body.splitlines())
    return ('from apkpy_lib import Screen, button, inputs, label, run\n'
            'home = Screen(id="home")\n'
            'field = inputs("x", id="field", screen=home)\n'
            'out = label("", id="out", screen=home)\n\n'
            + (top + "\n\n" if top else "") +
            'def go():\n' + lines + '\n'
            'button("Go", id="b1", command=go, screen=home)\n'
            'run(start_screen=home)\n')


def java_of(body, top=""):
    files = translate_python_to_android(app(body, top))
    assert "error.txt" not in files, files.get("error.txt", "")[:500]
    return files, files["java/Screen_homeActivity.java"]


class TheTypes(unittest.TestCase):

    def test_a_list_built_in_a_loop_is_a_list(self):
        files, java = java_of('xs = []\nfor i in range(3):\n    xs.append(i)\nout.set_value(str(len(xs)))')
        self.assertIn('ApkpyList xs = new ApkpyList(_apkpyJsonArr());', java)
        self.assertRegex(java, r'_apkpyListAppend\(xs, ')
        self.assertNotIn('xs = _apkpyListAppend', java)
        self.assertIn('java/ApkpyList.java', files)

    def test_a_dict_filled_in_a_loop_is_a_dict(self):
        files, java = java_of('d = {}\nfor i in range(3):\n    d["k" + str(i)] = i\nout.set_value(str(len(d)))')
        self.assertIn('ApkpyDict d = new ApkpyDict(_apkpyJsonObj());', java)
        self.assertIn('java/ApkpyDict.java', files)

    def test_a_counter_is_a_long(self):
        _files, java = java_of('t = 0\nfor i in range(3):\n    t += i * 2\nout.set_value(str(t))')
        self.assertIn('long t = 0L;', java)
        self.assertIn('long i = ', java)
        self.assertNotIn('Long.parseLong(String.valueOf(t))', java)

    def test_a_decimal_total_is_a_double(self):
        _files, java = java_of('t = 0.5\nfor i in range(3):\n    t += i * 0.5\nout.set_value(str(t))')
        self.assertIn('double t = 0.5;', java)
        self.assertNotIn('Double.parseDouble(String.valueOf(t))', java)

    def test_a_number_that_becomes_a_decimal_stays_text(self):
        _files, java = java_of('t = 0\nfor i in range(3):\n    t = t + 0.5\nout.set_value(str(t))')
        self.assertNotIn('long t', java)
        self.assertNotIn('double t', java)

    def test_straight_line_code_is_left_as_it_reads(self):
        files, java = java_of('xs = []\nxs.append(1)\nt = 1\nt = t + 1\nout.set_value(str(t) + str(xs))')
        self.assertNotIn('ApkpyList', java)
        self.assertNotIn('java/ApkpyList.java', files)
        self.assertIn('String t = "1";', java)

    def test_a_list_that_comes_from_elsewhere_stays_text(self):
        _files, java = java_of('xs = field.get_value().split(",")\nfor i in range(2):\n'
                               '    xs.append(str(i))\nout.set_value(str(len(xs)))')
        self.assertNotIn('ApkpyList xs', java)


class TheSourceIsReadCarefully(unittest.TestCase):

    METHOD = ('public class A {\n'
              '    private String _apkpyListAppend(String json, Object value) { return json; }\n'
              '    private Object _apkpyJsonOut(String v) { return v; }\n'
              '    private org.json.JSONArray _apkpyJsonArr(Object... o) { return null; }\n'
              '    void f() {\n%s\n    }\n}\n')

    def tightened(self, body):
        return typed_locals.tighten(self.METHOD % body)

    def test_the_name_inside_a_string_is_not_the_variable(self):
        out = self.tightened('String xs = _apkpyJsonArr().toString();\n'
                             'for (int i = 0; i < 2; i++) {\n'
                             '    xs = _apkpyListAppend(String.valueOf(xs), "xs is here");\n'
                             '}\n')
        self.assertIn('"xs is here"', out)
        self.assertIn('_apkpyListAppend(xs, "xs is here");', out)

    def test_a_write_it_cannot_read_leaves_the_variable_alone(self):
        body = ('String xs = _apkpyJsonArr().toString();\n'
                'for (int i = 0; i < 2; i++) {\n'
                '    xs = _apkpyListAppend(String.valueOf(xs), 1);\n'
                '    xs = somethingElse(xs);\n'
                '}\n')
        self.assertEqual(self.tightened(body), self.METHOD % body)

    def test_a_name_declared_again_in_an_inner_class_is_left_alone(self):
        body = ('String xs = _apkpyJsonArr().toString();\n'
                'for (int i = 0; i < 2; i++) {\n'
                '    xs = _apkpyListAppend(String.valueOf(xs), 1);\n'
                '}\n'
                'Runnable r = new Runnable() { public void run() { String xs = ""; } };\n')
        self.assertEqual(self.tightened(body), self.METHOD % body)

    def test_a_bare_read_becomes_the_text(self):
        out = self.tightened('String xs = _apkpyJsonArr().toString();\n'
                             'for (int i = 0; i < 2; i++) {\n'
                             '    xs = _apkpyListAppend(String.valueOf(xs), 1);\n'
                             '}\n'
                             'String ys = xs;\n')
        self.assertIn('String ys = String.valueOf(xs);', out)


PROGRAMS = {
    "append and read": 'xs = []\nfor i in range(5):\n    xs.append(i * i)\nt = 0\nfor x in xs:\n    t += x\nout.set_value(str(xs) + " " + str(t))',
    "index, negative, len": 'xs = []\nfor i in range(5):\n    xs.append(i)\nout.set_value(str(xs[0]) + str(xs[-1]) + str(xs[len(xs) - 2]) + str(len(xs)))',
    "item assignment": 'xs = [0, 0, 0]\nfor i in range(6):\n    xs[i % 3] += i\nout.set_value(str(xs))',
    "negative assignment": 'xs = [1, 2, 3]\nfor i in range(2):\n    xs[-1] = i\nout.set_value(str(xs))',
    "text items": 'xs = []\nfor w in "a b c".split():\n    xs.append(w + "!")\nout.set_value(", ".join(xs))',
    "text that looks like data": 'xs = []\nfor w in ["[1]", "{}", "12"]:\n    xs.append(w)\nout.set_value(xs[1] + str(xs))',
    "true false none": 'xs = []\nfor i in range(3):\n    xs.append(i > 0)\nxs.append(None)\nout.set_value(str(xs) + str(xs[0]) + str(xs[3]))',
    "decimals": 'xs = []\nfor i in range(3):\n    xs.append(i + 0.5)\nout.set_value(str(xs[1]) + " " + str(sum(xs)))',
    "pop in a loop": 'xs = [1, 2, 3, 4]\nfor i in range(3):\n    xs.pop()\n    xs.append(9)\n    xs.pop()\nout.set_value(str(xs))',
    "sort and reverse": 'xs = []\nfor i in [3, 1, 2]:\n    xs.append(i)\nxs.sort()\nys = str(xs)\nxs.reverse()\nout.set_value(ys + str(xs))',
    "extend insert remove": 'xs = []\nfor i in range(3):\n    xs.append(i)\nxs.extend([7, 8])\nxs.insert(0, 5)\nxs.remove(7)\nout.set_value(str(xs))',
    "slices and in": 'xs = []\nfor i in range(6):\n    xs.append(i)\nout.set_value(str(xs[1:3]) + str(4 in xs) + str(9 in xs) + str(xs.count(2)) + str(xs.index(3)))',
    "copy is a copy": 'xs = []\nfor i in range(3):\n    xs.append(i)\nys = xs.copy()\nys.append(9)\nout.set_value(str(xs) + str(ys))',
    "max min sum": 'xs = []\nfor i in [4, 9, 2]:\n    xs.append(i)\nout.set_value(str(max(xs)) + str(min(xs)) + str(sum(xs)))',
    "list of lists": 'rows = []\nfor i in range(3):\n    row = []\n    for j in range(2):\n        row.append(i * j)\n    rows.append(row)\nout.set_value(str(rows) + str(rows[2][1]))',
    "list of dicts": 'rows = []\nfor i in range(3):\n    rows.append({"n": i})\nt = 0\nfor r in rows:\n    t += r["n"]\nout.set_value(str(t) + str(rows[1]["n"]))',
    "comprehension": 'xs = [i * 2 for i in range(4)]\nys = [x + 1 for x in xs if x > 1]\nout.set_value(str(xs) + str(ys))',
    "dict counts": 'd = {}\nfor w in "a b a c a".split():\n    d[w] = d.get(w, 0) + 1\nout.set_value(str(d["a"]) + str(d["b"]) + str(len(d)) + str("c" in d) + str("z" in d))',
    "dict augmented": 'd = {"a": 1}\nfor i in range(3):\n    d["a"] += i\nout.set_value(str(d["a"]))',
    "dict walk": 'd = {}\nfor i in range(3):\n    d["k" + str(i)] = i * 2\nt = 0\nfor k in d:\n    t += d[k]\nfor k2, v in d.items():\n    t += v\nout.set_value(str(t))',
    "dict del and pop": 'd = {}\nfor i in range(4):\n    d["k" + str(i)] = i\ndel d["k1"]\nn = d.pop("k2")\nout.set_value(str(n) + str(len(d)) + str("k1" in d))',
    "dict key with a dot": 'd = {}\nfor i in range(2):\n    d["a.b"] = i\nout.set_value(str(d["a.b"]))',
    "counter maths": 't = 0\nfor i in range(10):\n    t += i * 2 - 1\nout.set_value(str(t) + " " + str(t / 2) + " " + str(t // 3) + " " + str(t % 7))',
    "counter in text": 't = 0\nfor i in range(3):\n    t += 1\n    out.set_value("n=" + str(t) + f" {i}")',
    "float maths": 't = 0.0\nfor i in range(4):\n    t += i * 0.1\nout.set_value(str(t) + " " + str(round(t, 2)))',
    "while counter": 'i = 0\nt = 0\nwhile i < 5:\n    t += i\n    i += 1\nout.set_value(str(i) + str(t))',
    "break and continue": 'xs = []\nfor i in range(10):\n    if i == 2:\n        continue\n    if i > 5:\n        break\n    xs.append(i)\nout.set_value(str(xs))',
    "try around": 'xs = []\nfor i in range(3):\n    try:\n        xs.append(10 // (i - 1))\n    except ZeroDivisionError:\n        xs.append(-1)\nout.set_value(str(xs))',
    "index error caught": 'xs = []\nfor i in range(2):\n    xs.append(i)\ntry:\n    n = xs[5]\nexcept IndexError:\n    n = -1\nout.set_value(str(n))',
    "key error caught": 'd = {}\nfor i in range(2):\n    d[str(i)] = i\ntry:\n    n = d["z"]\nexcept KeyError:\n    n = -1\nout.set_value(str(n))',
    "truth of a list": 'xs = []\nhad = "y" if xs else "n"\nfor i in range(2):\n    xs.append(i)\nout.set_value(had + ("y" if xs else "n"))',
    "reassigned": 'xs = []\nfor i in range(3):\n    xs.append(i)\nxs = [9]\nfor i in range(2):\n    xs.append(i)\nout.set_value(str(xs))',
    "given to a function": 'xs = []\nfor i in range(3):\n    xs.append(i)\nout.set_value(str(total_of(xs)))',
    "objects": 'items = []\nfor i in range(3):\n    items.append(Item(i + 0.5))\nprices = []\nfor it in items:\n    prices.append(it.price)\nout.set_value(str(prices))',
}

PROGRAMS.update({
    "field list": 'b = Box()\nfor i in range(4):\n    b.add(i)\nout.set_value(str(b.items) + str(len(b.items)) + str(b.items[-1]) + str(b.total()))',
    "field list from outside": 'b = Box()\nfor i in range(3):\n    b.items.append(i * 2)\nout.set_value(str(b.items) + str(b.total()))',
    "field dict": 'b = Box()\nfor w in "a b a".split():\n    b.count_word(w)\nout.set_value(str(b.seen["a"]) + str(b.seen.get("b", 0)) + str("z" in b.seen) + str(len(b.seen)))',
    "field replaced": 'b = Box()\nb.add(1)\nb.items = [7]\nb.add(2)\nout.set_value(str(b.items))',
    "two objects": 'a = Box()\nb = Box()\nfor i in range(3):\n    a.add(i)\n    b.add(i * 10)\nout.set_value(str(a.items) + str(b.items))',
    "field read in a loop": 'b = Box()\nfor i in range(4):\n    b.add(i)\nt = 0\nfor i in range(len(b.items)):\n    t += b.items[i]\nout.set_value(str(t))',
    "field walked while it grows": 'b = Box()\nb.add(1)\nb.add(2)\nn = 0\nfor x in b.items:\n    n += x\nb.add(3)\nout.set_value(str(n) + str(len(b.items)))',
    "top list": 'for i in range(3):\n    SHARED.append(i)\nn = len(SHARED)\nv = SHARED[-1]\nt = 0\nfor x in SHARED:\n    t += x\nSHARED.clear()\nout.set_value(str(n) + str(v) + str(t) + str(len(SHARED)))',
})

TOP = ('SHARED = []\n\n\n'
       'def total_of(values):\n'
       '    t = 0\n'
       '    for v in values:\n'
       '        t += v\n'
       '    return t\n\n\n'
       'class Item:\n'
       '    def __init__(self, price):\n'
       '        self.price = price\n\n\n'
       'class Box:\n'
       '    def __init__(self):\n'
       '        self.items = []\n'
       '        self.seen = {}\n\n'
       '    def add(self, v):\n'
       '        self.items.append(v)\n\n'
       '    def count_word(self, w):\n'
       '        self.seen[w] = self.seen.get(w, 0) + 1\n\n'
       '    def total(self):\n'
       '        t = 0\n'
       '        for x in self.items:\n'
       '            t += x\n'
       '        return t')


class TheAnswers(unittest.TestCase):

    def test_every_program_answers_what_cpython_answers(self):
        for name, body in PROGRAMS.items():
            with self.subTest(name):
                source = app(body, TOP)
                self.assertEqual(_generated(source, ["x"]), _cpython(source, ["x"]))

    def test_the_programs_do_reach_the_pass(self):
        typed = sum(1 for body in PROGRAMS.values()
                    if re.search(r"\b(ApkpyList|ApkpyDict|long \w+ =|double \w+ =)",
                                 translate_python_to_android(app(body, TOP))
                                 ["java/Screen_homeActivity.java"]))
        self.assertGreaterEqual(typed, len(PROGRAMS) - 3)


class TheTime(unittest.TestCase):
    """Time in n, not n * n: at 20 000 items the old way took over 25 s."""

    def test_a_big_list_is_built_in_moments(self):
        if not TOOLING or not TOOLING[2]:
            self.skipTest("no JDK or no org.json jar on this machine")
        body = ('xs = []\nfor i in range(20000):\n    xs.append(i)\n'
                'd = {}\nfor i in range(20000):\n    d[str(i)] = i\n'
                't = 0\nfor i in range(len(xs)):\n    t += xs[i]\n'
                'out.set_value(str(t) + " " + str(len(d)))')
        source = app(body)
        start = time.perf_counter()
        answer = _generated(source, ["x"])
        elapsed = time.perf_counter() - start
        self.assertEqual(answer, _cpython(source, ["x"]))
        # javac and two JVM starts are in this figure too.
        self.assertLess(elapsed, 20)

    def test_a_big_list_in_a_field_or_at_the_top_too(self):
        if not TOOLING or not TOOLING[2]:
            self.skipTest("no JDK or no org.json jar on this machine")
        top = ('LOG = []\n\n\nclass Box:\n    def __init__(self):\n        self.items = []\n\n'
               '    def add(self, v):\n        self.items.append(v)')
        body = ('b = Box()\nfor i in range(20000):\n    b.add(i)\n    LOG.append(i)\n'
                't = 0\nfor i in range(len(b.items)):\n    t += b.items[i] + LOG[i]\n'
                'out.set_value(str(t))')
        source = app(body, top)
        start = time.perf_counter()
        answer = _generated(source, ["x"])
        elapsed = time.perf_counter() - start
        self.assertEqual(answer, _cpython(source, ["x"]))
        self.assertLess(elapsed, 20)


if __name__ == '__main__':
    unittest.main()
