"""Custom typefaces, shared by the Previewer and the Android compiler.

No Tkinter and no Android build in here.  Both backends read the same table, so
``font-family: "Tiempos"; font-weight: 600`` resolves to the same file on the
desktop and on the phone, and the parsing of a font file happens once instead
of twice.

A slot is one weight, upright or italic, from 100 to 900.  Tk itself only knows
a family plus ``bold`` and ``italic``, but every other weight is a family of its
own to it ("Inter Medium"), and the font file says under which name.  On
Android the weights between regular and bold are families of their own too:
``textStyle`` only knows bold, and ``textFontWeight`` starts at API 28.
"""

import os
import re
import struct


WEIGHTS = (100, 200, 300, 400, 500, 600, 700, 800, 900)

#: The slots ``font()`` takes a file for.
KEYWORDS = ("regular", "bold", "italic", "bold_italic", "light", "medium", "semibold")

_NAMED = {
    (400, False): "regular", (700, False): "bold",
    (400, True): "italic", (700, True): "bold_italic",
    (300, False): "light", (500, False): "medium", (600, False): "semibold",
}


def slot_name(weight, italic=False):
    """The slot of one weight: ``regular``, ``medium``, ``w800_italic``..."""
    return _NAMED.get((weight, bool(italic))) or "w%d%s" % (
        weight, "_italic" if italic else "")


# slot -> (android fontWeight, android fontStyle is italic)
SLOTS = {slot_name(weight, italic): (weight, italic)
         for italic in (False, True) for weight in WEIGHTS}

# The order slots are written in, so a generated family XML is stable.
SLOT_ORDER = KEYWORDS + tuple(name for name in SLOTS if name not in KEYWORDS)

FONT_SUFFIXES = (".ttf", ".otf")


def resource_name(family):
    """An Android resource name for a family: lowercase, digits, underscores.

    Resource names cannot carry capitals, spaces or dashes, and cannot start
    with a digit, so "Tiempos Text" becomes "tiempos_text".
    """
    slug = re.sub(r"[^a-z0-9_]", "_", str(family or "").strip().lower())
    slug = re.sub(r"_+", "_", slug).strip("_")
    if not slug:
        return "apkpy_font"
    return slug if slug[0].isalpha() else "f_" + slug


def slot_resource_name(family, slot):
    """The resource name of one file inside a family."""
    return "%s_%s" % (resource_name(family), slot)


def file_resource_name(entry, slot):
    """The resource name of the file behind a slot.

    A variable file answers for every weight, so it is copied once and not
    once per slot.
    """
    if slot in (entry.get("variations") or {}):
        return slot_resource_name(
            entry["name"], "variable_italic" if SLOTS[slot][1] else "variable")
    return slot_resource_name(entry["name"], slot)


def weight_resource_name(family, weight):
    """The resource name of the family that is only one weight.

    Not ``inter_w800``: that is what the file of that weight is called, and two
    resources cannot share a name.
    """
    return "%s_weight_%d" % (resource_name(family), weight)


def normalise_files(files):
    """Keep the slots that are real and drop the rest, in a stable order.

    Raises on a slot nobody can render, rather than accepting it and quietly
    doing nothing -- an unknown keyword here is a typo every time.
    """
    unknown = [key for key in files if key not in SLOTS]
    if unknown:
        raise ValueError(
            "font(...) knows these slots: %s. Got: %s"
            % (", ".join(KEYWORDS), ", ".join(sorted(unknown)))
        )
    return {
        slot: str(files[slot])
        for slot in SLOT_ORDER
        if files.get(slot)
    }


