# -*- coding: utf-8 -*-
"""Theme(seed=, scheme=) and Material's colour roles.

color_scheme_vectors.json holds what the library inside
com.google.android.material answers for 8 seeds in the 6 styles, light and
dark. While the port was written it was compared on 176,400 colours.
"""

import json
import os
import unittest

from apkpy_lib import Theme, color_scheme as cs, theme_roles as roles
from apkpy_lib.core.compiler import translate_python_to_android
from apkpy_lib.diagnostics import ApkpyError

HERE = os.path.dirname(os.path.abspath(__file__))


class TheLibrarysAnswers(unittest.TestCase):

    def test_every_role_of_every_style(self):
        with open(os.path.join(HERE, "color_scheme_vectors.json"), encoding="utf-8") as handle:
            vectors = json.load(handle)
        self.assertEqual(tuple(vectors["roles"]), cs.ROLES)
        self.assertEqual(len(vectors["schemes"]), 8 * 6 * 2)
        for key, packed in vectors["schemes"].items():
            seed, style, dark = key.split()
            made = cs.scheme("#" + seed, style, dark == "1")
            for index, role in enumerate(cs.ROLES):
                self.assertEqual(made[role], "#" + packed[index * 6:index * 6 + 6], (key, role))

    def test_short_colours_and_no_hash(self):
        self.assertEqual(cs.scheme("#abc"), cs.scheme("AABBCC"))

    def test_what_is_not_a_colour(self):
        for bad in ("blue", "#12", "#GGGGGG", ""):
            with self.assertRaises(ValueError):
                cs.seed_int(bad)

    def test_a_grey_seed_has_no_complement_and_still_works(self):
        self.assertEqual(cs.scheme("#808080", "fidelity")["primary"][0], "#")


class TheTheme(unittest.TestCase):

    def test_a_theme_with_no_seed_keeps_its_colours(self):
        tokens = Theme().tokens
        self.assertEqual(tokens["primary"], "#6750A4")
        self.assertEqual(tokens["surface"], "#F7F2FA")
        self.assertEqual(tokens["text"], "#1D1B20")

    def test_the_seed_gives_the_palette(self):
        made = cs.scheme("#3B6CF6")
        tokens = Theme(seed="#3B6CF6").tokens
        self.assertEqual(tokens["primary"], made["primary"])
        self.assertEqual(tokens["background"], made["background"])
        self.assertEqual(tokens["surface"], made["surface_container_low"])
        self.assertEqual(tokens["text"], made["on_surface"])
        self.assertEqual(tokens["border"], made["outline"])
        self.assertEqual(tokens["primary_container"], made["primary_container"])

    def test_dark_comes_from_the_same_seed(self):
        made = cs.scheme("#3B6CF6", "vibrant", dark=True)
        tokens = Theme(mode="dark", seed="#3B6CF6", scheme="vibrant").tokens
        self.assertEqual(tokens["primary"], made["primary"])
        self.assertEqual(tokens["surface"], made["surface_container"])

    def test_the_other_mode_keeps_seed_and_scheme(self):
        other = Theme(seed="#3B6CF6", scheme="expressive").counterpart()
        self.assertEqual((other.mode, other.seed, other.scheme), ("dark", "#3B6CF6", "expressive"))
        self.assertEqual(other.tokens["primary"], cs.scheme("#3B6CF6", "expressive", True)["primary"])

    def test_a_colour_you_name_beats_the_seed(self):
        tokens = Theme(seed="#3B6CF6", primary="#FF0000", surface="#101010").tokens
        self.assertEqual(tokens["primary"], "#FF0000")
        self.assertEqual(tokens["surface"], "#101010")

    def test_roles_go_with_the_primary_when_there_is_no_seed(self):
        tokens = Theme(primary="#C96442").tokens
        self.assertEqual(tokens["primary_container"], cs.scheme("#C96442")["primary_container"])

    def test_a_family_you_chose_gets_its_own_containers(self):
        tokens = Theme(primary="#3B6CF6", secondary="#2E7D5B").tokens
        self.assertEqual(tokens["secondary_container"], cs.scheme("#2E7D5B")["primary_container"])
        self.assertEqual(tokens["on_secondary"], "#FFFFFF")

    def test_a_role_can_be_named(self):
        tokens = Theme(tertiary="#123456", primary_container="#ABCDEF").tokens
        self.assertEqual(tokens["tertiary"], "#123456")
        self.assertEqual(tokens["primary_container"], "#ABCDEF")

    def test_a_tertiary_you_chose_stays_in_the_other_mode(self):
        self.assertEqual(Theme(tertiary="#123456").counterpart().tokens["tertiary"], "#123456")

    def test_a_tone_you_chose_stays_in_its_mode(self):
        other = Theme(primary_container="#ABCDEF").counterpart().tokens
        self.assertNotEqual(other["primary_container"], "#ABCDEF")

    def test_materials_names_for_colours_a_theme_has(self):
        theme = Theme(outline="#112233", on_surface="#223344")
        self.assertEqual(theme.tokens["border"], "#112233")
        self.assertEqual(theme.tokens["text"], "#223344")
        self.assertEqual(theme.tokens["outline"], "#112233")
        self.assertEqual(theme.tokens["outline"].token, "border")

    def test_surfaces_you_chose_shape_the_ladder(self):
        tokens = Theme(background="#101012", surface="#1C1C20", mode="dark").tokens
        self.assertEqual(tokens["surface_container"], "#1C1C20")
        self.assertNotEqual(tokens["surface_container_highest"], cs.scheme("#D0BCFF", dark=True)
                            ["surface_container_highest"])

    def test_what_it_refuses(self):
        for args in ({"seed": "blue"}, {"seed": "#12"}, {"scheme": "rainbow"}):
            with self.assertRaises(ApkpyError) as caught:
                Theme(**args)
            self.assertEqual(caught.exception.code, roles.CODE)

    def test_a_name_that_is_no_role_is_still_a_mistake(self):
        with self.assertRaises(TypeError):
            Theme(primry="#FF0000")

    def test_every_role_is_a_token_css_can_use(self):
        tokens = Theme().tokens
        for role in cs.ROLES:
            if role not in ("on_background", ):
                self.assertIn(role, tokens)


class TheBuild(unittest.TestCase):

    def test_a_bad_seed_stops_the_build(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'run(start_screen=home, theme=Theme(seed="blue"))\n')
        self.assertIn(roles.CODE, files.get("error.txt", ""))

    def test_a_role_token_reaches_the_layout(self):
        files = translate_python_to_android(
            'from apkpy_lib import *\nhome = Screen(id="home")\n'
            'box = container(id="box", screen=home)\n'
            'run(start_screen=home, theme=Theme(seed="#3B6CF6"))\n'
            'style = """\nbox { background-color: var(--primary-container); height: 40px; }\n"""\n')
        self.assertNotIn("error.txt", files)
        self.assertIn("@color/apkpy_primary_container", files["res/drawable/box_shape.xml"])
        self.assertIn('name="apkpy_primary_container">%s<' % cs.scheme("#3B6CF6")["primary_container"],
                      files["res/values/apkpy_theme.xml"])
        self.assertIn('name="apkpy_primary_container">%s<'
                      % cs.scheme("#3B6CF6", dark=True)["primary_container"],
                      files["res/values-night/apkpy_theme.xml"])


if __name__ == "__main__":
    unittest.main()
