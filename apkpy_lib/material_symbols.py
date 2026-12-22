"""Google's Material Symbols: ``icon="rounded:favorite"``, ``Theme(icons="rounded")``.

``icon_data/material_symbols.json.gz`` has the names (built by
tools/build_google_index.py). The drawing of a symbol, about 1 KB, is fetched
from one fixed commit the first time an app uses it and kept in
``~/.apkpy/icons``. See pinned_files.py.

There is no list of checksums for the drawings. What arrives has to be a
drawing and nothing else (:func:`drawing`): one ``<vector>`` of 960 by 960
with ``<path>`` elements that only say their shape. That text is turned into
numbers and back before anything is written, so no part of the file itself
ever reaches an app.
"""
import gzip
import json
import os
import re
from xml.etree import ElementTree

from . import pinned_files

STYLES = ("outlined", "rounded", "sharp")
#: What goes before the colon, and what Theme(icons=) takes.
SETS = STYLES + tuple(style + "-filled" for style in STYLES)
#: Before the colon: ApkPy's own drawing, in an app with Theme(icons=).
CLASSIC = "classic"

VIEWPORT = 960
#: The largest of the files is a few KB.
LIMIT = 64 * 1024

_ANDROID = "{http://schemas.android.com/apk/res/android}"
_VECTOR_ATTRIBUTES = {
    "width", "height", "viewportWidth", "viewportHeight", "tint", "autoMirrored"}
_PATH_ATTRIBUTES = {"fillColor", "pathData"}
_SHAPE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9eE+\-., \t\r\n]+\Z")
_DECLARATION = re.compile(r"\A\s*<\?xml [^<>?]*\?>")

_INDEX = [None]
_DRAWN = {}
#: ``"rounded:favorite" -> why``: the symbols that could not be fetched.
MISSING = {}


class NotADrawing(ValueError):
    """The file has something in it besides a shape."""


def _index():
    if _INDEX[0] is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "icon_data", "material_symbols.json.gz")
        with gzip.open(path, "rb") as handle:
            data = json.loads(handle.read().decode("utf-8"))
        data["known"] = frozenset(data["names"])
        _INDEX[0] = data
    return _INDEX[0]


def names():
    """Every symbol with a drawing of its own."""
    return tuple(_index()["names"])


def canonical(name):
    """The symbol behind a name -- ``bookmark_border`` is ``bookmark`` -- or None."""
    name = str(name or "").strip().lower()
    if name in _index()["known"]:
        return name
    return _index()["aliases"].get(name)


def check_set(value):
    """``Theme(icons=)``: one of :data:`SETS`, or ``None`` for ApkPy's own."""
    if value is None:
        return None
    text = str(value).strip().lower().replace("_", "-")
    if text == CLASSIC:
        return None
    if text not in SETS:
        raise ValueError("Theme icons must be one of: %s. Got: %r" % (
            ", ".join((CLASSIC,) + SETS), value))
    return text


def split(name):
    """``"rounded:favorite"`` as ``("rounded", "favorite")``; no set is ``None``."""
    before, colon, after = str(name or "").strip().lower().partition(":")
    if not colon:
        return None, before
    return before.strip().replace("_", "-"), after.strip()


def drawing(data):
    """The path data of a downloaded symbol, on the 24 by 24 grid of icons.py.

    Raises :class:`NotADrawing` for anything that is not only a drawing.
    """
    from . import icons

    if len(data) > LIMIT:
        raise NotADrawing("too long")
    try:
        text = _DECLARATION.sub("", data.decode("utf-8"), count=1)
    except UnicodeDecodeError:
        raise NotADrawing("not text")
    # No document type, entity, comment or instruction: nothing to expand.
    if "<!" in text or "<?" in text or "&" in text:
        raise NotADrawing("more than elements")
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        raise NotADrawing("not XML")

    def attributes(element, allowed):
        found = {}
        for name, value in element.attrib.items():
            if not name.startswith(_ANDROID) or name[len(_ANDROID):] not in allowed:
                raise NotADrawing("an attribute that is not part of a shape")
            found[name[len(_ANDROID):]] = value
        return found

    def empty(text):
        return not (text or "").strip()

    if root.tag != "vector" or not empty(root.text):
        raise NotADrawing("not a vector")
    vector = attributes(root, _VECTOR_ATTRIBUTES)
    if vector.get("viewportWidth") != str(VIEWPORT) or vector.get("viewportHeight") != str(VIEWPORT):
        raise NotADrawing("not a 960 by 960 drawing")
    shapes = []
    for child in root:
        if child.tag != "path" or len(child) or not empty(child.text) or not empty(child.tail):
            raise NotADrawing("an element that is not a path")
        shape = attributes(child, _PATH_ATTRIBUTES).get("pathData", "").strip()
        if not _SHAPE.match(shape):
            raise NotADrawing("a path that is not a shape")
        # Joined below, where a first "m" would count from the path before.
        if shapes and not shape.startswith("M"):
            raise NotADrawing("a path that starts from another")
        shapes.append(shape)
    if not shapes:
        raise NotADrawing("no shape")
    joined = " ".join(shapes)
    try:
        outline = icons.flatten(joined)
        scaled = icons.scale_path(joined, icons.ICON_VIEWPORT / VIEWPORT)
    except (ValueError, OverflowError, ZeroDivisionError):
        raise NotADrawing("a path that cannot be drawn")
    if not outline or not all(-VIEWPORT / 4 <= number <= VIEWPORT * 1.25
                              for part in outline for point in part for number in point):
        raise NotADrawing("a shape outside its drawing")
    return scaled


def _is_drawing(data):
    try:
        drawing(data)
    except NotADrawing:
        return False
    return True


def path_for(style, filled, name):
    """Path data for a symbol, or ``None`` when it could not be fetched.

    ``name`` is one of :func:`names`. Why it is missing goes to :data:`MISSING`.
    """
    key = (style, bool(filled), name)
    if key in _DRAWN:
        return _DRAWN[key]
    file = "%s_%s24px.xml" % (name, "fill1_" if filled else "")
    label = "%s%s:%s" % (style, "-filled" if filled else "", name)
    index = _index()
    target = os.path.join(pinned_files.home(), "icons", index["commit"][:12],
                          style, file)
    try:
        data = pinned_files.fetch(
            index["repo"], index["commit"],
            "symbols/android/%s/materialsymbols%s/%s" % (name, style, file),
            target, LIMIT, _is_drawing)
    except pinned_files.Unavailable as error:
        MISSING.setdefault(label, str(error))
        if error.lasting:
            # Asked again it would answer the same, on every repaint.
            _DRAWN[key] = None
        return None
    MISSING.pop(label, None)
    _DRAWN[key] = drawing(data)
    return _DRAWN[key]
