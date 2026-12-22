# -*- coding: utf-8 -*-
"""glass: liquid | clear | frosted, and backdrop-filter, on both runtimes.

glass_rules decides the numbers once; the phone (ApkpyGlass) and the
Previewer (features/glass.py) draw from them.
"""

import math
import tkinter as tk
import unittest

from apkpy_lib import glass_rules as rules
from apkpy_lib.core import style_parser
from apkpy_lib.core.features import glass as phone_glass
from apkpy_lib.theme import nav_look

from test_real_screens import Previewed, _build, _java

_CARD_APP = ('home = Screen(id="home")\n'
             'box = card(id="pane", screen=home)\n'
             'label("Hi", parent=box)\n')
_BOX_APP = ('home = Screen(id="home")\n'
            'box = container(id="pane", screen=home)\n'
            'label("Hi", parent=box)\n')
_NAV_APP = ('home = Screen(id="home", scroll=True)\n'
            'other = Screen(id="other")\n'
            'label("Hi", screen=home)\n'
            'label("Yo", screen=other)\n'
            'bottom_nav([home, other], labels=["A", "B"], icons=["home", "person"])\n')


class Rules(unittest.TestCase):

    def test_the_kinds(self):
        liquid = rules.parse({'glass': 'liquid'})
        self.assertEqual(liquid.kind, 'liquid')
        self.assertGreater(liquid.depth, 0)
        frosted = rules.parse({'glass': 'Frosted'})
        self.assertEqual(frosted.depth, 0)          # not bent
        self.assertGreater(frosted.blur, liquid.blur)
        self.assertLess(rules.parse({'glass': 'clear'}).blur, liquid.blur)

    def test_nothing_or_no(self):
        for value in (None, '', 'none', 'off'):
            self.assertIsNone(rules.parse({'glass': value}))
        self.assertIsNone(rules.parse({}))
        self.assertIsNone(rules.parse({'backdrop-filter': 'none'}))
        self.assertIsNone(rules.parse({'backdrop-filter': 'blur(0px)'}))

    def test_backdrop_filter_alone_is_the_blur_alone(self):
        glass = rules.parse({'backdrop-filter': 'blur(12px) saturate(160%)'})
        self.assertEqual(glass.kind, 'backdrop')
        self.assertEqual((glass.blur, glass.saturate), (12.0, 1.6))
        self.assertEqual((glass.depth, glass.rim, glass.sheen), (0.0, 0.0, 0.0))

    def test_backdrop_filter_tunes_a_kind(self):
        glass = rules.parse({'glass': 'liquid', 'backdrop-filter': 'blur(20px)'})
        self.assertEqual(glass.kind, 'liquid')
        self.assertEqual(glass.blur, 20.0)
        self.assertEqual(glass.saturate, rules.parse({'glass': 'liquid'}).saturate)

    def test_backdrop_reading(self):
        self.assertEqual(rules.parse_backdrop('saturate(1.8)'), {'saturate': 1.8})
        self.assertEqual(rules.parse_backdrop('blur(4dp)'), {'blur': 4.0})
        self.assertEqual(rules.parse_backdrop('brightness(2)'), {})

    def test_unknown_values(self):
        self.assertTrue(rules.unknown_value('shiny'))
        self.assertFalse(rules.unknown_value('liquid'))
        self.assertFalse(rules.unknown_value('none'))

    def test_the_edge_bends_like_a_circle(self):
        self.assertEqual(rules.bend(0.0), 0.0)
        self.assertEqual(rules.bend(1.0), 1.0)
        self.assertAlmostEqual(rules.bend(0.6), 1 - math.sqrt(1 - 0.36))
        self.assertLess(rules.bend(0.5), 0.5)       # flat inside, steep at the rim

    def test_the_offset_points_out_and_only_at_the_edge(self):
        w, h, r, bezel, depth = 200.0, 80.0, 40.0, 18.0, 12.0
        self.assertEqual(rules.offset(100, 40, w, h, r, bezel, depth), (0.0, 0.0))
        dx, dy = rules.offset(100, 0.5, w, h, r, bezel, depth)      # the top edge
        self.assertAlmostEqual(dx, 0.0, places=6)
        self.assertLess(dy, 0)                                       # shows what is above
        self.assertAlmostEqual(-dy, depth * rules.bend(1 - 0.5 / bezel))
        dx, dy = rules.offset(199.5, 40, w, h, r, bezel, depth)     # the right edge
        self.assertGreater(dx, 0)
        self.assertEqual(rules.offset(-5, 40, w, h, r, bezel, depth), (0.0, 0.0))

    def test_saturation_is_androids(self):
        matrix = rules.saturation_matrix(1.6)
        for row in matrix:
            self.assertAlmostEqual(sum(row[:3]), 1.0)               # greys stay grey
        self.assertEqual(rules.saturation_matrix(1.0)[0][:3], (1.0, 0.0, 0.0))

    def test_blur_radius_for_android(self):
        for sigma in (2.0, 8.0, 18.0):
            self.assertAlmostEqual(0.57735 * rules.android_blur_radius(sigma) + 0.5, sigma)
        self.assertEqual(rules.android_blur_radius(0.3), 0.0)

    def test_the_tint(self):
        liquid = rules.parse({'glass': 'liquid'})
        self.assertEqual(rules.tint_alpha(liquid, None), liquid.tint)
        self.assertEqual(rules.tint_alpha(liquid, 1.0), liquid.tint)    # opaque: the kind's
        self.assertEqual(rules.tint_alpha(liquid, 0.4), 0.4)            # its own alpha
        self.assertEqual(rules.tint_alpha(liquid, 0.1, fallback=True), rules.FALLBACK_TINT)

    def test_bezel_never_wider_than_the_box(self):
        liquid = rules.parse({'glass': 'liquid'})
        self.assertEqual(rules.bezel_width(liquid, 4, 20, 20), 9.0)
        self.assertEqual(rules.bezel_width(rules.parse({'glass': 'frosted'}), 20, 200, 80), 0.0)


