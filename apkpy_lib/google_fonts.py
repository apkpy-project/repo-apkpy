"""Google's typefaces, for ``font(google="Inter")``.

``font_data/google_fonts.json.gz`` lists every family of google/fonts at one
fixed commit: its files, their sizes and their Git SHA-1s (built by
tools/build_google_index.py). A file is fetched the first time an app asks
for it, kept in ``~/.apkpy/fonts`` and used only while its size and SHA-1 are
the ones on the list. See pinned_files.py.

A family is either one variable file with every weight in it (Inter, Roboto,
Open Sans) or one file per weight (Poppins, Lato). The licence of the family
comes with it, because it has to travel with the typeface into the app.
"""
import base64
import difflib
import gzip
import json
import os
import re

from . import fonts
from . import pinned_files

#: What a family with one file per weight brings when ``weights=`` says nothing.
DEFAULT_WEIGHTS = (400, 500, 600, 700)

_STYLE_WEIGHTS = {
    "thin": 100, "hairline": 100, "extralight": 200, "ultralight": 200,
    "light": 300, "regular": 400, "book": 400, "medium": 500,
    "semibold": 600, "demibold": 600, "bold": 700, "extrabold": 800,
    "ultrabold": 800, "black": 900, "heavy": 900,
}
_STATIC = re.compile(r"-(%s)?(Italic|Oblique)?\Z" % "|".join(
    sorted(_STYLE_WEIGHTS, key=len, reverse=True)), re.IGNORECASE)
# GFSNeohellenicBoldItalic, and Fell Types' IMFePIit28P: no dash to go by.
_STATIC_UNDASHED = re.compile(r"(?<=[a-z])(Bold)?(Italic)?\Z")
_FELL_ITALIC = re.compile(r"it28P\Z")

_INDEX = [None]


class UnknownFamily(ValueError):
    """Google Fonts has no family with this name."""


class NoSuchWeight(ValueError):
    """The family has no file for a weight that was asked for."""


def _index():
    if _INDEX[0] is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "font_data", "google_fonts.json.gz")
        with gzip.open(path, "rb") as handle:
            _INDEX[0] = json.loads(handle.read().decode("utf-8"))
    return _INDEX[0]


def key(name):
    """Google's folder for a family: "Open Sans" is ``opensans``."""
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower())


def _title(folder):
    """The family's name as people write it, read off one of its files."""
    stem = re.split(r"[-\[.]", _index()["families"][folder][1][0][0])[0]
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", stem)


def suggest(name):
    """The closest family name, or ``None``."""
    close = difflib.get_close_matches(key(name), list(_index()["families"]), n=1, cutoff=0.7)
    return _title(close[0]) if close else None


def check_weights(weights):
    """``weights=`` as a tuple, or ``None`` when it was not given."""
    if weights is None:
        return None
    given = [weights] if isinstance(weights, int) else weights
    if isinstance(weights, bool) or not isinstance(given, (list, tuple)) or not given or any(
            isinstance(weight, bool) or weight not in fonts.WEIGHTS for weight in given):
        raise ValueError(
            "weights= takes a list of weights from 100 to 900, such as [400, 600]. Got: %r"
            % (weights,))
    return tuple(sorted(set(given)))


def _static_face(name):
    """``(weight, italic)`` of a file with one weight in it, from its name."""
    stem = name[:-len(".ttf")]
    found = _STATIC.search(stem)
    if found:
        return _STYLE_WEIGHTS.get((found.group(1) or "regular").lower(), 400), bool(found.group(2))
    if _FELL_ITALIC.search(stem):
        return 400, True
    found = _STATIC_UNDASHED.search(stem)
    return (700 if found and found.group(1) else 400), bool(found and found.group(2))


def _variable_face(name):
    """``False`` or ``True`` (italic) for a file with a weight axis, else None."""
    found = re.search(r"(-Italic)?\[([A-Za-z0-9,]+)\]\.ttf\Z", name)
    if not found or "wght" not in found.group(2).split(","):
        return None
    return bool(found.group(1))


def plan(name, weights=None, italic=False):
    """Which files answer for a family, before anything is fetched.

    ``{"folder", "licence", "variable": {italic: file}, "static": {slot: file},
    "text": file}``, where a file is the ``[name, size, sha]`` of the index.
    """
    folder = key(name)
    families = _index()["families"]
    if folder not in families:
        raise UnknownFamily(name)
    licence, files, text = families[folder]
    files = sorted(files, key=lambda file: (len(file[0]), file[0]))
    variable = {}
    for file in files:
        slanted = _variable_face(file[0])
        if slanted is not None:
            variable.setdefault(slanted, file)
    found = {"folder": folder, "licence": licence, "text": text,
             "variable": {}, "static": {}}
    if False in variable:
        found["variable"] = {slanted: file for slanted, file in variable.items()
                             if italic or not slanted}
        return found
    faces = {}
    for file in files:
        faces.setdefault(fonts.slot_name(*_static_face(file[0])), file)
    have = sorted({fonts.SLOTS[slot][0] for slot in faces if not fonts.SLOTS[slot][1]}
                  or {fonts.SLOTS[slot][0] for slot in faces})
    if weights is None:
        wanted = [weight for weight in DEFAULT_WEIGHTS if weight in have]
        wanted = wanted or [min(have, key=lambda weight: (abs(weight - 400), weight))]
    else:
        missing = [weight for weight in weights if weight not in have]
        if missing:
            raise NoSuchWeight("%s has %s, not %s" % (
                name, _listed(have), _listed(missing)))
        wanted = weights
    for slot, file in faces.items():
        weight, slanted = fonts.SLOTS[slot]
        if weight in wanted and (italic or not slanted):
            found["static"][slot] = file
    if not found["static"]:
        # A family that only exists in italic.
        found["static"] = {slot: file for slot, file in faces.items()
                           if fonts.SLOTS[slot][0] in wanted}
    return found


