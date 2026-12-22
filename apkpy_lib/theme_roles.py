"""Material 3's colour roles for a Theme.

    Theme(seed="#3B6CF6")                       everything from one colour
    Theme(seed="#3B6CF6", scheme="vibrant")     the same colour, another style
    Theme(primary="#C96442")                    your colours, and roles to match
    Theme(dynamic=True)                         the phone's wallpaper, on Android 12+

The first names a Theme ever had (primary, surface, text, border...) stay what
they are. The rest of Material's roles come from the seed, or from the primary
when there is none, so `var(--primary-container)` always goes with the app.
"""

from . import color_scheme as cs

CODE = "U2056"
DOCS = "https://repo-apkpy.pages.dev/themes-styling/"

#: Roles beyond the palette every Theme always had.
EXTRA_ROLES = (
    "on_secondary", "tertiary", "on_tertiary", "on_error",
    "primary_container", "on_primary_container",
    "secondary_container", "on_secondary_container",
    "tertiary_container", "on_tertiary_container",
    "error_container", "on_error_container",
    "surface_dim", "surface_bright", "surface_container_lowest", "surface_container_low",
    "surface_container", "surface_container_high", "surface_container_highest",
    "surface_variant", "inverse_surface", "inverse_on_surface", "inverse_primary",
    "scrim", "shadow",
    "primary_fixed", "primary_fixed_dim", "on_primary_fixed", "on_primary_fixed_variant",
    "secondary_fixed", "secondary_fixed_dim", "on_secondary_fixed", "on_secondary_fixed_variant",
    "tertiary_fixed", "tertiary_fixed_dim", "on_tertiary_fixed", "on_tertiary_fixed_variant",
)

#: Material's name for a colour the Theme already has.
ALIASES = {
    "on_surface": "text", "on_background": "text", "on_surface_variant": "text_secondary",
    "outline": "border", "outline_variant": "border_subtle",
}
TOKEN_ALIASES = dict(ALIASES, surface_tint="primary")


#: What the Material 3 theme calls each role, for res/values/themes.xml.
THEME_ATTRS = (
    ("colorPrimaryContainer", "primary_container"),
    ("colorOnPrimaryContainer", "on_primary_container"),
    ("colorPrimaryInverse", "inverse_primary"),
    ("colorPrimaryFixed", "primary_fixed"),
    ("colorPrimaryFixedDim", "primary_fixed_dim"),
    ("colorOnPrimaryFixed", "on_primary_fixed"),
    ("colorOnPrimaryFixedVariant", "on_primary_fixed_variant"),
    ("colorSecondaryContainer", "secondary_container"),
    ("colorOnSecondaryContainer", "on_secondary_container"),
    ("colorSecondaryFixed", "secondary_fixed"),
    ("colorSecondaryFixedDim", "secondary_fixed_dim"),
    ("colorOnSecondaryFixed", "on_secondary_fixed"),
    ("colorOnSecondaryFixedVariant", "on_secondary_fixed_variant"),
    ("colorTertiary", "tertiary"),
    ("colorOnTertiary", "on_tertiary"),
    ("colorTertiaryContainer", "tertiary_container"),
    ("colorOnTertiaryContainer", "on_tertiary_container"),
    ("colorTertiaryFixed", "tertiary_fixed"),
    ("colorTertiaryFixedDim", "tertiary_fixed_dim"),
    ("colorOnTertiaryFixed", "on_tertiary_fixed"),
    ("colorOnTertiaryFixedVariant", "on_tertiary_fixed_variant"),
    ("colorOnError", "on_error"),
    ("colorErrorContainer", "error_container"),
    ("colorOnErrorContainer", "on_error_container"),
    ("colorOutline", "border"),
    ("colorOutlineVariant", "border_subtle"),
    ("colorOnBackground", "text"),
    ("colorSurfaceVariant", "surface_variant"),
    ("colorOnSurfaceVariant", "text_secondary"),
    ("colorSurfaceInverse", "inverse_surface"),
    ("colorOnSurfaceInverse", "inverse_on_surface"),
    ("colorSurfaceBright", "surface_bright"),
    ("colorSurfaceDim", "surface_dim"),
    ("colorSurfaceContainerLowest", "surface_container_lowest"),
    ("colorSurfaceContainerLow", "surface_container_low"),
    ("colorSurfaceContainer", "surface_container"),
    ("colorSurfaceContainerHigh", "surface_container_high"),
    ("colorSurfaceContainerHighest", "surface_container_highest"),
)