class Motion(unittest.TestCase):

    def test_a_small_glass_grows_more(self):
        self.assertAlmostEqual(rules.press_scale(64, 64), rules.PRESS_GROW_MAX)
        wide = rules.press_scale(371, 92)
        self.assertGreater(wide, 1.0)
        self.assertLess(wide, rules.press_scale(120, 60))

    def test_the_spring_settles_with_a_little_overshoot(self):
        constants = rules.spring_constants()
        x, v, peak, t = 0.0, 0.0, 0.0, 0.0
        while not (t > 0.05 and rules.at_rest(x, v, 1.0)):
            x, v = rules.spring_step(x, v, 1.0, 1 / 60.0, constants)
            peak, t = max(peak, x), t + 1 / 60.0
            self.assertLess(t, 2.0)
        self.assertGreater(peak, 1.0)
        self.assertLess(peak, 1.08)
        self.assertLess(t, 0.8)

    def test_a_slow_frame_moves_it_as_far_as_two_quick_ones(self):
        constants = rules.spring_constants()
        one = rules.spring_step(0.0, 0.0, 1.0, 0.032, constants)
        two = rules.spring_step(*rules.spring_step(0.0, 0.0, 1.0, 0.016, constants),
                                target=1.0, seconds=0.016, constants=constants)
        self.assertAlmostEqual(one[0], two[0], places=6)

    def test_motion_off_jumps(self):
        self.assertIsNone(rules.spring_constants('none'))
        self.assertEqual(rules.spring_step(0.2, 3.0, 1.0, 0.016, None), (1.0, 0.0))
        self.assertEqual(rules.appear_ms('none'), 0)
        self.assertEqual(rules.appear_amount(10, 0), 1.0)

    def test_coming_in(self):
        total = rules.appear_ms()
        self.assertGreater(total, 0)
        self.assertEqual(rules.appear_amount(0, total), 0.0)
        self.assertEqual(rules.appear_amount(total, total), 1.0)
        self.assertGreater(rules.appear_amount(total / 4.0, total), 0.25)

    def test_the_drop_stretches_as_it_moves_and_swells_when_held(self):
        self.assertEqual(rules.drop_size(64, 32, 0, 2400, 0), (64, 32))
        width, height = rules.drop_size(64, 32, 2400, 2400, 0)
        self.assertAlmostEqual(width, 64 * (1 + rules.DROP_STRETCH))
        self.assertAlmostEqual(height, 32 * (1 - rules.DROP_SQUASH))
        width, height = rules.drop_size(64, 32, 0, 2400, 1)
        self.assertAlmostEqual(width, 64 * rules.DROP_LIFT)
        self.assertEqual(rules.glow_alpha(2), rules.GLOW_ALPHA)


