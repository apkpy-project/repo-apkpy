"""An empty list or dict handed to a function is false, as in CPython.

A list travels as its JSON text, so inside a function an empty one was the
text "[]", and `if xs:` was true. Only a parameter every call filled with the
same kind was known to be one: a call with a dict beside it, a method, an item
of a list or a function kept in a value went down the branch for a full list.

Each answer here is checked against CPython on the PC's JVM.
"""

import unittest

from apkpy_lib.core.compiler import translate_python_to_android
from test_classes import HEAD, _cpython, _generated
from test_data_rules import TOOLING

TRUTH = 'def probe(xs):\n    if xs:\n        return "T"\n    return "F"\n'
METHOD = ('class Box:\n    def probe(self, xs):\n        if xs:\n            return "T"\n'
          '        return "F"\n')
FIELD = ('class Box:\n    def __init__(self, xs):\n        self.xs = xs\n'
         '    def probe(self):\n        if self.xs:\n            return "T"\n'
         '        return "F"\n')

# name -> (above the button's function, its body; the body sets r)
CASES = {
    "list_and_dict": (TRUTH, '    r = probe([]) + probe([1]) + probe({}) + probe({"a": 1})\n'),
    "keywords": (TRUTH, '    r = probe(xs=[]) + probe(xs={}) + probe(xs=[1])\n'),
    "names": (TRUTH, '    a = []\n    b = {}\n    c = [1]\n    r = probe(a) + probe(b) + probe(c)\n'),
    "beside_text": (TRUTH, '    r = probe([]) + probe("") + probe("a") + probe("[]") + probe("{}")\n'),
    "beside_none": (TRUTH, '    r = probe([]) + probe(None) + probe([1])\n'),
    "beside_bool": (TRUTH, '    r = probe([]) + probe(False) + probe(True)\n'),
    "beside_numbers": (TRUTH, '    n = len(field.get_value())\n    z = n - n\n'
                              '    r = probe([]) + probe(0) + probe(5) + probe(z) + probe(z + 1)'
                              ' + probe(0.0) + probe(1.5)\n'),
    "typed_text": (TRUTH, '    r = probe([]) + probe({}) + probe(field.get_value())\n'),
    "passed_on": (TRUTH + 'def outer(ys):\n    return probe(ys)\n',
                  '    r = outer([]) + outer("x") + outer("") + outer({})\n'),
    "returned": (TRUTH + 'def make(n):\n    if n:\n        return "x"\n    return []\n',
                 '    r = probe(make(0)) + probe(make(1))\n'),
    "same_back": (TRUTH + 'def same(xs):\n    return xs\n',
                  '    r = probe(same([])) + probe(same([1])) + probe(same({}))\n'),
    "items": (TRUTH, '    rows = [[], [1]]\n    d = {"a": [], "b": {}}\n'
                     '    r = probe(rows[0]) + probe(rows[1]) + probe(d["a"]) + probe(d["b"])'
                     ' + probe(d.get("a")) + probe(d.get("z", []))\n'),
    "loop": (TRUTH, '    r = ""\n    for x in [[], [1], {}]:\n        r += probe(x)\n'),
    "comprehension": (TRUTH, '    r = "".join([probe(x) for x in [[], [1]]])\n'),
    "kept_in_a_value": (TRUTH, '    h = probe\n    r = h([]) + h([1]) + h(0) + h(3)\n'),
    "sort_key": (TRUTH, '    r = str(sorted([[1], []], key=probe))\n'),
    "changed": (TRUTH, '    a = [1]\n    a.pop()\n    b = [1]\n    b.clear()\n'
                       '    c = {}\n    for i in range(0):\n        c[str(i)] = i\n'
                       '    r = probe(a) + probe(b) + probe(c)\n'),
    "branches": (TRUTH, '    n = len(field.get_value())\n    if n > 100:\n        y = "a"\n'
                        '    else:\n        y = []\n'
                        '    r = probe(y) + probe([] if n >= 0 else "a")'
                        ' + probe("a" if n >= 0 else [])\n'),
    "or": (TRUTH, '    r = probe(None or []) + probe([] or {}) + probe([] or [1])\n'),
    "method": (METHOD, '    b = Box()\n    r = b.probe([]) + b.probe([1]) + b.probe({})'
                       ' + b.probe("x") + b.probe("")\n'),
    "field": (FIELD, '    r = Box([]).probe() + Box([1]).probe() + Box({}).probe()\n'),
    "text_of_it_is_true": (TRUTH, '    a = []\n    r = probe(str(a)) + probe(str({}))'
                                  ' + probe(str([]))\n'),
    "not_and_ternary": ('def probe(xs):\n    a = "F" if not xs else "T"\n'
                        '    b = "T" if xs else "F"\n    return a + b + str(bool(xs))\n',
                        '    r = probe([]) + probe("x") + probe({})\n'),
    "or_inside": ('def probe(xs):\n    return str(xs or "F") + str(xs and "T")\n',
                  '    r = probe([]) + probe("x") + probe({})\n'),
    "still_a_list": ('def probe(xs):\n    return str(xs) + str(len(xs)) + str(xs == [])'
                     ' + str(isinstance(xs, list)) + str([xs])\n',
                     '    r = probe([]) + probe({})\n'),
}