def _listed(weights):
    words = [str(weight) for weight in weights]
    return words[0] if len(words) == 1 else "%s and %s" % (", ".join(words[:-1]), words[-1])


def cache_folder(folder):
    return os.path.join(pinned_files.home(), "fonts", folder)


def _fetch(found, file, announce):
    """The path of one file, fetched if it is not here yet."""
    name, size, packed = file
    sha = base64.b85decode(packed).hex()
    target = os.path.join(cache_folder(found["folder"]), name)
    pinned_files.fetch(
        _index()["repo"], _index()["commit"],
        "%s/%s/%s" % (found["licence"], found["folder"], name), target, size,
        lambda data: len(data) == size and pinned_files.git_sha1(data) == sha,
        announce)
    return target


def _size(size):
    return "%.1f MB" % (size / 1048576.0) if size >= 1048576 else "%d KB" % max(1, size // 1024)


def load(name, weights=None, italic=False, say=print):
    """The files of a family, fetched the first time.

    Returns ``{"files": {slot: path}, "variations": {slot: setting},
    "licence": path or None, "missing": [file name, ...]}``. Raises
    :class:`UnknownFamily`, :class:`NoSuchWeight` or
    :class:`pinned_files.Unavailable` when not even one file is there.
    """
    weights = check_weights(weights)
    found = plan(name, weights, italic)
    files = list(found["variable"].values()) + list(found["static"].values())
    total = sum(file[1] for file in files)
    told = []

    def announce():
        if not told:
            told.append(True)
            say("[apkpy] Getting %s from Google Fonts (%s). This happens once."
                % (name, _size(total)))

    paths, problem = {}, None
    for file in files:
        try:
            paths[file[0]] = _fetch(found, file, announce)
        except pinned_files.Unavailable as error:
            problem = error
    slots, variations = {}, {}
    for slanted, file in found["variable"].items():
        path = paths.get(file[0])
        if path is None:
            continue
        have = fonts.variable_weights(path)
        wanted = have if weights is None else [weight for weight in weights if weight in have]
        if weights is not None and len(wanted) < len(weights):
            raise NoSuchWeight("%s has %s, not %s" % (
                name, _listed(have), _listed([w for w in weights if w not in have])))
        for weight in wanted:
            slot = fonts.slot_name(weight, slanted)
            slots[slot] = path
            variations[slot] = "'wght' %d" % weight
        if not wanted:
            slots[fonts.slot_name(400, slanted)] = path
    for slot, file in found["static"].items():
        if file[0] in paths:
            slots[slot] = paths[file[0]]
    if not slots:
        raise problem
    licence = None
    if found["text"] is not None:
        try:
            licence = _fetch(found, found["text"], None)
        except pinned_files.Unavailable:
            pass          # the notice inside the typeface goes instead
    return {"files": slots, "variations": variations, "licence": licence,
            "missing": [file[0] for file in files if file[0] not in paths]}


DOCS = "https://repo-apkpy.pages.dev/themes-styling/#google-fonts"


def refuse(message, received, suggestions=()):
    from .diagnostics import ApkpyError
    raise ApkpyError(
        message,
        code="U2057",
        title="This Google typeface cannot be used",
        cause=("font(google=...) names a family of Google Fonts, written in the call, "
               "with weights= from 100 to 900 and italic=True or False. The files "
               "come from Google Fonts the first time, so they cannot be given too."),
        expected='font(google="Inter") or font(google="Poppins", weights=[400, 600])',
        received=received,
        suggestions=list(suggestions) or ['font(google="Inter")'],
        docs=DOCS,
    )


def declare(registry, family, google, weights=None, italic=False, say=print):
    """``font(google=...)`` on either side: the entry it registered.

    Not being able to fetch is said in one line, and the family stays in the
    registry with no files, so the system font stands in for it.
    """
    if not isinstance(google, str) or not google.strip():
        refuse("font(google=%r) does not name a family." % (google,), "google=%r" % (google,))
    if not isinstance(italic, bool):
        refuse("italic=%r is neither True nor False." % (italic,), "italic=%r" % (italic,))
    try:
        weights = check_weights(weights)
        plan(google, weights, italic)
    except UnknownFamily:
        close = suggest(google)
        refuse('Google Fonts has no family called "%s".' % google, 'google="%s"' % google,
               ['font(google="%s")' % close] if close else
               ['Check the name at https://fonts.google.com'])
    except NoSuchWeight as error:
        refuse(str(error) + ".", "weights=%r" % (list(weights),))
    except ValueError as error:
        refuse(str(error), "weights=%r" % (weights,))
    name = str(family or google).strip()
    try:
        loaded = load(google, weights, italic, say)
    except NoSuchWeight as error:
        refuse(str(error) + ".", "weights=%r" % (list(weights),))
    except pinned_files.Unavailable as error:
        say("[apkpy] %s is not on this computer yet and could not be fetched: %s. "
            "The system font stands in for it until it can be." % (google, error))
        return registry.register(name, {}, google=google)
    if loaded["missing"]:
        say("[apkpy] %s: %s could not be fetched. The weights that are here are used."
            % (google, ", ".join(loaded["missing"])))
    return registry.register(name, loaded["files"], google=google,
                             variations=loaded["variations"], licence=loaded["licence"])
