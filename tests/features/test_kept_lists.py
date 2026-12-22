# -*- coding: utf-8 -*-
"""A list keeps its rows when the phone turns.

onCreate fills a list with the rows the source starts with, so after a
rotation a removed row came back (seen on the phone, 21-11-2026) while the
app's variables carried on from where they were.
"""

import os
import subprocess
import tempfile
import unittest

from apkpy_lib.core.compiler import translate_python_to_android

HEAD = 'from apkpy_lib import *\nhome = Screen(id="home")\n'
ROWS = '[{"id": 1, "title": "One"}, {"id": 2, "title": "Two"}]'


def _java(body):
    files = translate_python_to_android(HEAD + body + 'run(start_screen=home)\n')
    assert 'error.txt' not in files, files.get('error.txt', '')[:600]
    return files['java/Screen_homeActivity.java']


class TheRowsAreHandedOver(unittest.TestCase):

    def test_a_list_the_app_changes(self):
        java = _java('feed = virtual_collection(%s, id="feed", screen=home)\n'
                     'def drop():\n    feed.remove_item(2)\n'
                     'button("x", command=drop, screen=home)\n' % ROWS)
        self.assertIn('onRetainCustomNonConfigurationInstance()', java)
        self.assertIn('_kept.put("vc1", new java.util.ArrayList<>(vc1_items));', java)
        self.assertIn('vc1_items.addAll((java.util.ArrayList<String>) _kept.get("vc1"));', java)
        self.assertIn('vc1Adapter.notifyDataSetChanged();',
                      java[java.index('private void _apkpyRestoreLists'):])

    def test_they_go_back_after_on_mount(self):
        java = _java('feed = virtual_collection(%s, id="feed", screen=home)\n'
                     'def start():\n    feed.append_items([{"id": 3, "title": "Three"}])\n'
                     'lifecycle(home, on_mount=start)\n' % ROWS)
        create = java[java.index('protected void onCreate'):]
        self.assertLess(create.index('pythonCallback_start();'),
                        create.index('_apkpyRestoreLists();'))

    def test_a_list_that_has_loaded_its_last_page_stays_so(self):
        # Otherwise the end of the list asks for the last page once more,
        # and its rows are there twice.
        java = _java('def more():\n    feed.append_items([{"id": 3, "title": "T"}], has_more=False)\n'
                     'feed = virtual_collection(%s, id="feed", screen=home, on_end_reached=more)\n' % ROWS)
        self.assertIn('_kept.put("vc1:more", vc1HasMore);', java)
        self.assertIn('vc1HasMore = Boolean.TRUE.equals(_kept.get("vc1:more"));', java)

    def test_what_can_still_be_undone(self):
        java = _java('feed = virtual_collection(%s, id="feed", screen=home)\n'
                     'def drop():\n    feed.remove_item(2, optimistic=True)\n'
                     'button("x", command=drop, screen=home)\n' % ROWS)
        self.assertIn('_kept.put("vc1:undo",', java)
        self.assertIn('vc1Optimistic.putAll(', java)

    def test_rows_a_swipe_takes_away(self):
        java = _java('def gone(item):\n    toast("x")\n'
                     'feed = virtual_collection(%s, id="feed", screen=home, '
                     'swipe_left=swipe("delete", "Delete", on_swipe=gone))\n' % ROWS)
        self.assertIn('_kept.put("vc1",', java)

    def test_a_plain_list_view(self):
        java = _java('names = list_view(["a", "b"], id="names", screen=home)\n'
                     'def fill():\n    names.set_items(["c"])\n'
                     'button("x", command=fill, screen=home)\n')
        self.assertIn('_apkpyRestoreLists();', java)
        self.assertIn('_items.addAll((java.util.ArrayList<String>)', java)

    def test_a_list_nothing_changes_pays_nothing(self):
        java = _java('feed = virtual_collection(%s, id="feed", screen=home)\n' % ROWS)
        self.assertNotIn('onRetainCustomNonConfigurationInstance', java)
        self.assertNotIn('_apkpyRestoreLists', java)

    def test_the_load_on_mount_is_not_counted_twice(self):
        java = _java('feed = virtual_collection([], id="feed", screen=home)\n'
                     'def start():\n    feed.append_items([{"id": 3, "title": "Three"}])\n'
                     'def older():\n    feed.prepend_items([{"id": 4, "title": "Four"}])\n'
                     'button("x", command=older, screen=home)\n'
                     'lifecycle(home, on_mount=start)\n')
        self.assertIn('_apkpyHandedBack.add("vc1");', java)
        self.assertEqual(java.count('if (_apkpySeenAgain("vc1"'), 2)    # the append and the prepend

    def test_without_on_mount_nothing_is_second_guessed(self):
        java = _java('feed = virtual_collection(%s, id="feed", screen=home)\n'
                     'def add():\n    feed.append_items([{"id": 3, "title": "Three"}])\n'
                     'button("x", command=add, screen=home)\n' % ROWS)
        self.assertNotIn('_apkpySeenAgain', java)

    def test_only_the_first_load_and_only_the_same_rows(self):
        """The check itself, run on a JVM."""
        from apkpy_lib.core.features import kept_lists
        from test_motion_curves import TOOLING
        if not TOOLING:
            self.skipTest('no JDK')
        source = ('import java.util.*;\npublic class Main {\n' + kept_lists.SEEN_AGAIN + '''
    void run() {
        List<String> kept = new ArrayList<>(Arrays.asList("a", "b"));
        System.out.print(_apkpySeenAgain("x", Arrays.asList("a"), kept) + " ");
        _apkpyHandedBack.add("x");
        System.out.print(_apkpySeenAgain("x", Arrays.asList("a", "b"), kept) + " ");
        System.out.print(_apkpySeenAgain("x", Arrays.asList("a"), kept) + " ");
        _apkpyHandedBack.add("x");
        System.out.print(_apkpySeenAgain("x", Arrays.asList("a", "c"), kept) + " ");
        System.out.print(_apkpyHandedBack.isEmpty());
    }
    public static void main(String[] args) { new Main().run(); }
}
''')
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'Main.java')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(source)
            subprocess.run([TOOLING[0], '-encoding', 'UTF-8', '-d', folder, path], check=True,
                           capture_output=True)
            ran = subprocess.run([TOOLING[1], '-cp', folder, 'Main'], capture_output=True, text=True)
        self.assertEqual(ran.stdout.strip(), 'false true false false true')

    def test_the_rows_handed_back_do_not_play_the_entrance(self):
        from apkpy_lib.core.features import list_motion
        self.assertIn('private boolean handedBack = !first;', list_motion.JAVA)


if __name__ == '__main__':
    unittest.main()
