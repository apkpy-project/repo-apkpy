# -*- coding: utf-8 -*-
"""The tree ``ast.parse`` gives, in the shape Python 3.9 and later give it.

Python 3.8 wraps what goes between square brackets: ``parts[0]`` is
``Subscript(slice=Index(value=Constant(0)))`` there, and ``Constant(0)``
directly from 3.9 on. The translator reads the 3.9 shape. On 3.8 an index
it did not unwrap was not an error: ``parts[0]`` reached the phone as the
item at index "", which is nothing, and the Previewer -- running Python --
showed the right item. So the tree is put in one shape as it is read, and
everything after this sees the same thing on every version.
"""

import ast
import sys


class _To39(ast.NodeTransformer):
    """``Index(value=x)`` becomes ``x``; ``ExtSlice(dims)`` a tuple of them."""

    def visit_Index(self, node):
        # An Index has no position of its own; what it holds does.
        return self.visit(node.value)

    def visit_ExtSlice(self, node):
        dims = [self.visit(dim) for dim in node.dims]
        tuple_node = ast.Tuple(elts=dims, ctx=ast.Load())
        return ast.copy_location(tuple_node, dims[0]) if dims else tuple_node


def normalise(tree):
    """``tree`` in the 3.9 shape. On 3.9 and later it is returned untouched."""
    if sys.version_info >= (3, 9):
        return tree
    tree = _To39().visit(tree)
    return ast.fix_missing_locations(tree)


def parse(source, filename="<unknown>", mode="exec"):
    """``ast.parse``, in the 3.9 shape on every version.

    A piece of Python the translator writes itself and parses (int_keys.py
    builds ``v = d[k]`` this way) goes through here too: on 3.8 its index
    came wrapped, and the phone read ``d[""]``.
    """
    return normalise(ast.parse(source, filename=filename, mode=mode))


class _To38(ast.NodeTransformer):
    """The 3.9 shape back to the one 3.8's ``compile()`` takes.

    ``index`` and ``ext`` are 3.8's ``ast.Index`` and ``ast.ExtSlice``; the
    tests hand in look-alikes, since later versions cannot make them.
    """

    def __init__(self, index, ext):
        self.index, self.ext = index, ext

    def visit_Subscript(self, node):
        self.generic_visit(node)
        part = node.slice
        if isinstance(part, ast.Slice):
            return node
        if isinstance(part, ast.Tuple) and any(isinstance(e, ast.Slice) for e in part.elts):
            node.slice = self.ext(dims=[e if isinstance(e, ast.Slice) else self.index(value=e)
                                        for e in part.elts])
        else:
            node.slice = self.index(value=part)
        return node


def native(tree):
    """``tree`` in the shape ``compile()`` takes on the Python running.

    Everything after ``parse`` holds the 3.9 shape, and 3.8's ``compile()``
    refuses it ("expected some sort of slice"). module_constants.py works out
    ``FIRST = NAMES[0].title()`` at build by compiling the tree; on 3.8 that
    failed without a word and FIRST was never declared, so javac stopped.
    """
    if sys.version_info >= (3, 9):
        return tree
    return ast.fix_missing_locations(_To38(ast.Index, ast.ExtSlice).visit(tree))
