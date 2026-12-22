# -*- coding: utf-8 -*-
"""ApkPy's own code has to import on every Python setup.py names.

Python 3.12 let f-strings hold, inside their braces, a backslash, a comment,
a line break and the quote that encloses them (PEP 701). Code written that
way imports on 3.12 and later and is a SyntaxError before: two such lines,
in the Data Core migrations and in the Gradle writer, left `apkpy` unable to
start on Python 3.8 to 3.11 from 1.5.0 to 1.13.0, while every suite here --
run on 3.13 -- was green.

On an older Python every file is compiled, which is the real test. On 3.12
and later the compiler accepts all of it, so the tokenizer, which marks where
each f-string and each of its fields starts and ends, is asked instead.
"""

import io
import sys
import tokenize
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CHECKED = ("apkpy_lib", "tests", "setup.py")


def _sources():
    for name in CHECKED:
        path = ROOT / name
        if path.is_file():
            yield path
        elif path.is_dir():
            for source in sorted(path.rglob("*.py")):
                if "__pycache__" not in source.parts:
                    yield source


def _quote(token_text):
    text = token_text.lstrip("rRbBuUfF")
    for quote in ('"""', "'''", '"', "'"):
        if text.startswith(quote):
            return quote
    return ""


def _closes(inner, outer):
    """Would a string opened with ``inner`` have ended ``outer`` before 3.12?

    The whole f-string used to be read as one string first, so any quote that
    ends it ended it there: one double quote inside a double-quoted f-string,
    three inside a triple-quoted one -- but a single double quote inside a
    triple-quoted f-string was always fine.
    """
    if not inner:
        return False
    if len(outer) == 3:
        return inner == outer
    return inner[0] == outer


def newer_than_3_11(source):
    """[(line, why)] for each f-string only Python 3.12 and later can read."""
    found = []
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    # One entry per open f-string: its quote, and how many of its fields are
    # open. An f-string that opens while another is open is inside one of
    # that one's fields, since its text part cannot hold one.
    stack = []
    for token in tokens:
        kind, text, line = token.type, token.string, token.start[0]
        if kind == tokenize.FSTRING_START:
            quote = _quote(text)
            if any(_closes(quote, outer) for outer, _depth in stack):
                found.append((line, "an f-string inside a field reuses the outer quote"))
            stack.append([quote, 0])
            continue
        if not stack:
            continue
        if kind == tokenize.FSTRING_END:
            stack.pop()
            continue
        top = stack[-1]
        if kind == tokenize.FSTRING_MIDDLE:
            if len(stack) > 1 and "\\" in text:
                found.append((line, "a backslash in an f-string inside a field"))
            continue
        if kind == tokenize.OP and text == "{":
            top[1] += 1
            continue
        if kind == tokenize.OP and text == "}":
            top[1] = max(0, top[1] - 1)
            continue
        if top[1] == 0:
            continue
        if kind == tokenize.STRING:
            if any(_closes(_quote(text), outer) for outer, _depth in stack):
                found.append((line, "a string in a field reuses the f-string's quote"))
            if "\\" in text:
                found.append((line, "a backslash in a field"))
        elif kind == tokenize.COMMENT:
            found.append((line, "a comment in a field"))
        elif kind in (tokenize.NL, tokenize.NEWLINE) and any(
                len(outer) == 1 for outer, _depth in stack):
            found.append((line, "a line break in a one-line f-string"))
    return found


class EveryFileImportsOnTheOldestPython(unittest.TestCase):

    @unittest.skipIf(sys.version_info >= (3, 12), "3.12 compiles all of it; the tokenizer test below asks")
    def test_every_file_compiles_here(self):
        for path in _sources():
            with self.subTest(path=str(path.relative_to(ROOT))):
                compile(path.read_text(encoding="utf-8"), str(path), "exec")

    @unittest.skipUnless(sys.version_info >= (3, 12), "the f-string tokens came in 3.12")
    def test_no_f_string_needs_3_12(self):
        found = []
        for path in _sources():
            for line, why in sorted(set(newer_than_3_11(path.read_text(encoding="utf-8")))):
                found.append("%s:%d  %s" % (path.relative_to(ROOT), line, why))
        self.assertEqual(found, [], "\n" + "\n".join(found))

    @unittest.skipUnless(sys.version_info >= (3, 12), "the f-string tokens came in 3.12")
    def test_the_check_sees_each_kind(self):
        bad = {
            "a backslash in a field": 'x = f"{chr(10).join([\'\\\\n\'])}"\n',
            "a string in a field reuses the f-string's quote": 'x = f"{d["k"]}"\n',
            "a comment in a field": 'x = f"""{1 # one\n}"""\n',
            "a line break in a one-line f-string": 'x = f"{1 +\n 2}"\n',
            "an f-string inside a field reuses the outer quote": 'x = f"{f"{1}"}"\n',
            "a backslash in an f-string inside a field": "x = f\"{f'a\\\\tb'}\"\n",
        }
        for why, source in bad.items():
            with self.subTest(why=why):
                self.assertIn(why, [found for _line, found in newer_than_3_11(source)])
        fine = (
            'x = f"{d[\'k\']}"\n',
            'x = f"""{d["k"]}"""\n',
            'x = f"""{1 +\n 2}"""\n',
            "x = f\"{f'{1}'}\"\n",
            'x = f"a\\tb {1}"\n',
            'x = f"{{literal}} {1:>{width}}"\n',
        )
        for source in fine:
            with self.subTest(source=source):
                self.assertEqual(newer_than_3_11(source), [])


