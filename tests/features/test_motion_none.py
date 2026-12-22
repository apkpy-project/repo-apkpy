# -*- coding: utf-8 -*-
"""Theme(motion="none") turns everything off, on both sides.

The shimmer, the skeleton's pulse, the sheet's slide and the picture viewer's
zoom had times of their own and went on moving: somebody who asked for no
animation still got them.
"""

import unittest
from unittest import mock

from apkpy_lib import ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.core.features import zoom as zoom_feature
from apkpy_lib.features import shimmer

from test_real_screens import Previewed


def _phone(body, css='', theme='Theme(motion="none")'):
    source = ('from apkpy_lib import *\nhome = Screen(id="home")\n' + body +
              '\nstyle = """\n' + css + '\n"""\n'
              'run(start_screen=home, theme=%s)\n' % theme)
    files = translate_python_to_android(source)
    assert 'error.txt' not in files, files.get('error.txt', '')[:600]
    return files, files['java/Screen_homeActivity.java']


class ThePhone(unittest.TestCase):

    SHINE = 'container(id="bar", screen=home)\n'
    SHINE_CSS = 'bar { height: 40px; shimmer: 1400ms; }'

    def test_no_shimmer(self):
        files, java = _phone(self.SHINE, self.SHINE_CSS)
        self.assertNotIn('ApkpyShimmer.on(', java)
        self.assertNotIn('java/ApkpyShimmer.java', files)

    def test_the_shimmer_is_there_otherwise(self):
        files, java = _phone(self.SHINE, self.SHINE_CSS, 'Theme()')
        self.assertIn('ApkpyShimmer.on(', java)

    def test_the_skeleton_stands_still(self):
        body = 'wait = skeleton(id="wait", screen=home)\n'
        _files, java = _phone(body)
        self.assertNotIn('new AlphaAnimation(0.48f', java)
        _files, java = _phone(body, theme='Theme()')
        self.assertIn('new AlphaAnimation(0.48f', java)

    def test_the_sheet_does_not_slide(self):
        body = ('def go():\n    filters.open()\n'
                'filters = bottom_sheet("Filters", id="filters", screen=home)\n'
                'label("In it", parent=filters)\n'
                'button("Open", command=go, screen=home)\n')
        _files, java = _phone(body)
        self.assertIn('dialog.getWindow().setWindowAnimations(0);', java)
        _files, java = _phone(body, theme='Theme()')
        self.assertNotIn('setWindowAnimations(0)', java)

    def test_the_zoom_is_at_once(self):
        java = zoom_feature.java_source('x', 'none')
        self.assertIn('static final long OPEN_MS = 0L;', java)
        self.assertIn('static final long CLOSE_MS = 0L;', java)
        self.assertNotIn('OPEN_MS = 0L', zoom_feature.java_source('x', 'standard'))


class ThePreviewer(unittest.TestCase):

    def test_no_band(self):
        with Previewed('home = Screen(id="home")\nlabel("x", screen=home)\n', '') as p:
            canvas = tk_canvas(p)
            self.assertFalse(shimmer.attach(canvas, '1400ms', preset='none'))
            self.assertTrue(shimmer.attach(canvas, '1400ms', preset='standard'))

    def test_the_skeleton_schedules_nothing(self):
        with mock.patch.object(ui, '_motion_preset', lambda: 'none'):
            with Previewed('home = Screen(id="home")\n'
                           'wait = skeleton(id="wait", screen=home)\n', '') as p:
                canvas = p.ns['wait'].widget
                before = canvas.find_all()
                p.settle(0.2)
                # Drawn once, and the same items are still there.
                self.assertTrue(before)
                self.assertEqual(before, canvas.find_all())


def tk_canvas(previewed):
    import tkinter as tk
    return tk.Canvas(previewed.app.root, width=40, height=40)


if __name__ == '__main__':
    unittest.main()