class Stylesheet(unittest.TestCase):

    def test_known(self):
        self.assertIn('glass', style_parser.KNOWN_PROPERTIES)
        self.assertIn('backdrop-filter', style_parser.KNOWN_PROPERTIES)
        found = style_parser.unknown_properties(
            {'pane': {'glass': 'liquid', 'backdrop-filter': 'blur(4px)'}})
        self.assertEqual(found, [])

    def test_a_value_that_is_not_glass_is_said(self):
        problems = style_parser.glass_value_problems(
            {'pane': {'glass': 'shiny'}, 'bar': {'backdrop-filter': 'brightness(2)'},
             'ok': {'glass': 'clear', 'backdrop-filter': 'none'}})
        self.assertEqual(problems, [('pane', 'glass', 'shiny'),
                                    ('bar', 'backdrop-filter', 'brightness(2)')])

    def test_other_spellings_point_here(self):
        self.assertEqual(style_parser._PROPERTY_HINTS['-webkit-backdrop-filter'],
                         'backdrop-filter')
        self.assertEqual(style_parser._PROPERTY_HINTS['liquid-glass'], 'glass')


class OnThePhone(unittest.TestCase):

    def test_a_glass_card(self):
        files = _build(_CARD_APP, '#pane { glass: liquid; border-radius: 24px; }')
        self.assertIn('java/ApkpyGlass.java', files)
        self.assertIn('ApkpyGlass.on(card1, 24f, 8f, 1.6f, 12f, 18f, 0.3f, 0.6f, 0.1f, ',
                      _java(files))

    def test_a_glass_box_keeps_its_own_alpha(self):
        files = _build(_BOX_APP, '#pane { glass: frosted; border-radius: 12px;'
                                 ' background-color: rgba(0, 0, 0, 0.4); }')
        line = next(l for l in _java(files).splitlines() if 'ApkpyGlass.on(' in l)
        self.assertIn('findViewById(R.id.cnt1), 12f, 18f, 1.3f, 0f, 0f, 0f', line)
        self.assertIn('android.graphics.Color.parseColor("#66000000"), 0.4f, 0.85f', line)

    def test_a_border_is_drawn_by_the_glass(self):
        files = _build(_BOX_APP, '#pane { glass: clear; border-color: #FFFFFF;'
                                 ' border-width: 2px; }')
        line = next(l for l in _java(files).splitlines() if 'ApkpyGlass.on(' in l)
        self.assertTrue(line.rstrip().endswith('android.graphics.Color.parseColor("#FFFFFF"), 2f, 0);'),
                        line)

    def test_without_it_nothing_ships(self):
        files = _build(_CARD_APP, '#pane { border-radius: 24px; }')
        self.assertNotIn('java/ApkpyGlass.java', files)
        self.assertNotIn('ApkpyGlass', _java(files))

    def test_a_glass_bar_floats_over_the_content(self):
        self.assertTrue(nav_look({'bottom_nav': {'glass': 'liquid'}})['floating'])
        files = _build(_NAV_APP, 'bottom_nav { glass: liquid; border-radius: 32px; margin: 16px; }')
        self.assertIn('java/ApkpyGlass.java', files)
        self.assertIn('ApkpyGlass.on(bottomNav, 32f, ', _java(files))
        home = next(v for k, v in files.items() if k.startswith('res/layout/') and 'home' in k)
        self.assertIn('android:clipToPadding="false"', home)

    def test_a_glass_card_casts_no_shadow(self):
        # Seen on a phone: the card's default 3dp, left in the XML, opened the
        # screen root's clipping, and what scrolled went on under the status bar.
        files = _build(_CARD_APP, '#pane { glass: liquid; border-radius: 24px; }')
        home = next(v for k, v in files.items() if k.startswith('res/layout/') and 'home' in k)
        self.assertIn('app:cardElevation="0dp"', home)
        self.assertNotIn('android:clipChildren="false"', home)
        plain = _build(_CARD_APP, '#pane { border-radius: 24px; }')
        home = next(v for k, v in plain.items() if k.startswith('res/layout/') and 'home' in k)
        self.assertIn('app:cardElevation="3dp"', home)

    def test_what_scrolls_stays_below_the_status_bar(self):
        # A floating bar opens the scroll's padding; a shadow opened the root.
        # Together nothing held the scroll in at the top. Any floating bar,
        # glass or not.
        app = _NAV_APP.replace('label("Hi", screen=home)\n',
                               'box = card(id="pane", screen=home)\n'
                               'label("Hi", parent=box)\n')
        files = _build(app, 'bottom_nav { border-radius: 32px; margin: 16px; }')
        home = next(v for k, v in files.items() if k.startswith('res/layout/') and 'home' in k)
        self.assertIn('app:cardElevation="3dp"', home)
        root = home[home.index('<RelativeLayout'):]
        root = root[:root.index('>')]
        self.assertIn('fitsSystemWindows="true"', root)
        self.assertIn('android:clipToPadding="false"', root)
        self.assertNotIn('clipChildren', root)

    def test_the_java_carries_the_motion(self):
        source = phone_glass.java_source('dev.x')
        k, c = rules.spring_constants()
        self.assertIn('SPRING_K = %rf, SPRING_C = %rf;' % (round(k, 6), round(c, 6)), source)
        self.assertIn('APPEAR_MS = %dL;' % rules.appear_ms(), source)
        self.assertIn('new PathInterpolator(0.05f, 0.7f, 0.1f, 1.0f)', source)
        self.assertIn('Settings.Global.ANIMATOR_DURATION_SCALE', source)
        self.assertNotIn('__', source.replace('__init__', ''))
        quiet = phone_glass.java_source('dev.x', 'none')
        self.assertIn('SPRING_K = 0.0f, SPRING_C = 0.0f;', quiet)
        self.assertIn('APPEAR_MS = 0L;', quiet)

    def test_the_theme_sets_the_glass_motion(self):
        files = _build(_CARD_APP + 'run(start_screen=home, theme=Theme(motion="none"))\n',
                       '#pane { glass: liquid; }')
        self.assertIn('SPRING_K = 0.0f', files['java/ApkpyGlass.java'])

    def test_how_a_glass_answers_a_finger(self):
        for press, mode in (('', 0), ('press: scale;', 1), ('press: none;', 2)):
            files = _build(_BOX_APP, '#pane { glass: clear; %s }' % press)
            line = next(l for l in _java(files).splitlines() if 'ApkpyGlass.on(' in l)
            self.assertTrue(line.rstrip().endswith(', %d);' % mode), (press, line))

    def test_a_clear_button_leaves_the_press_to_the_glass(self):
        source = phone_glass.java_source('dev.x')
        self.assertIn('quietClear((ViewGroup) view);', source)
        self.assertIn('if (one != android.R.attr.state_pressed) without[at++] = one;', source)

    def test_the_bars_chosen_tab_is_a_drop(self):
        css = 'bottom_nav { glass: liquid; border-radius: 32px; margin: 16px; }'
        files = _build(_NAV_APP, css)
        java = _java(files)
        # One bar for the tabs: the drop starts on the first tab shown and
        # slides to each tab after.
        self.assertIn('ApkpyGlass.bar(bottomNav, first, ', java)
        self.assertIn('ApkpyGlass.barTo(apkpyBar, index', java)
        # A bar per screen when each keeps an Activity (beside a drawer).
        own = _java(_build(_NAV_APP + 'drawer([home, other], labels=["A", "B"])\n', css))
        self.assertIn('ApkpyGlass.bar(bottomNav, 0, ', own)
        self.assertIn('ApkpyGlass.bar(bottomNav, 1, ', own)
        self.assertIn('setItemActiveIndicatorColor', files['java/ApkpyGlass.java'])
        # Dragged along the bar, a tab does not pop up its name.
        self.assertIn('menu.getChildAt(index).cancelLongPress();', files['java/ApkpyGlass.java'])

    def test_the_java_carries_the_rules_numbers(self):
        source = phone_glass.java_source('com.apkpy.app')
        expected = [
            'package com.apkpy.app;',
            'RIM_AT = {0.0f, 0.4f, 0.6f, 1.0f}',
            'RIM_LIGHT = {1.0f, 0.12f, 0.12f, 0.5f}',
            'RIM_DP = %rf' % float(rules.RIM_WIDTH),
            # The shader bends with glass_rules.bend, the blur is Android's
            # radius for the rules' sigma, the margin is Glass.margin.
            '1.0 - sqrt(max(0.0, 1.0 - t * t))',
            '(sigma - 0.5f) / 0.57735f',
            'Math.ceil(depth + 2f * sigma) + 1',
            # The edge is bent before the blur: after it, the shader saw
            # coordinates shifted by the blur's growth (seen on a phone).
            'RenderEffect.createBlurEffect(blur, blur, made, Shader.TileMode.CLAMP)',
            # Drawn into another glass's backdrop, a glass replays what it
            # recorded: its fallback stayed on screen as an opaque card.
            ': ((Backdrop) backdrop).replay(canvas, b);',
        ]
        missing = [text for text in expected if text not in source]
        self.assertEqual(missing, [])
        self.assertFalse('__' in source, 'a placeholder was left in the Java')