#: Roles Material follows the wallpaper for, under the same name in both modes.
_DYNAMIC_NAMED = (
    "primary", "secondary", "background", "on_primary", "on_secondary",
    "tertiary", "on_tertiary",
    "primary_container", "on_primary_container",
    "secondary_container", "on_secondary_container",
    "tertiary_container", "on_tertiary_container",
    "surface_dim", "surface_bright", "surface_container_lowest", "surface_container_low",
    "surface_container", "surface_container_high", "surface_container_highest",
    "surface_variant", "inverse_surface", "inverse_on_surface", "inverse_primary",
)
#: The fixed roles are the same by day and by night, so Material names no mode.
_DYNAMIC_FIXED = tuple(
    name for name in EXTRA_ROLES if "_fixed" in name
)
#: The Theme's first names for a Material role.
_DYNAMIC_OURS = {
    "text": "on_surface", "text_secondary": "on_surface_variant",
    "border": "outline", "border_subtle": "outline_variant",
    "nav_indicator": "secondary_container",
}
#: Wallpaper colours the Previewer can try on (Ctrl+Shift+W).
WALLPAPERS = ("#6750A4", "#2E7D32", "#C2185B", "#0277BD", "#EF6C00")


def dynamic_table(dark):
    """Each colour and the Material resource that follows the wallpaper.

    Material's own resources, so Android 12 and 13 read its tonal palettes and
    Android 14+ the system's roles. The error colours are left out: Android
    only has them from 14, and an app's red should not depend on the version.
    """
    mode = "dark" if dark else "light"
    table = {name: "m3_sys_color_dynamic_%s_%s" % (mode, name) for name in _DYNAMIC_NAMED}
    table.update({ours: "m3_sys_color_dynamic_%s_%s" % (mode, role)
                  for ours, role in _DYNAMIC_OURS.items()})
    table.update({name: "m3_sys_color_dynamic_" + name for name in _DYNAMIC_FIXED})
    if dark:
        surface, low, high = "surface_container", "surface_container_low", "surface_container_high"
    else:
        surface, low, high = "surface_container_low", "surface_container_lowest", "surface_container_high"
    for ours, role in (("surface", surface), ("surface_low", low), ("surface_high", high)):
        table[ours] = "m3_sys_color_dynamic_%s_%s" % (mode, role)
    return table


def next_wallpaper(current):
    """The colour after ``current``, for the Previewer's shortcut."""
    current = str(current or "").upper()
    if current in WALLPAPERS:
        return WALLPAPERS[(WALLPAPERS.index(current) + 1) % len(WALLPAPERS)]
    return WALLPAPERS[0]


#: Theme(shape=): how round the whole app is, against Material's own scale.
SHAPES = {"sharp": 0.0, "soft": 0.5, "standard": 1.0, "round": 1.5}
_RADII = (("radius-none", 0), ("radius-xs", 4), ("radius-sm", 8), ("radius-md", 12),
          ("radius-lg", 16), ("radius-xl", 28))
RADIUS_TOKENS = tuple(name for name, _px in _RADII) + ("radius-full",)

#: elevation: 0..5, Material's levels: the shadow in dp, and the surface that
#: stands for that height, so it follows night mode and the wallpaper.
ELEVATION_DP = (0, 1, 3, 6, 8, 12)
ELEVATION_SURFACES = (None, "surface_container_low", "surface_container",
                      "surface_container_high", "surface_container_highest",
                      "surface_container_highest")


def check_shape(name):
    if name not in SHAPES:
        from .diagnostics import ApkpyError
        raise ApkpyError(
            "shape=%r is not a shape." % (name,),
            code=CODE,
            title="A Theme shape ApkPy does not have",
            cause="shape= says how round the whole app is, and is one of: "
                  + ", ".join(SHAPES) + ".",
            expected='Theme(shape="round")',
            received="shape=%r" % (name,),
            suggestions=['Theme(shape="soft")', 'Theme(shape="sharp")'],
            docs=DOCS,
        )
    return name


def check_icons(value):
    """``Theme(icons=)``: a Material Symbols set, or None for ApkPy's own."""
    from . import material_symbols
    try:
        return material_symbols.check_set(value)
    except ValueError:
        from .diagnostics import ApkpyError
        raise ApkpyError(
            "icons=%r is not a set of icons." % (value,),
            code=CODE,
            title="A Theme icon set ApkPy does not have",
            cause="icons= says which Material Symbols every icon is drawn from: "
                  + ", ".join(material_symbols.SETS) + ", or "
                  + material_symbols.CLASSIC + " for ApkPy's own.",
            expected='Theme(icons="rounded")',
            received="icons=%r" % (value,),
            suggestions=['Theme(icons="rounded")', 'Theme(icons="outlined-filled")'],
            docs=DOCS,
        )


def radius_tokens(shape):
    """{"radius-md": "12px", ...} for this shape."""
    factor = SHAPES[shape]
    out = {name: "%dpx" % int(round(px * factor)) for name, px in _RADII}
    out["radius-full"] = "0px" if factor == 0 else "999px"
    return out


def shaped_radius(base, shape):
    """The Theme's own corner, for a shape and no radius= of the author's."""
    return int(round(base * SHAPES[shape]))


