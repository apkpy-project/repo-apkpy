"""One public function or class of a pure-Python module, with what it needs.

``ModuleIndex(path).source("hls_to_rgb")`` is the function and every
module-level definition it reaches (constants, helpers, the classes it
builds), in the order the module has them, as the module wrote them. A
statement is kept as its own lines of the file, so a docstring or a comment
inside a function comes along, and nothing is rewritten.

What a function needs is read from the symbol table: the global names its
body, its decorators and its defaults read. A name the module makes while it
runs (``globals().update(...)``) is not there to read, and the unit is then
missing it; the check against CPython says so.

The pure-Python fallback of an accelerator (``try: from _heapq import *``
``except ImportError: <Python>``) is read as if it stood at the top.
"""

import ast
import symtable
import textwrap
import tokenize

_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _is_accelerator_try(node):
    """``try: from _x import ... except ImportError: ...``: the except is the Python."""
    if not isinstance(node, ast.Try) or not node.handlers:
        return False
    for stmt in node.body:
        if isinstance(stmt, ast.ImportFrom) and (stmt.module or "").startswith("_"):
            continue
        if isinstance(stmt, ast.Import) and all(a.name.startswith("_") for a in stmt.names):
            continue
        return False
    return True


def _bound(node):
    """The module-level names a statement binds."""
    out = set()
    if isinstance(node, _DEFS):
        out.add(node.name)
    elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            for sub in ast.walk(target):
                if isinstance(sub, ast.Name):
                    out.add(sub.id)
    elif isinstance(node, ast.Import):
        for alias in node.names:
            out.add(alias.asname or alias.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            if alias.name != "*":
                out.add(alias.asname or alias.name)
    else:
        for field in ("body", "orelse", "finalbody", "handlers"):
            for stmt in getattr(node, field, None) or []:
                out |= _bound(stmt)
    return out


def _loads(node):
    return {sub.id for sub in ast.walk(node)
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load)}


def _table_globals(table):
    """Every global name a function (and what is nested in it) reads.

    A class body looks a name up in the module when the class has not bound
    it yet, so ``_file_template = _file_template`` (difflib's HtmlDiff) reads
    the module's: every name a class body reads counts.
    """
    out = set()
    in_class = table.get_type() == "class"
    for symbol in table.get_symbols():
        if symbol.is_global() or symbol.is_declared_global() \
                or (in_class and symbol.is_referenced()):
            out.add(symbol.get_name())
    for child in table.get_children():
        out |= _table_globals(child)
    return out


def public_units(tree):
    """The module's public functions and classes: its __all__, or the names
    without a leading underscore. In the order the module defines them."""
    listed = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            try:
                listed = set(ast.literal_eval(node.value))
            except ValueError:
                pass
    units = []
    for node in tree.body:
        nodes = [node]
        if _is_accelerator_try(node):
            nodes = [s for h in node.handlers for s in h.body]
        for sub in nodes:
            if isinstance(sub, _DEFS) and sub.name not in units:
                public = sub.name in listed if listed is not None \
                    else not sub.name.startswith("_")
                if public:
                    units.append(sub.name)
    return units


class ModuleIndex(object):
    """The top-level statements of one module file, and what each one needs."""

    def __init__(self, path):
        self.path = path
        with tokenize.open(path) as handle:         # honours a coding: line
            self.src = handle.read()
        self.lines = self.src.splitlines(True)
        self.tree = ast.parse(self.src, filename=path)
        table = symtable.symtable(self.src, path, "exec")
        self.children = {}
        for child in table.get_children():
            self.children.setdefault(child.get_name(), []).append(child)
        self.stmts, self.binds = [], {}
        for node in self.tree.body:
            nodes = [node]
            if _is_accelerator_try(node):
                nodes = [s for h in node.handlers for s in h.body
                         if not isinstance(s, ast.Pass)]
            for stmt in nodes:
                index = len(self.stmts)
                self.stmts.append(stmt)
                for name in _bound(stmt):
                    self.binds.setdefault(name, []).append(index)

    def units(self):
        return public_units(self.tree)

    def _table(self, node):
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        for table in self.children.get(node.name, []):
            if start <= table.get_lineno() <= node.lineno:
                return table
        return None

    def needs(self, node):
        """The global names a statement reads when it runs, or when what it
        defines is called."""
        if not isinstance(node, _DEFS):
            return _loads(node)
        parts = list(node.decorator_list)
        if isinstance(node, ast.ClassDef):
            parts += list(node.bases) + [k.value for k in node.keywords]
        else:
            args = node.args
            parts += list(args.defaults) + [d for d in args.kw_defaults if d is not None]
            for arg in (getattr(args, "posonlyargs", []) + args.args + args.kwonlyargs
                        + [args.vararg, args.kwarg]):
                if arg is not None and arg.annotation is not None:
                    parts.append(arg.annotation)
            if node.returns is not None:
                parts.append(node.returns)
        names = set()
        for part in parts:
            names |= _loads(part)
        table = self._table(node)
        names |= _table_globals(table) if table is not None else _loads(node)
        return names

    def closure(self, units):
        """The statements *units* need, in the module's order."""
        todo = list(units) if not isinstance(units, str) else [units]
        included = set()
        while todo:
            name = todo.pop()
            for index in self.binds.get(name, []):
                if index in included:
                    continue
                included.add(index)
                for needed in self.needs(self.stmts[index]):
                    if needed in self.binds:
                        todo.append(needed)
        return [self.stmts[i] for i in sorted(included)]

    def text(self, node):
        """A statement as the file has it, decorators included, moved to the
        left edge when it came out of an except."""
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        text = textwrap.dedent("".join(self.lines[start - 1:node.end_lineno])).rstrip()
        if text[:1].isspace():
            # A line of a docstring at the left edge kept dedent from moving
            # the rest: rebuild it from the tree (3.9 and later).
            unparse = getattr(ast, "unparse", None)
            if unparse is None:
                raise ValueError("line %d cannot be taken out on its own" % node.lineno)
            text = unparse(node)
        return text

    def source(self, units):
        """*units* and what they need, as the text of a module."""
        return "\n\n\n".join(self.text(s) for s in self.closure(units)) + "\n"
