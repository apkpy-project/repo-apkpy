# -*- coding: utf-8 -*-
"""virtual_collection(appear=, stagger=): rows that arrive and leave.

The numbers are list_motion_rules.py's. The phone gets ApkpyItemMotion, the
Previewer one picture over the list (features/list_motion.py).
"""

import unittest
from unittest import mock

from apkpy_lib import list_motion_rules as rules, motion, ui
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.diagnostics import ApkpyError
from apkpy_lib.features import list_motion

from test_real_screens import Previewed


def _app(args, theme=''):
    return ('from apkpy_lib import *\nhome = Screen(id="home")\n'
            'songs = virtual_collection([{"id": 1, "title": "One"}, {"id": 2, "title": "Two"}], '
            'id="songs", screen=home%s)\n'
            'run(start_screen=home%s)\n' % (args, theme))


def _files(args, theme=''):
    return translate_python_to_android(_app(args, theme))


class TheRules(unittest.TestCase):

    def test_what_a_change_did(self):
        change = rules.plan(['a', 'b', 'c'], ['a', 'c', 'd'])
        self.assertEqual(change, {'leaving': ['b'], 'arriving': ['d'],
                                  'moved': ['c'], 'staying': ['a']})

    def test_rows_are_known_by_id_and_twins_are_two_rows(self):
        names = rules.keys_of([{'id': 7, 't': 'x'}, 'same', 'same'])
        self.assertEqual(len(set(names)), 3)
        self.assertEqual(rules.keys_of([{'id': 7, 't': 'x'}])[0],
                         rules.keys_of([{'id': 7, 't': 'changed'}])[0])

    def test_a_long_list_does_not_keep_anybody_waiting(self):
        self.assertEqual(rules.delay(3, 40), 120)
        self.assertEqual(rules.delay(500, 40), rules.delay(rules.STAGGERED_ROWS - 1, 40))

    def test_what_leaves_then_what_moves_then_what_arrives(self):
        self.assertEqual(rules.starts(True, True, 144, 180), (144, 324))
        self.assertEqual(rules.starts(False, True, 144, 180), (0, 180))
        self.assertEqual(rules.starts(False, False, 144, 180), (0, 0))

    def test_the_times_follow_the_theme(self):
        base = motion.duration('visibility', 'standard')
        self.assertEqual(rules.times('standard')[0], round(base * rules.ARRIVE_MOMENTS))
        self.assertEqual(rules.times('none'), (0, 0, 0))

    def test_what_it_refuses(self):
        for appear, stagger, words in (('spin', None, 'not a way for a row'),
                                       (None, 40, 'needs appear='),
                                       ('rise', -1, 'milliseconds'),
                                       ('rise', True, 'milliseconds'),
                                       ('rise', 900, 'milliseconds')):
            with self.assertRaises(ApkpyError) as caught:
                rules.parse(appear, stagger)
            self.assertIn(words, str(caught.exception))


class ThePhone(unittest.TestCase):

    def test_the_list_gets_its_animator_after_the_adapter(self):
        files = _files(', appear="rise", stagger=30')
        self.assertNotIn('error.txt', files)
        java = files['java/Screen_homeActivity.java']
        arrive, leave, move = rules.times(None)
        self.assertIn('ApkpyItemMotion.attach(', java)
        self.assertIn('savedInstanceState == null, %dL, %dL, %dL, 30L, 16.0, 1.0);'
                      % (arrive, leave, move), java)
        self.assertLess(java.index('.setAdapter('), java.index('ApkpyItemMotion.attach('))
        self.assertIn('java/ApkpyItemMotion.java', files)
        self.assertIn('java/ApkpyEase.java', files)

    def test_a_list_without_it_is_as_it_was(self):
        files = _files('')
        self.assertNotIn('java/ApkpyItemMotion.java', files)
        self.assertNotIn('ApkpyItemMotion', files['java/Screen_homeActivity.java'])
        self.assertIn('.setItemAnimator(null);', files['java/Screen_homeActivity.java'])

    def test_motion_none_is_a_list_that_does_not_move(self):
        files = _files(', appear="rise"', ', theme=Theme(motion="none")')
        self.assertNotIn('java/ApkpyItemMotion.java', files)
        self.assertNotIn('ApkpyItemMotion', files['java/Screen_homeActivity.java'])

    def test_what_it_refuses(self):
        self.assertIn('U2051', _files(', appear="spin"').get('error.txt', ''))
        self.assertIn('needs appear=', _files(', stagger=40').get('error.txt', ''))
        written = translate_python_to_android(_app(', appear=kind').replace(
            'songs =', 'kind = "rise"\nsongs ='))
        self.assertIn('written out', written.get('error.txt', ''))