def elevation_level(value, selector):
    """The level an ``elevation:`` declaration names."""
    text = str(value).strip()
    if text not in ("0", "1", "2", "3", "4", "5"):
        from .diagnostics import ApkpyError
        raise ApkpyError(
            "elevation: %s is not one of Material's levels." % text,
            code=CODE,
            title="An elevation ApkPy does not have",
            cause="elevation: is a level from 0 (flat) to 5 (highest). For a shadow of your "
                  "own size, write box-shadow.",
            expected="%s { elevation: 2; }" % selector,
            received="%s { elevation: %s; }" % (selector, text),
            suggestions=["elevation: 1", "box-shadow: 0 4px 12px #00000033"],
            docs=DOCS,
        )
    return int(text)


def elevation_shadow(level):
    dp = ELEVATION_DP[level]
    return "none" if not dp else "0 %dpx %dpx #33000000" % (dp, dp * 2)


def refuse(message, received):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code=CODE,
        title="A Theme colour ApkPy cannot use",
        cause="seed= is one colour written as #RRGGBB, and scheme= is one of: "
              + ", ".join(cs.SCHEMES) + ".",
        expected='Theme(seed="#3B6CF6", scheme="vibrant")',
        received=received,
        suggestions=['Theme(seed="#3B6CF6")', 'Theme(seed="#3B6CF6", scheme="expressive")'],
        docs=DOCS,
    )


def check_dynamic(value):
    if not isinstance(value, bool):
        refuse("dynamic=%r is neither True nor False." % (value,), "dynamic=%r" % (value,))
    return value


def check(seed, style):
    if style not in cs.SCHEMES:
        refuse("scheme=%r is not a Material colour scheme." % (style,), "scheme=%r" % (style,))
    if seed is None:
        return None
    try:
        cs.seed_int(seed)
    except (ValueError, TypeError):
        refuse("seed=%r is not a colour." % (seed,), "seed=%r" % (seed,))
    return "#" + str(seed).strip().lstrip("#").upper()


def own_roles(roles):
    """The roles written in Theme(...), by name."""
    for name in roles:
        if name not in EXTRA_ROLES and name not in ALIASES:
            raise TypeError("Theme() got an unexpected keyword argument %r" % (name,))
    return dict(roles)


def _six(colour):
    """#RRGGBB out of whatever a colour was written as (an alpha goes first)."""
    text = str(colour or "").strip().lstrip("#")
    if len(text) == 3:
        text = "".join(c + c for c in text)
    if len(text) == 8:
        text = text[2:]
    try:
        int(text, 16)
    except ValueError:
        return "#6750A4"
    return "#" + text if len(text) == 6 else "#6750A4"


def from_seed(seed, style, mode):
    """The palette a Theme has always had, out of one colour."""
    dark = mode == "dark"
    made = cs.scheme(seed, style, dark)
    if dark:
        surface, low, high = "surface_container", "surface_container_low", "surface_container_high"
    else:
        surface, low, high = "surface_container_low", "surface_container_lowest", "surface_container_high"
    return {
        "primary": made["primary"], "secondary": made["secondary"],
        "background": made["background"], "surface": made[surface],
        "surface_low": made[low], "surface_high": made[high],
        "text": made["on_surface"], "text_secondary": made["on_surface_variant"],
        "on_primary": made["on_primary"], "error": made["error"],
        "border": made["outline"], "border_subtle": made["outline_variant"],
    }


def _surfaces(palette, dark, mix):
    """The surface ladder for surfaces the author chose by hand."""
    background, surface = palette["background"], palette["surface"]
    low, high, ink = palette["surface_low"], palette["surface_high"], palette["text"]
    if dark:
        ladder = (mix(low, background, 0.6), low, surface, high, mix(high, ink, 0.06))
    else:
        ladder = (low, surface, mix(surface, high, 0.5), high, mix(high, ink, 0.05))
    return {
        "surface_container_lowest": ladder[0], "surface_container_low": ladder[1],
        "surface_container": ladder[2], "surface_container_high": ladder[3],
        "surface_container_highest": ladder[4],
        "surface_dim": background if dark else mix(background, ink, 0.12),
        "surface_bright": mix(background, ink, 0.16) if dark else background,
        "surface_variant": mix(surface, palette["border"], 0.25),
        "inverse_surface": ink, "inverse_on_surface": background,
    }


def extras(palette, mode, seed, style, supplied, own, mix, contrast):
    """Every role the palette does not have, going with the colours it does."""
    dark = mode == "dark"
    made = cs.scheme(seed if seed is not None else _six(palette["primary"]), style, dark)
    out = {name: made[name] for name in EXTRA_ROLES}
    # A family the author picked gets containers of its own colour.
    for family in ("secondary", "tertiary", "error"):
        chosen = supplied.get(family) if family != "tertiary" else own.get("tertiary")
        if chosen is None:
            continue
        mine = cs.scheme(_six(chosen), "tonal_spot", dark)
        out[family + "_container"] = mine["primary_container"]
        out["on_%s_container" % family] = mine["on_primary_container"]
        out["on_" + family] = contrast(chosen)
    if supplied.get("surface") is not None or supplied.get("background") is not None:
        out.update(_surfaces(palette, dark, mix))
    out.update(own)
    return out