class InThePreviewer(unittest.TestCase):

    def test_render_cuts_the_shape_and_bends_the_edge(self):
        from PIL import Image, ImageDraw
        from apkpy_lib.features import glass
        liquid = rules.parse({'glass': 'liquid'})
        margin = liquid.margin()
        w, h = 160, 60
        behind = Image.new('RGB', (w + 2 * margin, h + 2 * margin), (20, 40, 200))
        # A yellow band just above the box: the bent top edge brings it in.
        ImageDraw.Draw(behind).rectangle((0, 0, w + 2 * margin, margin - 2), fill=(255, 220, 0))
        picture = glass.render(behind, w, h, liquid, 30, (255, 255, 255, 0.0))
        self.assertEqual(picture.size, (w, h))
        self.assertEqual(picture.getpixel((0, 0))[3], 0)          # the corner is cut
        self.assertEqual(picture.getpixel((w // 2, h // 2))[3], 255)
        edge = picture.getpixel((w // 2, 2))
        middle = picture.getpixel((w // 2, h // 2))
        self.assertGreater(edge[0], middle[0] + 40)               # yellow in the edge

    def test_with_nothing_behind_the_tint_is_strong(self):
        from PIL import Image
        from apkpy_lib.features import glass
        liquid = rules.parse({'glass': 'liquid'})
        m = liquid.margin()
        behind = Image.new('RGB', (40 + 2 * m, 40 + 2 * m), (0, 0, 0))
        picture = glass.render(behind, 40, 40, liquid, 0, (255, 255, 255, liquid.tint),
                               fallback=True)
        self.assertGreater(picture.getpixel((20, 30))[0], 200)

    def test_the_tint_follows_the_stylesheet(self):
        from apkpy_lib.features import glass
        liquid = rules.parse({'glass': 'liquid'})
        self.assertEqual(glass.tint_of({'background-color': '#66000000'}, {}, liquid),
                         (0, 0, 0, 0.4))
        self.assertEqual(glass.tint_of({}, {'surface': '#FFFFFF'}, liquid),
                         (255, 255, 255, liquid.tint))
        self.assertEqual(glass.tint_of({'background-color': 'transparent'}, {}, liquid)[3], 0.0)

    def test_a_glass_card_is_drawn(self):
        with Previewed(_CARD_APP, '#pane { glass: liquid; border-radius: 24px; }') as p:
            surfaces = []
            pending = [p.app.root]
            while pending:
                widget = pending.pop()
                pending.extend(widget.winfo_children())
                if widget.__dict__.get('_apkpy_glass') is not None:
                    surfaces.append(widget._apkpy_glass)
            self.assertEqual(len(surfaces), 1)
            self.assertTrue(p.until(lambda: surfaces[0].picture is not None))
            self.assertIsNotNone(surfaces[0].picture_at())
            self.assertTrue(surfaces[0].canvas.find_withtag('glass_shape'))


def _surfaces(root):
    from apkpy_lib.features import glass
    found, pending = [], [root]
    while pending:
        widget = pending.pop(0)
        pending.extend(widget.winfo_children())
        surface = widget.__dict__.get('_apkpy_glass')
        if isinstance(surface, glass.Surface) and surface.canvas is widget:
            found.append(surface)
    return found


def _press(widget, kind, x, y):
    widget.event_generate(kind, x=x, y=y, rootx=widget.winfo_rootx() + x,
                          rooty=widget.winfo_rooty() + y)


class MotionInThePreviewer(unittest.TestCase):

    def test_a_held_glass_lights_where_it_is_held(self):
        app = ('home = Screen(id="home")\n'
               'box = card(id="pane", screen=home, on_click=lambda: None)\n'
               'label("Hi", parent=box)\n')
        with Previewed(app, '#pane { glass: liquid; border-radius: 24px; padding: 30px; }') as p:
            surface = _surfaces(p.app.root)[0]
            self.assertTrue(p.until(lambda: surface.picture is not None))
            _press(surface.content, '<ButtonPress-1>', 20, 12)
            self.assertTrue(p.until(lambda: surface.press > 0.99))
            x, y = surface.glow_at
            self.assertLess(abs(x - (surface.content.winfo_rootx() + 20
                                     - surface.canvas.winfo_rootx() - surface.box[0])), 1.5)
            _press(surface.content, '<ButtonRelease-1>', 20, 12)
            self.assertTrue(p.until(lambda: surface.press == 0.0 and surface._track is None))

    def test_a_glass_without_a_tap_stays_dark(self):
        with Previewed(_CARD_APP, '#pane { glass: liquid; border-radius: 24px; }') as p:
            surface = _surfaces(p.app.root)[0]
            self.assertTrue(p.until(lambda: surface.picture is not None))
            _press(surface.content, '<ButtonPress-1>', 5, 5)
            p.settle(0.2)
            self.assertEqual(surface.press, 0.0)
            _press(surface.content, '<ButtonRelease-1>', 5, 5)

    def test_press_none_stays_dark(self):
        app = ('home = Screen(id="home")\n'
               'box = card(id="pane", screen=home, on_click=lambda: None)\n'
               'label("Hi", parent=box)\n')
        with Previewed(app, '#pane { glass: liquid; press: none; }') as p:
            surface = _surfaces(p.app.root)[0]
            self.assertEqual(surface.press_mode, 2)
            _press(surface.content, '<ButtonPress-1>', 5, 5)
            p.settle(0.2)
            self.assertEqual(surface.press, 0.0)
            _press(surface.content, '<ButtonRelease-1>', 5, 5)

    def test_a_clear_button_in_it_leaves_the_press_to_the_glass(self):
        app = ('home = Screen(id="home")\n'
               'box = container(id="pane", screen=home)\n'
               'button("+", id="go", parent=box, command=lambda: None)\n')
        css = ('#pane { glass: liquid; border-radius: 32px; width: 64px; height: 64px; }\n'
               '#go { background-color: transparent; }')
        with Previewed(app, css) as p:
            surface = _surfaces(p.app.root)[0]
            self.assertTrue(p.until(lambda: surface.picture is not None))
            pending, button = [surface.content], None
            while pending:
                widget = pending.pop(0)
                pending.extend(widget.winfo_children())
                if isinstance(widget, tk.Canvas) and widget.find_withtag('body'):
                    button = widget
            self.assertIsNotNone(button)
            before = button.itemcget('body', 'fill')
            _press(button, '<ButtonPress-1>', 10, 10)
            self.assertTrue(p.until(lambda: surface.press > 0.5))
            p.settle(0.2)
            self.assertEqual(button.itemcget('body', 'fill'), before)
            _press(button, '<ButtonRelease-1>', 10, 10)

    def test_shown_again_it_comes_in(self):
        with Previewed(_CARD_APP, '#pane { glass: frosted; border-radius: 24px; }') as p:
            surface = _surfaces(p.app.root)[0]
            self.assertTrue(p.until(lambda: surface.picture is not None))
            box = p.ns['box']
            box.hide()
            p.settle(0.4)
            box.show()
            self.assertLess(surface.appear, 0.5)
            self.assertTrue(p.until(lambda: surface.appear == 1.0))

    def test_the_bars_drop_sits_on_its_tab_and_moves_to_the_next(self):
        from apkpy_lib.features import glass
        css = 'bottom_nav { glass: liquid; border-radius: 32px; margin: 16px; }'
        with Previewed(_NAV_APP, css) as p:
            def bar():
                return next(s for s in _surfaces(p.app.root) if s.drop is not None)

            def centre(drop, i):
                box = drop.boxes()[i]
                return (box[0] + box[2]) / 2.0

            self.assertTrue(p.until(lambda: bar().drop.x is not None))
            first = bar().drop
            self.assertLess(abs(first.x - centre(first, 0)), 0.5)
            # No pill of its own under the drop.
            self.assertFalse(first.items[0].find_all()[:1] and
                             first.items[0].type(first.items[0].find_all()[0]) == 'polygon')
            item = first.items[1]
            _press(item, '<ButtonPress-1>', 32, 16)
            self.assertTrue(p.until(lambda: first.lift > 0.5))
            _press(item, '<ButtonRelease-1>', 32, 16)
            self.assertTrue(p.until(lambda: p.app._active_screen is p.ns['other']))
            self.assertTrue(p.until(lambda: bar().drop is not first and bar().drop.x is not None))
            self.assertTrue(p.until(lambda: abs(bar().drop.x - centre(bar().drop, 1)) < 0.5
                                    and bar()._track is None))
            self.assertIsNotNone(glass._BAR['x'])

    def test_the_bars_words_keep_their_picture_while_the_drop_moves(self):
        import time
        css = 'bottom_nav { glass: liquid; border-radius: 32px; margin: 16px; }'
        with Previewed(_NAV_APP, css) as p:
            bar = next(s for s in _surfaces(p.app.root) if s.drop is not None)

            def words():
                found, pending = [], [bar.content]
                while pending:
                    widget = pending.pop(0)
                    pending.extend(widget.winfo_children())
                    state = widget.__dict__.get('_apkpy_under_state') or {}
                    if isinstance(widget, tk.Label) and state.get('painted'):
                        found.append(widget)
                return found

            self.assertTrue(p.until(lambda: len(words()) == 2))
            p.settle(1.0)
            labels = words()

            def bare_spells(seconds):
                spells, was, end = 0, False, time.time() + seconds
                while time.time() < end:
                    p.app.root.update()
                    now = any(not str(label.cget('image')) for label in labels)
                    spells += now and not was
                    was = now
                return spells

            _press(bar.drop.items[1], '<ButtonPress-1>', 32, 16)
            self.assertEqual(bare_spells(0.2), 0)
            self.assertGreater(bar.drop.lift, 0.3)
            # The picture is asked for again mid-way (a scroll ending): the
            # words are measured once, not once a frame.
            from apkpy_lib.features import gradient_under
            gradient_under.schedule(bar.canvas)
            self.assertLessEqual(bare_spells(0.3), 1)
            self.assertTrue(all(str(label.cget('image')) for label in labels))
            bar.drop.held = None
            bar.drop.lift_target = 0.0

    def test_with_motion_off_it_jumps(self):
        from apkpy_lib.features import glass
        app = ('home = Screen(id="home")\n'
               'box = card(id="pane", screen=home, on_click=lambda: None)\n'
               'label("Hi", parent=box)\n')
        with Previewed(app, '#pane { glass: liquid; }') as p:
            surface = _surfaces(p.app.root)[0]
            self.assertTrue(p.until(lambda: surface.picture is not None))
            old = glass._preset
            glass._preset = lambda: 'none'
            try:
                _press(surface.content, '<ButtonPress-1>', 5, 5)
                p.settle(0.05)
                self.assertEqual(surface.press, 1.0)
                _press(surface.content, '<ButtonRelease-1>', 5, 5)
                surface.come_in(0)
                p.settle(0.05)
                self.assertEqual(surface.appear, 1.0)
            finally:
                glass._preset = old


if __name__ == '__main__':
    unittest.main()
