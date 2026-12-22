"""A module-level function defined again under the same name.

Python lets a file say ``def f():`` twice. Calls made once the file is read
reach the last one, but whatever ran between the two definitions saw the
first: ``_f = f`` keeps it, and ``f()`` at the top of the file calls it. The
standard library does this to wrap a function (``locale.localeconv``)::

    def localeconv(): ...            # the first
    _localeconv = localeconv         # kept
    def localeconv():                # the second, which calls the first
        d = _localeconv()
        ...

The compiler keeps one function per name, the last, so ``_localeconv`` held
the second and the second called itself until the stack ran out.

When something between the two definitions reads the name, the first one
gets a name of its own (``localeconv_apkpy_1``) and those reads follow it.
Function bodies are left alone: they run later, after the file is read, and
then the name means the last definition, as in Python. A first definition
nothing reads before the next one is dead, and stays as it was.
"""

import ast

from .use_before_def import _run_now

_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
_MARK = "_apkpy_"
# The names given here -> the name the app wrote, for messages
# (unsupported.as_written). Emptied by each rename().
SHOWN = {}


def _reads(stmt, name):
    """The Name nodes of *stmt* that read *name* while the module is read."""
    return [node for node in _run_now(stmt)
            if isinstance(node, ast.Name) and node.id == name
            and isinstance(node.ctx, ast.Load)]


def _rebinds(stmt, name):
    """True when *stmt* gives *name* another value at module level."""
    if isinstance(stmt, _DEFS + (ast.ClassDef,)):
        return stmt.name == name
    for node in _run_now(stmt):
        if isinstance(node, ast.Name) and node.id == name \
                and isinstance(node.ctx, (ast.Store, ast.Del)):
            return True
    return False


def rename(tree):
    """Give an earlier definition read before the next one a name of its own."""
    SHOWN.clear()
    body = tree.body
    taken = {getattr(node, 'id', None) or getattr(node, 'name', None)
             for node in ast.walk(tree)} - {None}
    for i, stmt in enumerate(body):
        if not isinstance(stmt, _DEFS):
            continue
        name = stmt.name
        reads, redefined = [], False
        for later in body[i + 1:]:
            if isinstance(later, _DEFS) and later.name == name:
                # The decorators of the next def run before it binds the name.
                for deco in later.decorator_list:
                    reads.extend(_reads(deco, name))
                redefined = True
                break
            reads.extend(_reads(later, name))
            if _rebinds(later, name):
                break
        if not (redefined and reads):
            continue
        k = 1
        while "%s%s%d" % (name, _MARK, k) in taken:
            k += 1
        fresh = "%s%s%d" % (name, _MARK, k)
        taken.add(fresh)
        SHOWN[fresh] = name
        stmt.name = fresh
        for node in reads:
            node.id = fresh
    return tree