class ThePreviewer(unittest.TestCase):

    BODY = ('home = Screen(id="home")\n'
            'songs = virtual_collection([{"id": i, "title": "Row %d" % i} for i in range(4)], '
            'id="songs", screen=home, item_height=60, appear="rise", stagger=20)\n')

    def _still(self, p, comp):
        p.until(lambda: comp._row_motion.overlay is None and comp._row_motion.track is None)

    def test_the_first_rows_arrive_one_after_the_other(self):
        played = []
        real = list_motion.ListMotion._play

        def spy(motion_of, *args):
            real(motion_of, *args)
            played.append([(s['kind'], s['at']) for s in motion_of.sprites])

        with mock.patch.object(list_motion.ListMotion, '_play', spy):
            with Previewed(self.BODY, '#songs { height: 300px; }') as p:
                self._still(p, p.ns['songs'])
        self.assertEqual(played, [[('arrive', 0), ('arrive', 20), ('arrive', 40), ('arrive', 60)]])

    def test_a_row_added_arrives(self):
        with Previewed(self.BODY, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self._still(p, songs)
            songs.append_items([{'id': 9, 'title': 'New'}])
            kinds = [s['kind'] for s in songs._row_motion.sprites]
            self.assertEqual(kinds, ['arrive'])
            self._still(p, songs)

    def test_a_row_removed_fades_and_the_others_close_the_gap(self):
        with Previewed(self.BODY, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self._still(p, songs)
            songs.remove_item(1)
            kinds = [s['kind'] for s in songs._row_motion.sprites]
            self.assertEqual(kinds.count('leave'), 1)
            self.assertEqual(kinds.count('move'), 2)
            moved = [s for s in songs._row_motion.sprites if s['kind'] == 'move']
            self.assertEqual([s['at'] for s in moved], [rules.times('standard')[1]] * 2)
            self.assertTrue(all(s['to_y'] == s['y'] - 60 for s in moved))
            self._still(p, songs)

    def test_an_empty_list_that_gets_rows_arrives_too(self):
        body = ('home = Screen(id="home")\n'
                'songs = virtual_collection([], id="songs", screen=home, item_height=60, '
                'appear="fade")\n')
        with Previewed(body, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self.assertIsNone(songs._row_motion.overlay)
            songs.set_items([{'id': 1, 'title': 'One'}, {'id': 2, 'title': 'Two'}])
            self.assertEqual([s['kind'] for s in songs._row_motion.sprites], ['arrive'] * 2)
            self._still(p, songs)

    def test_new_rows_for_old_ones_are_just_there(self):
        with Previewed(self.BODY, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self._still(p, songs)
            songs.set_items([{'id': 50, 'title': 'Other'}])
            self.assertIsNone(songs._row_motion.overlay)

    def test_a_second_change_starts_from_the_first_ended(self):
        with Previewed(self.BODY, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self._still(p, songs)
            songs.remove_item(0)
            songs.remove_item(1)
            self.assertEqual(len(songs.kwargs['items']), 2)
            self._still(p, songs)

    def test_motion_none_has_no_picture_over_the_list(self):
        with mock.patch.object(ui, '_motion_preset', lambda: 'none'):
            with Previewed(self.BODY, '#songs { height: 300px; }') as p:
                self.assertIsNone(p.ns['songs']._row_motion)

    def test_leaving_the_screen_takes_the_picture_away(self):
        body = self.BODY + 'other = Screen(id="other")\nlabel("x", screen=other)\n'
        with Previewed(body, '#songs { height: 300px; }') as p:
            songs = p.ns['songs']
            self._still(p, songs)
            motion_of = songs._row_motion
            songs.remove_item(1)
            self.assertIsNotNone(motion_of.track)
            p.app.render_screen(p.ns['other'])
            p.settle(0.05)
            self.assertIsNone(motion_of.overlay)
            self.assertIsNone(motion_of.track)


if __name__ == '__main__':
    unittest.main()
