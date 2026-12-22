# -*- coding: utf-8 -*-
"""``apkpy translate <module>``: the parts of a module that translate, checked.

The command reads a module's file, takes each public function out with what
it needs, translates a one-screen app that calls it, runs that Java on the
PC's JVM and keeps what answers like CPython. These tests use a small module
of their own, so they do not depend on the version of the standard library;
the tests that run Java are skipped on a machine with no JDK or no org.json.
"""

import ast
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from apkpy_lib import lib_translate
from apkpy_lib.core import ast_compat
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import modules as modules_feature
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.lib_translate import Refused, calls, extract, jvm

SAMPLE = '''"""A module for the tests."""
import re

FACTOR = 2
_WORD = re.compile(r"\\w+")


def double(n):
    """Twice n.

    >>> double(3)
    6
    """
    return n * FACTOR


def shout(text):
    return text.upper() + "!"


def numbers(n):
    yield n


def _private(x):
    return x
'''

MODULE = "apkpy_translate_sample"


class _Folder(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="apkpy-translate-test-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with io.open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path


class _OnThePath(_Folder):
    """The sample module, importable by name, as a library would be."""

    def setUp(self):
        super(_OnThePath, self).setUp()
        self.lib = os.path.join(self.dir, "lib")
        os.makedirs(self.lib)
        self.source = os.path.join(self.lib, MODULE + ".py")
        with io.open(self.source, "w", encoding="utf-8") as handle:
            handle.write(SAMPLE)
        sys.path.insert(0, self.lib)
        self.addCleanup(sys.path.remove, self.lib)
        self.addCleanup(sys.modules.pop, MODULE, None)


class WhatIsRefused(unittest.TestCase):
    """A module the command cannot read says why, and nothing is written."""

    def refusal(self, name):
        with self.assertRaises(Refused) as caught:
            lib_translate.find_module(name)
        return str(caught.exception)

    def test_a_part_of_a_package_is_not_read_yet(self):
        self.assertIn("not read yet", self.refusal("xml.dom"))

    def test_a_module_the_compiler_translates_is_used_as_it_is(self):
        message = self.refusal("math")
        self.assertIn("import math", message)
        self.assertIn("translates math itself", message)

    def test_a_module_that_needs_python_itself(self):
        self.assertIn("needs Python itself", self.refusal("logging"))

    def test_a_package(self):
        self.assertIn("is a package", self.refusal("email"))

    def test_a_module_python_does_not_have(self):
        self.assertIn("no module called", self.refusal("apkpy_no_such_module_here"))

    def test_a_module_written_in_c(self):
        self.assertIn("written in C", self.refusal("itertools"))

    def test_a_file_that_only_brings_in_c(self):
        # struct.py is "from _struct import *" and little else.
        with self.assertRaises(Refused) as caught:
            lib_translate.translate_module("struct", log=lambda _: None)
        self.assertIn("written in C", str(caught.exception))
        self.assertIn("_struct", str(caught.exception))

    def test_the_python_copy_of_a_c_module_is_read(self):
        found, path = lib_translate.find_module("decimal")
        self.assertEqual(found, "_pydecimal")
        self.assertTrue(path.endswith("_pydecimal.py"))

    def test_a_file_somebody_wrote_is_never_written_over(self):
        folder = tempfile.mkdtemp(prefix="apkpy-translate-test-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        mine = os.path.join(folder, "bisect_apkpy.py")
        with io.open(mine, "w", encoding="utf-8") as handle:
            handle.write("def mine():\n    return 1\n")
        with self.assertRaises(Refused) as caught:
            lib_translate.translate_module("bisect", folder=folder, log=lambda _: None)
        self.assertIn("did not write it", str(caught.exception))
        with io.open(mine, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "def mine():\n    return 1\n")


class TakingAFunctionOut(_Folder):
    """A function comes out of its module with what it reads, and only that."""

    def index(self, text):
        return extract.ModuleIndex(self.write("m.py", text))

    def test_the_public_units_are_the_names_without_an_underscore(self):
        self.assertEqual(self.index(SAMPLE).units(), ["double", "shout", "numbers"])

    def test_all_says_what_is_public(self):
        index = self.index('__all__ = ["b"]\n\ndef a():\n    pass\n\ndef b():\n    pass\n')
        self.assertEqual(index.units(), ["b"])

    def test_a_function_brings_the_constants_it_reads(self):
        source = self.index(SAMPLE).source("double")
        self.assertIn("FACTOR = 2", source)
        self.assertIn(">>> double(3)", source)      # as the file has it
        self.assertNotIn("_WORD", source)
        self.assertNotIn("def shout", source)
        self.assertNotIn("import re", source)

    def test_what_a_helper_reads_comes_too(self):
        index = self.index('import re\n_W = re.compile("a")\n\n'
                           'def _find(t):\n    return _W.findall(t)\n\n'
                           'def count(t):\n    return len(_find(t))\n')
        source = index.source("count")
        for part in ("import re", "_W = re.compile", "def _find", "def count"):
            self.assertIn(part, source)

    def test_a_class_body_reads_the_module(self):
        # difflib's HtmlDiff: _file_template = _file_template
        index = self.index('_TEMPLATE = "<p>%s</p>"\n\n'
                           'class Page:\n    _TEMPLATE = _TEMPLATE\n')
        self.assertIn('_TEMPLATE = "<p>%s</p>"', index.source("Page"))

    def test_a_decorator_comes_with_its_function(self):
        index = self.index('def deco(f):\n    return f\n\n@deco\ndef g():\n    return 1\n')
        self.assertTrue(index.source("g").rstrip().endswith("@deco\ndef g():\n    return 1"))

    def test_the_python_fallback_of_an_accelerator_is_read(self):
        index = self.index('try:\n    from _apkpy_not_there import *\n'
                           'except ImportError:\n'
                           '    def heap(x):\n        return x\n')
        self.assertEqual(index.units(), ["heap"])
        self.assertTrue(index.source("heap").startswith("def heap(x):"))

    def test_a_standard_library_function(self):
        import colorsys
        source = extract.ModuleIndex(colorsys.__file__).source("hls_to_rgb")
        for part in ("ONE_THIRD", "def _v(", "def hls_to_rgb("):
            self.assertIn(part, source)
        self.assertNotIn("def rgb_to_yiq(", source)


class AHelperMayWorkOutAValue(_Folder):
    """The standard library writes ``PATTERN = re.compile(...)`` and ``_f = f``
    at the top of a module; a helper may too. Calling ApkPy is still refused."""

    def merge(self, helper, app="import helper\n"):
        self.write("helper.py", helper)
        tree = ast_compat.parse(app)
        return modules_feature.merge(tree, self.dir)

    def test_a_worked_out_value_merges(self):
        tree = self.merge('import re\nWORD = re.compile("a+")\n\n'
                          'def double(n):\n    return n * 2\n\n_twice = double\n',
                          app="import helper\nx = helper._twice\ny = helper.WORD\n")
        names = [n.targets[0].id for n in tree.body if isinstance(n, ast.Assign)]
        self.assertEqual(names, ["WORD", "_twice", "x", "y"])
        self.assertIn("double", [n.name for n in tree.body
                                 if isinstance(n, ast.FunctionDef)])

    def test_names_unpacked_from_a_value_merge(self):
        # enum: STRICT, CONFORM, EJECT, KEEP = FlagBoundary
        tree = self.merge('LEVELS = ("a", "b")\nLOW, HIGH = LEVELS\n',
                          app="import helper\nx = helper.HIGH\n")
        self.assertEqual(tree.body[-1].value.id, "HIGH")

    def test_changing_an_attribute_while_loading_is_named(self):
        with self.assertRaises(ApkpyError) as caught:
            self.merge('class Box:\n    pass\n\nBox.size = 3\n')
        self.assertIn('"Box.size = ..."', str(caught.exception))

    def test_a_screen_in_a_helper_is_still_refused(self):
        with self.assertRaises(ApkpyError) as caught:
            self.merge('from apkpy_lib import Screen\nhome = Screen(id="x")\n')
        self.assertIn("cannot merge", str(caught.exception))

    def test_apkpy_under_another_name_is_still_refused(self):
        with self.assertRaises(ApkpyError) as caught:
            self.merge('import apkpy_lib as ap\nhome = ap.Screen(id="x")\n')
        self.assertIn("cannot merge", str(caught.exception))


class ComparingAnswers(unittest.TestCase):

    def test_a_dict_with_its_keys_in_another_order_is_the_same(self):
        self.assertTrue(lib_translate._only_dict_order("{'a': 1, 'b': [2]}",
                                                       "{'b': [2], 'a': 1}"))

    def test_one_and_one_point_zero_stay_apart(self):
        self.assertFalse(lib_translate._only_dict_order("{'a': 1.0}", "{'a': 1}"))

    def test_a_different_value_is_not_an_order(self):
        self.assertFalse(lib_translate._only_dict_order("{'a': 1}", "{'a': 2}"))
        self.assertFalse(lib_translate._only_dict_order("[1, 2]", "[2, 1]"))

    def test_a_lost_point_zero_is_named(self):
        self.assertTrue(lib_translate._only_point_zero("(1.0, 0.5, -2.0)", "(1, 0.5, -2)"))
        self.assertFalse(lib_translate._only_point_zero("(1.05,)", "(1,)"))
        self.assertFalse(lib_translate._only_point_zero("x1.0", "x1"))

    def test_only_literals_are_kept_as_example_calls(self):
        self.assertTrue(calls._literal([1, "a", (2.5, None), {"k": b"v"}]))
        self.assertFalse(calls._literal(float("nan")))
        self.assertFalse(calls._literal(object()))
        self.assertFalse(calls._literal({(1, 2): 3}))

    def test_cpython_answers_skip_a_call_that_raises(self):
        answers = lib_translate._cpython("def half(n):\n    return 10 // n\n",
                                         "m_apkpy", "half", ["2", "0", "5"])
        self.assertEqual(answers, [("2", "5"), ("5", "2")])

    def test_a_main_that_exits_is_a_call_that_raises(self):
        # uuid.main() parses sys.argv: its SystemExit stopped the command.
        helper = ("import argparse\n\ndef main():\n"
                  "    parser = argparse.ArgumentParser()\n"
                  "    parser.add_argument('n')\n"
                  "    return parser.parse_args().n\n")
        self.assertEqual(lib_translate._cpython(helper, "m_apkpy", "main", [""]), [])

    def test_a_call_that_reads_input_does_not_wait(self):
        helper = "def ask():\n    return input()\n"
        self.assertEqual(lib_translate._cpython(helper, "m_apkpy", "ask", [""]), [])

    def test_the_probe_app_is_python(self):
        app = lib_translate._probe_app("m", "m_apkpy", [("f", "1, 'a'"), ("g", "2")])
        compile(app, "writehere.py", "exec")
        self.assertIn("import m_apkpy as m", app)
        self.assertIn("str(m.f(1, 'a'))", app)


class ExampleCallsFromTheModulesTests(_OnThePath):

    def test_a_doctest_gives_an_example_call(self):
        cache = os.path.join(self.dir, "cache.json")
        with mock.patch.object(calls, "_cache_path", return_value=cache):
            found, note = calls.example_calls(MODULE, MODULE, self.source,
                                              ["double", "shout"], budget=30)
        self.assertEqual(found.get("double"), ["3"])
        self.assertNotIn("shout", found)
        self.assertTrue(os.path.isfile(cache))
        with mock.patch.object(calls, "_cache_path", return_value=cache):
            _again, note = calls.example_calls(MODULE, MODULE, self.source,
                                               ["double", "shout"], budget=30)
        self.assertIn("kept from an earlier run", note)


class AndroidsOrgJsonIsFetchedOnce(unittest.TestCase):
    """The Java runs with Android's org.json, fetched once from Maven Central
    and checked by size and SHA-1. Nothing here touches the network."""

    FAKE = b"PK not a real jar, but the bytes the test expects"

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="apkpy-translate-home-")
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        from apkpy_lib import pinned_files
        self.pinned = pinned_files
        self.fetched = []
        for patch in (
                mock.patch.object(pinned_files, "home", return_value=self.home),
                mock.patch.object(pinned_files, "_download_url", side_effect=self.serve),
                mock.patch.object(pinned_files, "_failed_at", [None]),
                mock.patch.object(jvm, "ANDROID_JSON_SIZE", len(self.FAKE)),
                mock.patch.object(jvm, "ANDROID_JSON_SHA1",
                                  __import__("hashlib").sha1(self.FAKE).hexdigest()),
                mock.patch.dict(os.environ, {"APKPY_OFFLINE": ""})):
            patch.start()
            self.addCleanup(patch.stop)
        self.served = self.FAKE

    def serve(self, url, limit):
        self.fetched.append(url)
        return self.served

    def test_it_is_fetched_once_and_then_read_from_the_disk(self):
        said = []
        path = jvm._android_json(log=said.append)
        self.assertEqual(path, os.path.join(self.home, "translate",
                                            "android-json-0.0.20131108.vaadin1.jar"))
        self.assertEqual(self.fetched, [
            "https://repo1.maven.org/maven2/com/vaadin/external/google/android-json/"
            "0.0.20131108.vaadin1/android-json-0.0.20131108.vaadin1.jar"])
        self.assertIn("Maven Central", said[0])
        self.assertEqual(jvm._android_json(), path)
        self.assertEqual(len(self.fetched), 1)

    def test_another_file_is_not_kept(self):
        self.served = b"PK something else of the same length as the fake one!"[:len(self.FAKE)]
        said = []
        self.assertIsNone(jvm._android_json(log=said.append))
        self.assertIn("not the one expected", said[-1])
        self.assertFalse(os.path.exists(os.path.join(self.home, "translate")) and
                         os.listdir(os.path.join(self.home, "translate")))

    def test_offline_nothing_is_fetched(self):
        with mock.patch.dict(os.environ, {"APKPY_OFFLINE": "1"}):
            self.assertIsNone(jvm._android_json())
        self.assertEqual(self.fetched, [])

    def test_the_tests_never_fetch(self):
        self.assertIsNone(jvm._android_json(fetch=False))
        self.assertEqual(self.fetched, [])
        jvm._android_json()
        self.assertIsNotNone(jvm._android_json(fetch=False))

    def test_a_jar_named_in_the_environment_comes_first(self):
        named = os.path.join(self.home, "mine.jar")
        with io.open(named, "wb") as handle:
            handle.write(b"x")
        with mock.patch.dict(os.environ, {"APKPY_ORG_JSON_JAR": named}):
            self.assertEqual(jvm._org_json_jar(), named)
        self.assertEqual(self.fetched, [])


TOOLS = jvm.tools(fetch=False)


@unittest.skipIf(TOOLS is None, "no JDK with org.json here")
class TheJavaAnswersLikeCPython(_OnThePath):

    def check(self, unit, example):
        index = extract.ModuleIndex(self.source)
        work = os.path.join(self.dir, "work")
        os.makedirs(work)
        return lib_translate.check_unit(index, MODULE, unit, example, TOOLS, work)

    def test_a_function_with_the_same_answers(self):
        verdict = self.check("double", ["3", "-4"])
        self.assertEqual(verdict["status"], "same", verdict)
        self.assertIn("2 calls", verdict["detail"])

    def test_text_comes_back_as_text(self):
        self.assertEqual(self.check("shout", ["'hi'"])["status"], "same")

    def test_what_apkpy_cannot_write_yet_is_named(self):
        verdict = self.check("numbers", ["1"])
        self.assertEqual(verdict["status"], "refused")
        self.assertIn("yield", verdict["detail"])

    def test_no_example_call_means_unchecked(self):
        self.assertEqual(self.check("shout", [])["status"], "unchecked")

    def setUp(self):
        super(TheJavaAnswersLikeCPython, self).setUp()
        # translate_module asks jvm.tools(), which may fetch a jar: not here.
        patch = mock.patch.object(jvm, "tools", return_value=TOOLS)
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_file_keeps_what_answers_the_same(self):
        out = os.path.join(self.dir, "app")
        example = {"double": ["3"], "shout": ["'hi'"], "numbers": ["1"]}
        with mock.patch.object(lib_translate, "example_calls",
                               return_value=(example, "test")):
            path, verdicts = lib_translate.translate_module(MODULE, folder=out,
                                                            log=lambda _: None)
        self.assertEqual([v["status"] for v in verdicts], ["same", "same", "refused"])
        with io.open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith(lib_translate.MARK))
        self.assertIn("# Kept: double, shout.", text)
        self.assertIn("#   numbers: ApkPy cannot translate yield n", text)
        self.assertIn("Check its licence", text)
        self.assertNotIn("def numbers", text)

        # An app imports it under the module's name, on both sides.
        app = ('from apkpy_lib import Screen, button, label, run\n'
               'import %s_apkpy as sample\n'
               'home = Screen(id="home")\n'
               'out = label("", id="out", screen=home)\n'
               'def go():\n'
               '    out.set_value(sample.shout("x") + str(sample.double(4)))\n'
               'button("Go", id="b", command=go, screen=home)\n'
               'run(start_screen=home)\n' % MODULE)
        with io.open(os.path.join(out, "writehere.py"), "w", encoding="utf-8") as handle:
            handle.write(app)
        files = translate_python_to_android(
            app, source_name=os.path.join(out, "writehere.py"), project_root=out)
        self.assertNotIn("error.txt", files, files.get("error.txt", "")[:600])

        # Run again: the file it wrote is its own, and is written over.
        with mock.patch.object(lib_translate, "example_calls",
                               return_value=(example, "test")):
            again, _ = lib_translate.translate_module(MODULE, folder=out,
                                                      log=lambda _: None)
        self.assertEqual(again, path)


if __name__ == "__main__":
    unittest.main()