def css_weight(value):
    """A CSS ``font-weight`` as a number from 100 to 900."""
    text = str(value or "").strip().lower()
    if text in ("bold", "bolder"):
        return 700
    if text == "lighter":
        return 300
    try:
        number = int(float(text))
    except ValueError:
        return 400
    return min(900, max(100, (number + 50) // 100 * 100))


def resolve(available, weight=400, italic=False):
    """Pick the file for a weight, and say what still has to be faked.

    Returns ``(slot, fake_bold, fake_italic)``; ``slot`` is ``None`` when the
    family has no files at all.

    The nearest weight wins, and a slant is worth two steps of weight -- how
    Android matches a font. A tie goes the way CSS goes: to the heavier one
    from 600 up, and for 400 itself. Android fakes a bold for 600 and more
    when the file is at least 200 lighter, so this says the same and the
    Previewer does it too. ``textStyle`` never asks for more than 700, so a
    real bold is never made bolder for an 800 or a 900.
    """
    heavier = weight == 400 or weight > 500
    best = None
    for slot in SLOT_ORDER:
        if slot not in available:
            continue
        have, slanted = SLOTS[slot]
        score = (abs(have - weight) // 100 + (2 if slanted != bool(italic) else 0),
                 0 if (have > weight) == heavier else 1)
        if best is None or score < best[0]:
            best = (score, slot, have, slanted)
    if best is None:
        return None, weight >= 600, bool(italic)
    _score, slot, have, slanted = best
    return (slot, weight >= 600 and min(weight, 700) - have >= 200,
            bool(italic) and not slanted)


def resolve_slot(available, bold=False, italic=False):
    """:func:`resolve` for the two weights ``textStyle`` knows."""
    return resolve(available, 700 if bold else 400, italic)


def family_slots(available):
    """The slots of the family Android is given by name: regular, bold and
    their italics, or whatever stands in for them."""
    wanted = set()
    for weight in (400, 700):
        for italic in (False, True):
            wanted.add(resolve(available, weight, italic)[0])
    return [slot for slot in SLOT_ORDER if slot in wanted]


def weight_slots(available, weight):
    """The slots of the family that is only one weight."""
    return [slot for slot in SLOT_ORDER
            if slot in available and SLOTS[slot][0] == weight]


def android_text(entry, weight=400, italic=False):
    """``(resource, textStyle)`` for text in this family on Android.

    Regular and bold stay with the family and ``textStyle``. Any other weight
    is a family of its own, and the entry remembers it was asked for: only
    those are written.
    """
    available = entry["files"]
    if weight in (400, 700):
        resource, bold = entry["resource"], weight == 700
    else:
        slot, bold, _ = resolve(available, weight, italic)
        have = SLOTS[slot][0] if slot else 400
        if have in (400, 700):
            resource, bold = entry["resource"], bold or have == 700
        else:
            resource = weight_resource_name(entry["name"], have)
            entry.setdefault("used", set()).add(have)
    style = "|".join(name for name, on in (("bold", bold), ("italic", italic)) if on)
    return resource, style or None


# ── What a font file says about itself ───────────────────────────────────────

def _read_font(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return b""


def _tables(data):
    """``{tag: offset}`` of an sfnt font, or ``{}`` for anything else."""
    if len(data) < 12:
        return {}
    # A TrueType collection points at its first face; a plain font starts at 0.
    offset = struct.unpack(">I", data[12:16])[0] if data[:4] == b"ttcf" else 0
    try:
        table_count = struct.unpack(">H", data[offset + 4:offset + 6])[0]
    except struct.error:
        return {}
    found = {}
    for index in range(table_count):
        record = offset + 12 + index * 16
        if record + 12 > len(data):
            break
        found.setdefault(bytes(data[record:record + 4]),
                         struct.unpack(">I", data[record + 8:record + 12])[0])
    return found


def _name(data, tables, wanted):
    """One string of the ``name`` table, by its id."""
    name_offset = tables.get(b"name")
    if name_offset is None or name_offset + 6 > len(data):
        return None
    count, strings = struct.unpack(">HH", data[name_offset + 2:name_offset + 6])
    best = None
    for index in range(count):
        record = name_offset + 6 + index * 12
        if record + 12 > len(data):
            break
        platform, _encoding, lang, name_id, length, start = struct.unpack(
            ">HHHHHH", data[record:record + 12])
        if name_id != wanted:
            continue
        begin = name_offset + strings + start
        raw = data[begin:begin + length]
        try:
            if platform == 3:
                value = raw.decode("utf-16-be")
            elif platform == 1:
                value = raw.decode("mac-roman")
            else:
                value = raw.decode("latin-1")
        except (UnicodeDecodeError, LookupError):
            continue
        value = value.replace("\x00", "").strip()
        # Windows records (platform 3) win: they are the ones Tk and GDI read,
        # and English before any other language.
        rank = (2 if platform == 3 else 0) + (1 if platform == 3 and lang == 0x409 else 0)
        if value and (best is None or rank > best[0]):
            best = (rank, value)
    return best[1] if best else None


def family_name_from_file(path):
    """The family a font file calls itself, from its own ``name`` table.

    Needed because Tk is asked for a family by name, not by path, and a file
    called ``Inter-Bold.ttf`` may well introduce itself as "Inter" -- or as
    "Inter Bold", which is a different family as far as Tk is concerned.
    Returns ``None`` for anything that is not a readable sfnt font.
    """
    data = _read_font(path)
    return _name(data, _tables(data), 1)


def tk_face_from_file(path):
    """``(family, bold, italic)``: how to ask Tk for exactly this file.

    Poppins-Bold.ttf calls itself "Poppins", "Bold": the family alone is the
    regular one. Poppins-Medium.ttf calls itself "Poppins Medium", "Regular".
    """
    data = _read_font(path)
    tables = _tables(data)
    family = _name(data, tables, 1)
    if not family:
        return None
    style = (_name(data, tables, 2) or "").lower()
    return family, "bold" in style, "italic" in style or "oblique" in style


def _weight_axis(data, tables):
    """``(lowest, highest, [(weight, name id), ...])`` of the ``wght`` axis."""
    base = tables.get(b"fvar")
    if base is None:
        return None
    try:
        axes_at, _, count, size, instances, instance_size = struct.unpack(
            ">HHHHHH", data[base + 4:base + 16])
        weight_at = lowest = highest = None
        defaults = []
        for index in range(count):
            at = base + axes_at + index * size
            low, default, high = struct.unpack(">iii", data[at + 4:at + 16])
            defaults.append(default)
            if bytes(data[at:at + 4]) == b"wght":
                weight_at, lowest, highest = index, low / 65536.0, high / 65536.0
        if weight_at is None:
            return None
        named = []
        first = base + axes_at + count * size
        for index in range(instances):
            at = first + index * instance_size
            name_id = struct.unpack(">H", data[at:at + 2])[0]
            place = struct.unpack(">%di" % count, data[at + 4:at + 4 + 4 * count])
            # Only the weight moved: a condensed instance is another design.
            if all(value == default for axis, (value, default)
                   in enumerate(zip(place, defaults)) if axis != weight_at):
                named.append((place[weight_at] / 65536.0, name_id))
        return lowest, highest, named
    except struct.error:
        return None


def variable_weights(path):
    """The weights a variable font has, or ``()`` for any other file."""
    data = _read_font(path)
    axis = _weight_axis(data, _tables(data))
    if axis is None:
        return ()
    lowest, highest, _named = axis
    return tuple(weight for weight in WEIGHTS if lowest <= weight <= highest)


def tk_faces_from_variable(path, italic=False):
    """``{weight: (family, bold, italic)}`` for a variable font.

    Each weight is a family of its own to Tk, under the name the file gives
    that instance: "Inter" and "Medium" make "Inter Medium".
    """
    data = _read_font(path)
    tables = _tables(data)
    axis = _weight_axis(data, tables)
    family = _name(data, tables, 16) or _name(data, tables, 1)
    if axis is None or not family:
        return {}
    faces = {}
    for weight in variable_weights(path):
        if weight in (400, 700):
            faces[weight] = (family, weight == 700, bool(italic))
    for weight, name_id in axis[2]:
        style = _name(data, tables, name_id) or ""
        style = re.sub(r"\s*(Italic|Oblique)\s*\Z", "", style, flags=re.IGNORECASE)
        if style and int(weight) == weight and weight in WEIGHTS and weight not in (400, 700):
            faces[int(weight)] = ("%s %s" % (family, style), False, bool(italic))
    return faces


def notice_from_file(path):
    """The copyright and licence a font file carries inside it."""
    data = _read_font(path)
    tables = _tables(data)
    lines = [_name(data, tables, wanted) for wanted in (0, 13, 14)]
    return "\n\n".join(line for line in lines if line)


# ── The registry both backends fill ──────────────────────────────────────────
#
# One shape, two instances: the Previewer fills its own by running `font(...)`,
# the compiler fills its own from the same call read out of the source. Separate
# instances because a transpile inside a Previewer session -- which is exactly
# what the test suite does -- must not inherit the other one's families.

class FontRegistry:
    """The typefaces one app declared."""

    def __init__(self):
        self._by_name = {}

    def register(self, family, files, base_dir=None, **extra):
        """Record a family. Returns the stored entry."""
        name = str(family or "").strip()
        if not name:
            raise ValueError("font(...) needs a family name")
        resolved = {}
        for slot, path in normalise_files(files).items():
            resolved[slot] = (
                os.path.join(base_dir, path)
                if base_dir and not os.path.isabs(path) else path
            )
        # "used": the weights between regular and bold that something asked
        # for (android_text). "variations": slot -> the setting that turns a
        # variable file to that weight.
        entry = {"name": name, "resource": resource_name(name),
                 "files": resolved, "used": set(), "variations": {}}
        entry.update(extra)
        self._by_name[name.lower()] = entry
        return entry

    def lookup(self, family):
        """The entry for a CSS ``font-family`` value, or ``None``."""
        return self._by_name.get(str(family or "").strip().strip("\"'").lower())

    def all(self):
        """Every family, in the order it was declared."""
        return dict(self._by_name)

    def drop(self, key):
        """Forget one family, by the key `all()` lists it under."""
        self._by_name.pop(key, None)

    def clear(self):
        """Forget every family."""
        self._by_name.clear()

    def __bool__(self):
        return bool(self._by_name)

    def __len__(self):
        return len(self._by_name)