def _source(top, body):
    return (HEAD + top + "\n\ndef go():\n" + body + "    out.set_value(r)\n\n"
            'button("Go", id="b1", command=go, screen=home)\n'
            'if __name__ == "__main__":\n    run(start_screen=home)\n')


class EmptyContainersTests(unittest.TestCase):

    def test_they_answer_as_in_cpython(self):
        if not TOOLING or not TOOLING[2]:
            self.skipTest("no JDK or no org.json jar on this machine")
        typed = ["", "[]", "{}", "text", "0"]
        for name, (top, body) in CASES.items():
            with self.subTest(name):
                source = _source(top, body)
                self.assertEqual(_cpython(source, typed), _generated(source, typed))

    def test_the_worker_marks_them_too(self):
        source = (HEAD + 'from apkpy_lib import background_job\n' + TRUTH
                  + 'def work():\n    r = probe([])\n    print(r)\n\n'
                  'j = background_job("sync", run=work)\n'
                  'button("Go", id="b1", screen=home, command=lambda: j.enqueue())\n'
                  'run(start_screen=home)\n')
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:400])
        workers = [text for path, text in files.items()
                   if path.startswith("java/") and "extends Worker" in text]
        self.assertTrue(workers)
        self.assertIn("ApkpyValues.container(", workers[0])


class ANameOfItsOwnTests(unittest.TestCase):

    def test_a_function_called_t_is_that_function(self):
        if not TOOLING or not TOOLING[2]:
            self.skipTest("no JDK or no org.json jar on this machine")
        top = 'def t(x):\n    return "<" + str(x) + ">"\n'
        source = _source(top, '    r = t("a") + t("") + t(3)\n')
        self.assertEqual(_cpython(source, ["x"]), _generated(source, ["x"]))

    def test_the_translation_lookup_is_still_there(self):
        source = ('from apkpy_lib import Screen, button, label, run, t, translations\n'
                  'translations({"en": {"hello": "Hello"}})\n'
                  'home = Screen(id="home")\n'
                  'out = label("", id="out", screen=home)\n'
                  'def go():\n    out.set_value(t("hello"))\n'
                  'button("Go", id="b1", command=go, screen=home)\n'
                  'run(start_screen=home)\n')
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:400])
        self.assertIn("getString(R.string.", files["java/Screen_homeActivity.java"])


class KeptBesideAnotherKindTests(unittest.TestCase):

    def test_a_list_with_items_beside_a_dict_stops_the_build(self):
        top = 'def keep(xs):\n    return str([xs])\n'
        files = translate_python_to_android(_source(top, '    r = keep({}) + keep([1])\n'))
        self.assertIn("error.txt", files)
        self.assertIn("keep()", files["error.txt"])

    def test_json_reads_both_kinds_back(self):
        if not TOOLING or not TOOLING[2]:
            self.skipTest("no JDK or no org.json jar on this machine")
        top = 'import json\n\ndef save(value):\n    return json.dumps(value, sort_keys=True)\n'
        source = _source(top, '    r = save([1, 2]) + save({"a": 1}) + save([]) + save({})\n')
        self.assertEqual(_cpython(source, ["x"]), _generated(source, ["x"]))

    def test_only_empty_ones_beside_text_still_build(self):
        top = 'def keep(xs):\n    return str([xs])\n'
        source = _source(top, '    r = keep([]) + keep({}) + keep("a")\n')
        files = translate_python_to_android(source)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:400])
        if TOOLING and TOOLING[2]:
            self.assertEqual(_cpython(source, ["x"]), _generated(source, ["x"]))


if __name__ == "__main__":
    unittest.main()
