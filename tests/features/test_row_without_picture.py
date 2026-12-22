# -*- coding: utf-8 -*-
"""A row with no picture has no picture box, as on the phone.

The phone makes the ImageView GONE when a row's image is empty. The Previewer
drew a dark square in its place, in every list whose items had no image.
"""

import tkinter as tk
import unittest

from test_real_screens import Previewed

BODY = ('home = Screen(id="home")\n'
        'songs = virtual_collection(%s, id="songs", screen=home, item_height=%d%s)\n')
PLAIN = '[{"id": 1, "title": "One"}, {"id": 2, "title": "Two"}]'
MIXED = '[{"id": 1, "title": "One"}, {"id": 2, "title": "Two", "image": "missing.png"}]'


def _under(widget):
    found, pending = [], [widget]
    while pending:
        current = pending.pop()
        found.append(current)
        pending.extend(current.winfo_children())
    return found


def _boxes(comp):
    # A row's badge is a small canvas too; the picture box is the tall one.
    return [w for w in _under(comp.widget) if isinstance(w, tk.Canvas)
            and w is not comp.widget and w.winfo_ismapped() and w.winfo_height() >= 40]


def _label(comp, text):
    return next(w for w in _under(comp.widget)
                if isinstance(w, tk.Label) and w.cget('text') == text)


class ARowWithoutAPicture(unittest.TestCase):

    def test_there_is_no_box(self):
        with Previewed(BODY % (PLAIN, 60, ''), '') as p:
            self.assertEqual(_boxes(p.ns['songs']), [])

    def test_only_the_row_with_a_picture_has_one(self):
        with Previewed(BODY % (MIXED, 60, ''), '') as p:
            self.assertEqual(len(_boxes(p.ns['songs'])), 1)

    def test_its_text_starts_at_the_row_padding(self):
        with Previewed(BODY % (PLAIN, 60, ''), '') as p:
            songs = p.ns['songs']
            inset = _label(songs, 'One').winfo_rootx() - songs.widget.winfo_rootx()
            self.assertIn(inset, (10, 11))          # 11 with the row's 1px outline

    def test_a_reused_row_gets_its_box_back(self):
        with Previewed(BODY % (PLAIN, 60, ''), '') as p:
            songs = p.ns['songs']
            songs.set_items([{'id': 3, 'title': 'Three', 'image': 'missing.png'}])
            p.settle(0.1)
            self.assertEqual(len(_boxes(songs)), 1)
            songs.set_items([{'id': 4, 'title': 'Four'}])
            p.settle(0.1)
            self.assertEqual(_boxes(songs), [])

    def test_in_a_grid_too(self):
        grid = ', layout="grid", columns=2'
        with Previewed(BODY % (MIXED, 224, grid), '') as p:
            songs = p.ns['songs']
            self.assertEqual(len(_boxes(songs)), 1)
            songs.set_items([{'id': 5, 'title': 'A', 'image': 'x.png'},
                             {'id': 6, 'title': 'B', 'image': 'y.png'}])
            p.settle(0.1)
            self.assertEqual(len(_boxes(songs)), 2)
            first = _boxes(songs)[0]
            self.assertLess(first.winfo_rooty(), _label(songs, 'A').winfo_rooty())


if __name__ == '__main__':
    unittest.main()
