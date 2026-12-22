"""The states a component is in by itself: pressed, focus and disabled.

    send:disabled { background-color: #E7E0EC; color: #9E9AA5; }
    card:pressed  { background-color: #EDE7F6; }
    inputs:focus  { border-color: #6750A4; }

`set_state("selected")` is a state the app chooses; these three the user's
finger and the app's `disable()` choose. A block for one of them is written
like any other state block -- for the type (`card:pressed`) or for one
component (`#send:disabled`) -- and changes the background, the border and
the text colour; `:disabled` also takes `opacity`.

The Previewer (ui.py) and the phone (core/features/enabled.py, the drawables
in translate.py) read the blocks from here, so a pressed card is the same
colour on both and a disabled button as faint.
"""

import re

__all__ = ["AUTO_STATES", "DISABLED_OPACITY", "block", "has_block",
           "disabled_opacity", "pressed_blocks"]

AUTO_STATES = ("pressed", "focus", "disabled")

# Material 3: disabled content is drawn at 38% of its colour. A component
# disabled with no :disabled block of its own looks like that; one with a
# block looks as the block says (opacity: inside it too).
DISABLED_OPACITY = 0.38

# press: scale, how small a button gets while it is held.
PRESS_SCALE = 0.97

# Material 3's pressed state layer: the content colour at 12%, over the box.
STATE_LAYER_ALPHA = "1F"


def tap_layer(style):
    """Whether a box that answers a tap shows Material's state layer while it
    is pressed: not when it names a pressed colour of its own (pressed-color,
    or a :pressed block, which component_style folds into it), and not with
    ``press: none`` or ``press: scale``."""
    from . import motion
    if style.get("pressed-color"):
        return False
    return motion.normalise_press(style.get("press")) == "tint"


def layer_colour(ink):
    """#AARRGGBB of the state layer over a box whose text is *ink*."""
    text = str(ink or "#212121").strip()
    if not re.match(r"^#[0-9A-Fa-f]{6}$", text[-7:]):
        text = "#212121"
    return "#" + STATE_LAYER_ALPHA + text[-6:].upper()

_KINDS = {"input_field": "inputs"}


def _kind(comp_type):
    return _KINDS.get(comp_type, comp_type)


def block(styles, comp_type, comp_id, state):
    """What ``type:state`` and then ``id:state`` say, merged; {} if neither."""
    kind = _kind(comp_type)
    out = {}
    for name in (kind, comp_id):
        if name:
            out.update(styles.get("%s:%s" % (name, state), {}) or {})
    return out


def has_block(styles, comp_type, comp_id, state):
    return bool(block(styles, comp_type, comp_id, state))


def _opacity(value):
    text = str(value).strip()
    match = re.match(r"^([0-9]*\.?[0-9]+)\s*(%)?$", text)
    if not match:
        return None
    number = float(match.group(1))
    if match.group(2):
        number /= 100.0
    return max(0.0, min(1.0, number))


def disabled_opacity(styles, comp_type, comp_id):
    """How opaque the component is while disabled; None when a :disabled block
    that says nothing of opacity leaves it as it was."""
    own = block(styles, comp_type, comp_id, "disabled")
    if "opacity" in own:
        found = _opacity(own["opacity"])
        if found is not None:
            return found
    return None if own else DISABLED_OPACITY


def press_fade_ms(style, preset=None):
    """How long a pressed colour fades in and out: the background's
    ``transition:`` when it has one, else the theme's press moment -- what a
    button's tint already took in the Previewer. 0 with motion="none"."""
    from . import animate_rules, motion
    found = animate_rules.transition_for(style or {}, "background", preset)
    if found:
        return int(found[0])
    return motion.duration("press", preset)


def pressed_blocks(styles):
    """The names that have a :pressed block (types and ids), for a quick check."""
    return {key[:-len(":pressed")] for key in styles
            if isinstance(key, str) and key.endswith(":pressed")}