class TheMessagesQuoteTheCodeOnPython38(unittest.TestCase):
    """ast.unparse() is Python 3.9 and later. Where a message quoting the
    user's code called it directly, 3.8 answered a mistake in the app with an
    AttributeError of ApkPy's own. Here it is taken away, as 3.8 has it."""

    def test_a_refused_lambda_still_says_what_and_why(self):
        import ast
        from apkpy_lib.core.features import lambda_defaults
        from apkpy_lib.diagnostics import ApkpyError
        with patch.object(ast, "unparse", None, create=True):
            with self.assertRaises(ApkpyError) as caught:
                lambda_defaults.bind(ast.parse(
                    "n = 1" "\n" "f = lambda v=n: toast(v)" "\n" "n = 2"))
        self.assertEqual(caught.exception.code, "U2039")
        self.assertIn("v=n", str(caught.exception))

    def test_a_refused_gesture_still_says_what(self):
        import ast
        from apkpy_lib.core.compiler import translate_python_to_android
        source = "\n".join((
            'from apkpy_lib import *',
            'home = Screen(id="home")',
            'rows = virtual_collection(id="rows", items=[], screen=home, swipe_left=lambda: 1)',
            'run(start_screen=home)', ''))
        with patch.object(ast, "unparse", None, create=True):
            error = translate_python_to_android(source).get("error.txt", "")
        self.assertNotIn("AttributeError", error)
        self.assertIn("virtual_collection(swipe_left=...) takes swipe(", error)

    def test_a_number_below_zero_is_quoted_as_written(self):
        import ast
        from apkpy_lib.core import unsupported
        with patch.object(ast, "unparse", None, create=True):
            self.assertEqual(unsupported.describe(ast.parse("-1").body[0].value), "-1")
            self.assertEqual(unsupported.describe(ast.parse("'x'").body[0].value), "'x'")
            self.assertEqual(unsupported.describe(ast.parse("list").body[0].value), "list")


class TheTreeHasOneShape(unittest.TestCase):
    """Python 3.8 wraps an index: ``parts[0]`` holds ``Index(Constant(0))``.

    Read as it came, the phone looked up the item at index "" -- nothing --
    while the Previewer showed the right one. ``ast_compat`` unwraps it as
    the source is read. 3.9 and later cannot make those nodes any more, so
    here they are made by hand, with the names 3.8 gives them.
    """

    @staticmethod
    def _node(name, **fields):
        import ast
        kind = type(name, (ast.AST,), {"_fields": tuple(fields)})
        return kind(**fields)

    def test_an_index_is_unwrapped(self):
        import ast
        from apkpy_lib.core import ast_compat
        tree = ast.Expression(body=ast.Subscript(
            value=ast.Name(id="parts", ctx=ast.Load()),
            slice=self._node("Index", value=ast.Constant(value=0)), ctx=ast.Load()))
        tree = ast_compat._To39().visit(tree)
        self.assertIsInstance(tree.body.slice, ast.Constant)
        self.assertEqual(tree.body.slice.value, 0)

    def test_several_dimensions_become_a_tuple(self):
        import ast
        from apkpy_lib.core import ast_compat
        tree = ast.Expression(body=ast.Subscript(
            value=ast.Name(id="grid", ctx=ast.Load()),
            slice=self._node("ExtSlice", dims=[
                ast.Slice(lower=None, upper=None, step=None),
                self._node("Index", value=ast.Constant(value=1))]),
            ctx=ast.Load()))
        tree = ast_compat._To39().visit(tree)
        self.assertIsInstance(tree.body.slice, ast.Tuple)
        self.assertIsInstance(tree.body.slice.elts[0], ast.Slice)
        self.assertEqual(tree.body.slice.elts[1].value, 1)

    def _to38(self):
        from apkpy_lib.core import ast_compat
        index = type("Index", (__import__("ast").AST,), {"_fields": ("value",)})
        ext = type("ExtSlice", (__import__("ast").AST,), {"_fields": ("dims",)})
        return ast_compat._To38(index, ext)

    def test_the_way_back_for_compile_on_3_8(self):
        # module_constants.py compiles the tree to work FIRST = NAMES[0].title()
        # out at build; 3.8's compile() refuses the 3.9 shape, and on the CI's
        # 3.8 FIRST was never declared (19-11-2026).
        import ast
        import copy
        from apkpy_lib.core import ast_compat
        for text in ("d[k]", "x[1:2]", "g[1:2, 3]", "g[1, 2]", "a[b[0]]"):
            tree = ast.parse(text, mode="eval")
            back = self._to38().visit(copy.deepcopy(tree))
            self.assertEqual(ast.dump(ast_compat._To39().visit(back)), ast.dump(tree), text)
        wrapped = self._to38().visit(ast.parse("d[k]", mode="eval"))
        self.assertEqual(type(wrapped.body.slice).__name__, "Index")
        self.assertIsInstance(self._to38().visit(ast.parse("x[1:2]", mode="eval")).body.slice, ast.Slice)
        self.assertEqual(type(self._to38().visit(ast.parse("g[1:2, 3]", mode="eval")).body.slice).__name__,
                         "ExtSlice")

    def test_the_translator_parses_and_compiles_through_ast_compat(self):
        # int_keys.py built v = d[k] with ast.parse: on 3.8 the index came
        # wrapped and the phone read d[""] (19-11-2026).
        import ast
        found = []
        for path in sorted((ROOT / "apkpy_lib" / "core").rglob("*.py")):
            if path.name == "ast_compat.py":
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if isinstance(func, ast.Attribute) and func.attr == "parse" \
                        and isinstance(func.value, ast.Name) and func.value.id == "ast":
                    found.append("%s:%d ast.parse" % (path.relative_to(ROOT), node.lineno))
                if isinstance(func, ast.Name) and func.id == "compile" and node.args:
                    first = node.args[0]
                    native = isinstance(first, ast.Call) and getattr(first.func, "attr", None) == "native"
                    if not native and not isinstance(first, ast.Constant):
                        found.append("%s:%d compile() of a tree" % (path.relative_to(ROOT), node.lineno))
        self.assertEqual(found, [], "\n" + "\n".join(found))

    def test_the_phone_reads_the_index(self):
        from apkpy_lib.core.compiler import translate_python_to_android
        source = "\n".join((
            'from apkpy_lib import *',
            'home = Screen(id="home")',
            'out = label("", id="out", screen=home)',
            'def go():',
            '    parts = "a,b".split(",")',
            '    out.set_value(parts[1])',
            'button("Go", id="go", screen=home, command=go)',
            'run(start_screen=home)', ''))
        java = translate_python_to_android(source)["java/Screen_homeActivity.java"]
        self.assertIn("_apkpyListGet(String.valueOf(parts), String.valueOf(1))", java)


# Python 3.14 removed these: ast.Str, ast.Num... and Constant.s / Constant.n. Until 3.13 they still matched
# a Constant (isinstance(Constant("a"), ast.Str) was True), so code naming them worked everywhere the suites ran,
# and on 3.14 every app that assigned a name failed with C4001 "module 'ast' has no attribute 'Str'".
REMOVED_IN_3_14 = ("Str", "Num", "Bytes", "NameConstant", "Ellipsis")

WITHOUT_THEM = """
import ast, sys
for name in %r:
    vars(ast).pop(name, None)
def _gone(name):
    raise AttributeError("module 'ast' has no attribute %%r" %% name)
ast.__getattr__ = _gone
for name in ("n", "s"):
    if name in vars(ast.Constant):
        delattr(ast.Constant, name)
sys.path.insert(0, %r)
from apkpy_lib.core.compiler import translate_python_to_android
out = translate_python_to_android(sys.stdin.read())
sys.stdout.write(out.get("error.txt") or out["java/Screen_homeActivity.java"])
""" % (REMOVED_IN_3_14, str(ROOT))


class NothingThatPython314Removed(unittest.TestCase):

    def test_no_file_names_them(self):
        import ast
        found = []
        for path in _sources():
            if path.name == Path(__file__).name:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Attribute) and node.attr in REMOVED_IN_3_14
                        and isinstance(node.value, ast.Name) and node.value.id == "ast"):
                    found.append("%s:%d  ast.%s" % (path.relative_to(ROOT), node.lineno, node.attr))
        self.assertEqual(found, [], "\n" + "\n".join(found))

    def test_an_app_translates_without_them(self):
        import subprocess
        source = "\n".join((
            'from apkpy_lib import *',
            'home = Screen(id="home")',
            'out = label("", id="out", screen=home)',
            'def go():',
            '    parts = "a,b".split(",")',
            '    second = parts[1]',
            '    count = 2',
            '    total = count',
            '    out.set_value(f"{second} x{total}")',
            'button("Go", id="go", screen=home, command=go)',
            'run(start_screen=home)', ''))
        import os
        # The child writes the Java in the console's code page unless told
        # otherwise; on a Portuguese Windows a "ã" in it was not UTF-8 and
        # the test failed reading the answer, not on the translation.
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        done = subprocess.run([sys.executable, "-c", WITHOUT_THEM], input=source, capture_output=True,
                              text=True, encoding="utf-8", timeout=300, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-3000:])
        self.assertNotIn("C4001", done.stdout)
        self.assertIn("_apkpyListGet(String.valueOf(parts), String.valueOf(1))", done.stdout)
        self.assertIn('" x"', done.stdout)


if __name__ == "__main__":
    unittest.main()
