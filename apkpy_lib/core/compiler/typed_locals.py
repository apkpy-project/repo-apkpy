"""Give a local of the generated Java a real type when its writes prove one.

Every value of an app is a String in the Java the compiler writes: a number is
its digits and a list is its JSON. It keeps the two runtimes saying the same
thing, and it makes a loop pay for it: each ``xs.append(v)`` read the whole
list out of its text and wrote it back, so building a list of n items took
time in n * n.

This pass runs over the finished Java of each class and changes the locals
whose every write it can read:

    String total = "0";                     long total = 0L;
    total = String.valueOf(Math.addExact(   total = Math.addExact(
        Long.parseLong(String.valueOf(          total, 2);
        total)), 2));

    String xs = ApkpyValues.json(_apkpyJsonArr()); ApkpyList xs = new ApkpyList(_apkpyJsonArr());
    xs = _apkpyListAppend(                  _apkpyListAppend(xs, v);
        String.valueOf(xs), v);

Anything it cannot read is left exactly as it was, which is what keeps the
answers the same: a typed list still turns into the same text wherever it is
read as text (``String.valueOf(xs)``), and a helper with no typed version goes
on receiving that text. Only locals written inside a loop change. Straight-line
code has nothing to gain, and stays as it reads today.
"""

import re

from .. import dead_methods

_NAME = r"[A-Za-z_$][\w$]*"
#: How a list or a dict literal is turned into its JSON text.
_AS_JSON = "ApkpyValues.json("
_DECL = re.compile(r"\bString (%s)\s*(=(?!=)|;)" % _NAME)
_WORTH_A_LOOK = re.compile(
    r"_apkpyListAppend\(|_apkpySetItem\(|Math\.\w+Exact\(|_apkpyFloat\(|String\.valueOf\(_i_\d+\)")
_LOOP = re.compile(r"\b(?:for|while)\s*\(|\bdo\s*\{")
_NOT_A_DECLARATION = ("return", "throw", "else", "case", "yield", "assert")
_AS_TEXT = "String.valueOf("
_PARSE_LONG = "Long.parseLong("
_PARSE_DOUBLE = "Double.parseDouble("

#: Helpers that hand back a new list, from the text of one.
_LIST_WRITERS = ("_apkpyExtend", "_apkpyInsert", "_apkpyRemove", "_apkpySort", "_apkpyReverse",
                 "_apkpyListConcat", "_apkpyListSlice")

_LONG_MATH = re.compile(r"Math\.(?:add|subtract|multiply|negate)Exact\(|Math\.floor(?:Div|Mod)\(")

_LIST_HELPERS = {
    "_apkpyListAppend": ("_apkpyJsonOut",), "_apkpyListGet": ("_apkpyFromJson",),
    "_apkpyLen": (), "_apkpyItems": (), "_apkpyRawOr": (), "_apkpyListHas": (),
    "_apkpySetItem": ("_apkpyJsonOut", "_apkpyListIndex", "_apkpyKeepNumber"),
}
_DICT_HELPERS = {
    "_apkpySetItem": ("_apkpyJsonOut", "_apkpyKeepNumber", "_apkpyRepr"),
    "_jsonGet": ("_apkpyFromJson",), "_apkpyDictGet": ("_apkpyFromJson",),
    "_apkpyDictGetOr": ("_apkpyFromJson",), "_apkpyHasKey": (), "_apkpyRawGet": (),
    "_apkpyRawOr": (), "_apkpyKeys": (), "_apkpyLen": (),
}

_LIST_METHODS = {
    "_apkpyListAppend": """    private void _apkpyListAppend(ApkpyList list, Object value) {
        list.add(value instanceof String ? _apkpyJsonOut((String) value) : value);
    }
""",
    "_apkpyListGet": """    private String _apkpyListGet(ApkpyList list, String index) {
        org.json.JSONArray arr = list.items();
        int i;
        try { i = Integer.parseInt(String.valueOf(index).trim()); }
        catch (Exception e) { return ""; }
        if (i < 0) i += arr.length();
        if (i < 0 || i >= arr.length()) {
            if (ApkpyValues.strict()) throw new ApkpyValues.Raised("IndexError", "list index out of range");
            return "";
        }
        return _apkpyFromJson(arr.opt(i));
    }
""",
    "_apkpyLen": """    private int _apkpyLen(ApkpyList list) {
        return list.size();
    }
""",
    "_apkpyItems": """    private org.json.JSONArray _apkpyItems(ApkpyList list) {
        return list.items();
    }
""",
    "_apkpyRawOr": """    private Object _apkpyRawOr(ApkpyList list, String key, String fallback) {
        try {
            org.json.JSONArray arr = list.items();
            int i = Integer.parseInt(key.trim());
            return arr.get(i < 0 ? i + arr.length() : i);
        } catch (Exception ignored) { }
        return fallback;
    }
""",
    "_apkpyListHas": """    private boolean _apkpyListHas(ApkpyList list, String needle) {
        String want = needle == null ? "" : needle;
        try {
            org.json.JSONArray arr = list.items();
            for (int i = 0; i < arr.length(); i++) {
                if (want.equals(String.valueOf(arr.get(i)))) return true;
            }
        } catch (Exception ignored) {}
        return false;
    }
""",
    "_apkpySetItem": """    private void _apkpySetItem(ApkpyList list, String key, Object value, int kind, boolean aug) {
        if (value instanceof String) value = _apkpyJsonOut((String) value);
        org.json.JSONArray arr = list.items();
        int i = _apkpyListIndex(arr.length(), key, "list assignment index out of range");
        try {
            arr.put(i, aug ? _apkpyKeepNumber(arr.opt(i), value) : value);
        } catch (org.json.JSONException e) {
            throw new IllegalArgumentException(e.getMessage());
        }
        list.changed();
    }
""",
}

_DICT_METHODS = {
    "_apkpySetItem": """    private void _apkpySetItem(ApkpyDict dict, String key, Object value, int kind, boolean aug) {
        if (value instanceof String) value = _apkpyJsonOut((String) value);
        org.json.JSONObject obj = dict.map();
        if (aug && !obj.has(key)) throw new ApkpyValues.Raised("KeyError", _apkpyRepr(String.valueOf(key)));
        try {
            obj.put(key, aug ? _apkpyKeepNumber(obj.opt(key), value) : value);
        } catch (org.json.JSONException e) {
            throw new IllegalArgumentException(e.getMessage());
        }
        dict.changed();
    }
""",
    "_jsonGet": """    private String _jsonGet(ApkpyDict dict, String path) {
        if (dict.map().has(path)) {
            Object value = dict.map().opt(path);
            return value != null ? _apkpyFromJson(value) : "";
        }
        return _jsonGet(String.valueOf(dict), path);
    }
""",
    "_apkpyDictGet": """    private String _apkpyDictGet(ApkpyDict dict, String key) {
        String k = String.valueOf(key);
        if (dict.map().has(k)) return _apkpyFromJson(dict.map().opt(k));
        return _apkpyDictGet(String.valueOf(dict), key);
    }
""",
    "_apkpyDictGetOr": """    private String _apkpyDictGetOr(ApkpyDict dict, String key, String fallback) {
        return dict.map().has(key) ? _apkpyFromJson(dict.map().opt(key)) : fallback;
    }
""",
    "_apkpyHasKey": """    private boolean _apkpyHasKey(ApkpyDict dict, String key) {
        return dict.map().has(String.valueOf(key));
    }
""",
    "_apkpyRawGet": """    private Object _apkpyRawGet(ApkpyDict dict, String key, Object fallback) {
        return dict.map().has(key) ? dict.map().opt(key) : fallback;
    }
""",
    "_apkpyRawOr": """    private Object _apkpyRawOr(ApkpyDict dict, String key, String fallback) {
        Object value = dict.map().opt(key);
        return value != null ? value : fallback;
    }
""",
    "_apkpyKeys": """    private org.json.JSONArray _apkpyKeys(ApkpyDict dict) {
        org.json.JSONArray keys = new org.json.JSONArray();
        java.util.Iterator<String> names = dict.map().keys();
        while (names.hasNext()) keys.put(names.next());
        return keys;
    }
""",
    "_apkpyLen": """    private int _apkpyLen(ApkpyDict dict) {
        return dict.map().length();
    }
""",
}


def list_java(package):
    """ApkpyList.java, shipped when a class uses it."""
    return """package %s;

import org.json.JSONArray;

/** A list local: real items, and the JSON text only when something reads it. */
public final class ApkpyList {
    private JSONArray items;
    private String text;

    public ApkpyList(JSONArray items) { this.items = items; }

    public ApkpyList(String text) { this.text = text; }

    public synchronized JSONArray items() {
        if (items == null) {
            try {
                items = new JSONArray(text == null ? "[]" : text);
            } catch (Exception e) {
                items = new JSONArray();
            }
        }
        return items;
    }

    public synchronized int size() { return items().length(); }

    public synchronized void add(Object value) {
        items().put(value);
        text = null;
    }

    public synchronized void changed() { text = null; }

    /** What a for walks: changing the list meanwhile does not move it. */
    public synchronized JSONArray copy() {
        JSONArray from = items();
        JSONArray out = new JSONArray();
        for (int i = 0; i < from.length(); i++) out.put(from.opt(i));
        return out;
    }

    @Override public synchronized String toString() {
        if (text == null && items != null) text = ApkpyValues.json(items);
        return text == null ? "null" : text;
    }
}
""" % package


def dict_java(package):
    """ApkpyDict.java, shipped when a class uses it."""
    return """package %s;

import org.json.JSONObject;

/** A dict local: real entries, and the JSON text only when something reads it. */
public final class ApkpyDict {
    private JSONObject map;
    private String text;

    public ApkpyDict(JSONObject map) { this.map = map; }

    public ApkpyDict(String text) { this.text = text; }

    public synchronized JSONObject map() {
        if (map == null) {
            try {
                map = new JSONObject(text == null ? "{}" : text);
            } catch (Exception e) {
                map = new JSONObject();
            }
        }
        return map;
    }

    public synchronized void changed() { text = null; }

    @Override public synchronized String toString() {
        if (text == null && map != null) text = ApkpyValues.json(map);
        return text == null ? "null" : text;
    }
}
""" % package


#: Helpers a value kept in a field or at the top of the file is read through:
#: (return type, its other parameters, their names).
_LIVE_READS = {
    "_apkpyLen": ("int", "", ""),
    "_apkpyListGet": ("String", ", String index", ", index"),
    "_apkpyListHas": ("boolean", ", String needle", ", needle"),
    "_apkpyItems": ("org.json.JSONArray", "", ""),
    "_jsonGet": ("String", ", String path", ", path"),
    "_apkpyDictGet": ("String", ", String key", ", key"),
    "_apkpyDictGetOr": ("String", ", String key, String fallback", ", key, fallback"),
    "_apkpyHasKey": ("boolean", ", String key", ", key"),
    "_apkpyRawGet": ("Object", ", String key, Object fallback", ", key, fallback"),
    "_apkpyRawOr": ("Object", ", String key, String fallback", ", key, fallback"),
    "_apkpyKeys": ("org.json.JSONArray", "", ""),
}

_FIELD_SET_ITEM = """    private void _apkpyFieldSetItem(String handle, String field, String key, Object value, int kind, boolean aug) {
        Object held = ApkpyObjects.container(handle, field);
        if (held instanceof ApkpyList) _apkpySetItem((ApkpyList) held, key, value, 1, aug);
        else if (held instanceof ApkpyDict) _apkpySetItem((ApkpyDict) held, key, value, 2, aug);
        else ApkpyObjects.set(handle, field, _apkpySetItem(String.valueOf(held), key, value, kind, aug));
    }
"""

_STRING = r'"(?:[^"\\\n]|\\.)*"'
_FIELD_READ = r'ApkpyObjects\.get\(String\.valueOf\(([\w$]+)\), "([\w$]+)"\)'
_STATE_READ = r'ApkpyReactiveState\.get\(("__apkpy_list_[\w$]+"), (%s)\)' % _STRING
# The compiler's own marks (the line each statement came from) sit between them.
_GAP = r'(?:\s|\x00apkpy-line:[^\x00]*\x00)*'
_FIELD_CHANGE = re.compile(
    r'(?P<d1>String )?(?P<t>_apkpy_t\d+) = ApkpyObjects\.get\(String\.valueOf\((?P<h>[\w$]+)\), '
    r'"(?P<f>[\w$]+)"\);(?P<gap>' + _GAP + r')(?P=t) = (?P<helper>_apkpyListAppend|_apkpySetItem)\('
    r'String\.valueOf\((?P=t)\), ')
_FIELD_STORE = (_GAP + r'(?P<d3>String )?(?P<o>_apkpy_o\d+) = ApkpyObjects\.set\(String\.valueOf\(%s\), '
                r'"%s", String\.valueOf\(%s\)\);')
_STATE_APPEND = re.compile(
    r'ApkpyReactiveState\.set\(("__apkpy_list_[\w$]+"), _apkpyListAppend\('
    r'String\.valueOf\(ApkpyReactiveState\.get\(\1, (%s)\)\), ' % _STRING)


# ------------------------------------------------------------- reading Java

def _blank(java):
    """The source with strings, comments and line marks turned to spaces."""
    blank = dead_methods._blank_literals(java)
    return dead_methods._LINE_MARK.sub(lambda m: " " * len(m.group(0)), blank)


def _closing(blank, opening):
    """Where the bracket opened at ``opening`` closes."""
    depth = 0
    for i in range(opening, len(blank)):
        c = blank[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _block_end(blank, pos):
    """Where the block holding ``pos`` closes."""
    depth = 0
    for i in range(pos, len(blank)):
        c = blank[i]
        if c == "{":
            depth += 1
        elif c == "}":
            if depth == 0:
                return i
            depth -= 1
    return len(blank)


def _statement_end(blank, pos):
    """The ``;`` ending the statement that ``pos`` is in."""
    depth = 0
    for i in range(pos, len(blank)):
        c = blank[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth == 0:
            return i
    return -1


def _before(blank, pos):
    """The last character before ``pos`` that is not a space."""
    i = pos - 1
    while i >= 0 and blank[i].isspace():
        i -= 1
    return blank[i] if i >= 0 else ""


def _word_before(blank, pos):
    match = re.search(r"([\w$>\]]+)\s+$", blank[max(0, pos - 60):pos])
    return match.group(1) if match else None


def _whole_call(blank, start, end, prefix):
    """The inside of ``prefix...)`` when that call is all of [start, end)."""
    if not blank.startswith(prefix, start):
        return None
    opening = start + len(prefix) - 1
    if _closing(blank, opening) != end - 1:
        return None
    return opening + 1, end - 1


def _arguments(blank, opening):
    """(start, end) of each argument of the call whose ( is at ``opening``."""
    close = _closing(blank, opening)
    spans, depth, start = [], 0, opening + 1
    for i in range(opening + 1, close):
        c = blank[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            spans.append((start, i))
            start = i + 1
    spans.append((start, close))
    return spans


def _loops(blank):
    """(start, end) of every loop body in a method."""
    spans = []
    for match in _LOOP.finditer(blank):
        at = match.end() - 1
        if blank[at] == "(":
            close = _closing(blank, at)
            if close < 0:
                continue
            at = close + 1
            while at < len(blank) and blank[at].isspace():
                at += 1
        if at < len(blank) and blank[at] == "{":
            end = _closing(blank, at)
            if end > 0:
                spans.append((at, end))
    return spans


# ------------------------------------------------------------ what a write is

def _long_write(java, blank, start, end):
    """The Java long a write stands for, as an edit, or None."""
    text = java[start:end].strip()
    literal = re.fullmatch(r'"(-?(?:0|[1-9]\d{0,17}))"', text)
    if literal:
        return [(start, end, literal.group(1) + "L")], False
    span = _whole_call(blank, start, end, "String.valueOf(")
    if span is None:
        return None
    inner = java[span[0]:span[1]]
    if re.fullmatch(r"_i_\d+", inner) or _LONG_MATH.match(inner):
        opening = blank.index("(", start)
        inner_ok = re.fullmatch(r"_i_\d+", inner) or \
            _closing(blank, blank.index("(", span[0])) == span[1] - 1
        if inner_ok:
            return [(start, opening + 1, ""), (end - 1, end, "")], True
    return None


def _double_write(java, blank, start, end):
    text = java[start:end].strip()
    literal = re.fullmatch(r'"(-?\d+\.\d+)"', text)
    if literal:
        number = float(literal.group(1))
        if repr(number) != literal.group(1):
            return None
        return [(start, end, repr(number))], False
    span = _whole_call(blank, start, end, "_apkpyFloat(")
    if span is None:
        return None
    return [(start, span[0], "("), (end - 1, end, ")")], True


def _container_write(java, blank, name, start, end):
    """("list"|"dict", grows, edits) of a write of a list or a dict, or None."""
    for kind, maker, cls in (("list", "_apkpyJsonArr(", "ApkpyList"),
                             ("dict", "_apkpyJsonObj(", "ApkpyDict")):
        # A literal is written as ApkpyValues.json(_apkpyJsonArr(...)): the
        # text keeps the .0 of a whole float, which org.json's toString() drops.
        if blank.startswith(_AS_JSON + maker, start):
            outer = start + len(_AS_JSON) - 1
            opening = outer + len(maker)
            close = _closing(blank, opening)
            if _closing(blank, outer) == close + 1 and not blank[close + 2:end].strip():
                return kind, False, [(start, outer + 1, "new %s(" % cls),
                                     (close + 1, end, ")")]
            return None
        if blank.startswith(maker, start):
            opening = start + len(maker) - 1
            close = _closing(blank, opening)
            if blank[close + 1:end].strip() == ".toString()":
                return kind, False, [(start, start, "new %s(" % cls),
                                     (close + 1, end, ")")]
            return None
    call = re.match(r"(%s)\(" % _NAME, blank[start:end])
    if call is None:
        return None
    helper = call.group(1)
    opening = start + call.end() - 1
    if _closing(blank, opening) != end - 1:
        return None
    args = _arguments(blank, opening)
    own = "String.valueOf(%s)" % name
    first = java[args[0][0]:args[0][1]].strip()
    if helper == "_apkpyListAppend" and first == own:
        return "list", True, "drop-target"
    if helper == "_apkpySetItem" and first == own and len(args) == 5:
        kind = java[args[3][0]:args[3][1]].strip()
        if kind in ("1", "2"):
            return ("list" if kind == "1" else "dict"), True, "drop-target"
        return None
    if helper in _LIST_WRITERS:
        return "list", False, [(start, start, "new ApkpyList("), (end, end, ")")]
    if helper == "_apkpyPop" and first == own and len(args) == 5 \
            and java[args[2][0]:args[2][1]].strip() == "false":
        return "any", False, "wrap"     # the list or the dict without the item
    if helper == "_apkpyDelItem" and first == own and len(args) == 3:
        kind = java[args[2][0]:args[2][1]].strip()
        if kind == "1":
            return "list", False, [(start, start, "new ApkpyList("), (end, end, ")")]
        if kind == "2":
            return "dict", False, [(start, start, "new ApkpyDict("), (end, end, ")")]
    return None


# --------------------------------------------------------------- one variable

def _occurrences(blank, name, start, end):
    """Each use of the variable in [start, end), or None if one can't be read."""
    found = []
    for match in re.finditer(r"(?<![\w$.])%s(?![\w$])" % re.escape(name), blank[start:end]):
        at = start + match.start()
        after = at + len(name)
        while after < end and blank[after].isspace():
            after += 1
        rest = blank[after:after + 3]
        if rest.startswith("("):
            continue                    # a method of the same name
        if rest.startswith("->") or rest.startswith(("++", "--")):
            return None
        if blank[max(0, at - 2):at] in ("++", "--"):
            return None
        if re.match(r"(?:[-+*/%&|^]|<<|>>>?)=", rest):
            return None
        word = _word_before(blank, at)
        if word is not None and word not in _NOT_A_DECLARATION:
            return None                 # declared again in an inner class
        is_write = rest.startswith("=") and not rest.startswith("==")
        found.append((at, is_write, after))
    return found


def _read_edits(java, blank, name, kind, at, helpers, declared):
    """How one read of the variable changes."""
    end = at + len(name)
    text_at = at - len(_AS_TEXT)
    wrapped = blank[max(0, text_at):at] == _AS_TEXT and blank[end:end + 1] == ")"
    if kind == "long":
        parse_at = text_at - len(_PARSE_LONG)
        if wrapped and blank[max(0, parse_at):text_at] == _PARSE_LONG \
                and blank[end + 1:end + 2] == ")":
            return [(parse_at, end + 2, name)]
        as_double = text_at - len(_PARSE_DOUBLE)
        if wrapped and blank[max(0, as_double):text_at] == _PARSE_DOUBLE \
                and blank[end + 1:end + 2] == ")":
            return [(as_double, end + 2, "((double) %s)" % name)]
        return [] if wrapped else [(at, end, "String.valueOf(%s)" % name)]
    if kind == "double":
        parse_at = text_at - len(_PARSE_DOUBLE)
        if wrapped and blank[max(0, parse_at):text_at] == _PARSE_DOUBLE \
                and blank[end + 1:end + 2] == ")":
            return [(parse_at, end + 2, name)]
        if wrapped:
            return [(text_at, end + 1, "_apkpyFloat(%s)" % name)]
        return [(at, end, "_apkpyFloat(%s)" % name)]
    if not wrapped:
        return [(at, end, "String.valueOf(%s)" % name)]
    table = _LIST_HELPERS if kind == "list" else _DICT_HELPERS
    call = re.search(r"(%s)\($" % _NAME, blank[max(0, text_at - 60):text_at])
    if call is None or blank[end + 1:end + 2] not in (",", ")"):
        return []
    helper = call.group(1)
    if helper not in table or any(need not in declared for need in table[helper]):
        return []
    if helper == "_apkpyItems":
        # Python's for sees a list change as it walks it; the text it walked
        # until now did not. A body that touches the list keeps the text.
        block_end = _block_end(blank, at)
        if re.search(r"(?<![\w$.])%s(?![\w$])" % re.escape(name), blank[end:block_end]):
            return []
    helpers.add(helper)
    return [(text_at, end + 1, name)]


def _convert(java, blank, match, loops, declared, uses):
    """The text with this one declaration given a type, or None."""
    name = match.group(1)
    decl = match.start()
    if _before(blank, decl) not in (";", "{", "}", ""):
        return None
    block_end = _block_end(blank, decl)
    uses_found = _occurrences(blank, name, match.end(1), block_end)
    if not uses_found:
        return None

    # The writes: the declaration's, then every assignment.
    writes = []
    if match.group(2) == "=":
        start = match.end()
        while blank[start].isspace():
            start += 1
        close = _statement_end(blank, start)
        if close < 0:
            return None
        writes.append((decl, start, close))
    for at, is_write, after in uses_found:
        if not is_write:
            continue
        previous = _before(blank, at)
        if previous not in (";", "{", "}", ")") and _word_before(blank, at) != "else":
            return None
        start = after + 1
        while blank[start].isspace():
            start += 1
        close = _statement_end(blank, start)
        if close < 0:
            return None
        writes.append((at, start, close))
    if not writes:
        return None
    in_loop = any(a < at < b for at, _s, _c in writes for a, b in loops)
    if not in_loop:
        return None

    plan = _plan(java, blank, name, decl, match.group(2) == "=", writes)
    if plan is None:
        return None
    kind, edits = plan

    helpers = set()
    for at, is_write, _after in uses_found:
        if is_write:
            continue
        edits.extend(_read_edits(java, blank, name, kind, at, helpers, declared))

    if kind in ("list", "dict"):
        # append and item assignment are real only with their typed version.
        table = _LIST_HELPERS if kind == "list" else _DICT_HELPERS
        for at, start, close in writes:
            if at == decl:
                continue
            call = re.match(r"(%s)\(" % _NAME, blank[start:close])
            if call and call.group(1) in ("_apkpyListAppend", "_apkpySetItem"):
                if any(need not in declared for need in table[call.group(1)]):
                    return None
    if kind == "long" and not any(
            java[e[0]:e[1]].startswith((_PARSE_LONG, _PARSE_DOUBLE)) for e in edits):
        return None
    if kind == "double" and "_apkpyFloat" not in declared:
        return None

    # Edits that overlap mean two readings of the same text: leave it.
    edits.sort()
    for (_a, b, _t), (c, _d, _u) in zip(edits, edits[1:]):
        if c < b:
            return None
    uses.setdefault(kind, set()).update(helpers)
    out = java
    for start, end, text in sorted(edits, reverse=True):
        out = out[:start] + text + out[end:]
    return out


def _plan(java, blank, name, decl_at, initialised, writes):
    """(kind, edits) for these writes, or None when they prove no one type."""
    for kind in ("long", "double"):
        reader = _long_write if kind == "long" else _double_write
        edits, computed = [], False
        for _at, start, close in writes:
            made = reader(java, blank, start, close)
            if made is None:
                break
            edits.extend(made[0])
            computed = computed or made[1]
        else:
            if not computed:
                return None
            edits.append((decl_at, decl_at + len("String"), kind))
            return kind, edits

    made_all = []
    for at, start, close in writes:
        made = _container_write(java, blank, name, start, close)
        if made is None:
            return None
        made_all.append((at, start, close, made))
    kinds = {made[0] for _a, _s, _c, made in made_all if made[0] != "any"}
    if len(kinds) != 1 or not any(made[1] for _a, _s, _c, made in made_all):
        return None
    kind = kinds.pop()
    cls = "ApkpyList" if kind == "list" else "ApkpyDict"
    edits = []
    for at, start, close, (_this, _growing, change) in made_all:
        if change == "drop-target":
            if initialised and at == decl_at:
                return None
            edits.append((at, start, ""))
        elif change == "wrap":
            edits.extend([(start, start, "new %s(" % cls), (close, close, ")")])
        else:
            edits.extend(change)
    edits.append((decl_at, decl_at + len("String"), cls))
    return kind, edits


# ------------------------------------------------------------------ one class

def _methods(blank):
    """(start, end) of each method body directly in the class."""
    spans, depth, start = [], 0, None
    for i, c in enumerate(blank):
        if c == "{":
            depth += 1
            if depth == 2:
                start = i
        elif c == "}":
            if depth == 2:
                head = blank[max(0, start - 240):start]
                head = re.split(r"[;{}]", head)[-1]
                if "(" in head and "=" not in head and not re.search(r"\b(class|interface|enum)\b", head):
                    spans.append((start, i + 1))
            depth -= 1
    return spans


def _tighten_method(text, declared, uses):
    """One method body, with every local that can be typed given its type."""
    blank = _blank(text)
    decls = list(_DECL.finditer(blank))
    for index in range(len(decls) - 1, -1, -1):
        # Each change moves what follows, so look for it again by its place
        # among the declarations of the text as it now is.
        blank = _blank(text)
        current = list(_DECL.finditer(blank))
        if index >= len(current):
            continue
        changed = _convert(text, blank, current[index], _loops(blank), declared, uses)
        if changed is not None:
            text = changed
    return text


def _read_live(java, used):
    """Item reads of a field or a top-level list go to the value it holds."""
    def field(match):
        used.add(match.group(1))
        return "%s(ApkpyObjects.live(String.valueOf(%s), \"%s\")" % (
            match.group(1), match.group(2), match.group(3))

    def state(match):
        used.add(match.group(1))
        return "%s(ApkpyReactiveState.live(%s, %s)" % (
            match.group(1), match.group(2), match.group(3))

    names = "|".join(sorted(_LIVE_READS))
    java = re.sub(r"\b(%s)\(String\.valueOf\(%s\)" % (names, _FIELD_READ), field, java)
    return re.sub(r"\b(%s)\(String\.valueOf\(%s\)" % (names, _STATE_READ), state, java)


def _change_fields(java, used):
    """self.items.append(v) and self.d[k] = v change the field in place."""
    position = 0
    while True:
        match = _FIELD_CHANGE.search(java, position)
        if match is None:
            return java
        position = match.end()
        blank = _blank(java)
        opening = match.end() - len("String.valueOf(%s), " % match.group("t")) - 1
        close = _closing(blank, opening)
        if close < 0 or blank[close + 1] != ";":
            continue
        store = re.compile(_FIELD_STORE % (re.escape(match.group("h")), re.escape(match.group("f")),
                                           re.escape(match.group("t")))).match(java, close + 2)
        if store is None:
            continue
        temp = re.escape(match.group("t"))
        block = java[match.start():_block_end(blank, match.start())]
        uses_of_temp = len(re.findall(r"(?<![\w$])%s(?![\w$])" % temp, block))
        inside = len(re.findall(r"(?<![\w$])%s(?![\w$])" % temp, java[match.end():close]))
        if uses_of_temp != 4 + inside:     # the temporary is read somewhere else
            continue
        owner = 'String.valueOf(%s), "%s"' % (match.group("h"), match.group("f"))
        rest = java[match.end():close]
        names = "|".join(sorted(_LIVE_READS))
        def to_live(found):
            used.add(found.group(1))
            return "%s(ApkpyObjects.live(%s)" % (found.group(1), owner)
        rest = re.sub(r"\b(%s)\(String\.valueOf\(%s\)" % (names, temp), to_live, rest)
        rest = re.sub(r"(?<![\w$])%s(?![\w$])" % temp, "ApkpyObjects.get(%s)" % owner, rest)
        if match.group("helper") == "_apkpyListAppend":
            used.add("_apkpyListAppend")
            change = "_apkpyListAppend(ApkpyObjects.list(%s), %s);" % (owner, rest)
        else:
            used.add("_apkpySetItem")
            used.add("field-set-item")
            change = "_apkpyFieldSetItem(%s, %s);" % (owner, rest)
        kept = "%s%s = String.valueOf(%s);" % (store.group("d3") or "", store.group("o"), match.group("h"))
        spaces = java[close + 2:store.start("o") - len(store.group("d3") or "")]
        new = match.group("gap") + change + spaces + kept
        java = java[:match.start()] + new + java[store.end():]
        position = match.start() + len(new)


def _change_state(java, used):
    """LIST.append(v), on a list at the top of the file."""
    position = 0
    while True:
        match = _STATE_APPEND.search(java, position)
        if match is None:
            return java
        position = match.end()
        blank = _blank(java)
        opening = java.index("_apkpyListAppend(", match.start()) + len("_apkpyListAppend")
        close = _closing(blank, opening)
        if close < 0 or java[close:close + 3] != "));":
            continue
        used.add("_apkpyListAppend")
        new = "_apkpyListAppend(ApkpyReactiveState.list(%s, %s), %s);" % (
            match.group(1), match.group(2), java[match.end():close])
        java = java[:match.start()] + new + java[close + 3:]
        position = match.start() + len(new)


_LIVE_NEEDS = ("_apkpyJsonOut", "_apkpyFromJson", "_apkpyListIndex", "_apkpyKeepNumber", "_apkpyRepr")


def _live_methods(used):
    """What a class that keeps lists in fields or at the top now calls."""
    out = []
    lists = {name for name in used if name in _LIST_METHODS}
    dicts = {name for name in used if name in _DICT_METHODS}
    if "field-set-item" in used:
        lists.add("_apkpySetItem")
        dicts.add("_apkpySetItem")
        out.append(_FIELD_SET_ITEM)
    for name in sorted(used & set(_LIVE_READS)):
        kind, params, args = _LIVE_READS[name]
        lines = ["    private %s %s(Object value%s) {" % (kind, name, params)]
        if name == "_apkpyItems":
            lines.append("        if (value instanceof ApkpyList) return ((ApkpyList) value).copy();")
        elif name in _LIST_METHODS:
            lists.add(name)
            lines.append("        if (value instanceof ApkpyList) return %s((ApkpyList) value%s);"
                         % (name, args))
        if name in _DICT_METHODS:
            dicts.add(name)
            lines.append("        if (value instanceof ApkpyDict) return %s((ApkpyDict) value%s);"
                         % (name, args))
        lines.append("        return %s(String.valueOf(value)%s);" % (name, args))
        lines.append("    }\n")
        out.append("\n".join(lines))
    return out, lists, dicts


def live_state(text):
    """ApkpyReactiveState, holding a top-level list as a real list."""
    text = text.replace(
        "    private ApkpyReactiveState() {",
        "    private static final ConcurrentHashMap<String, ApkpyList> LIVE =\n"
        "            new ConcurrentHashMap<>();\n\n"
        "    private ApkpyReactiveState() {", 1)
    text = text.replace(
        '        String safeFallback = fallback == null ? "" : fallback;',
        '        ApkpyList held = LIVE.get(key);\n'
        '        if (held != null) return held.toString();\n'
        '        String safeFallback = fallback == null ? "" : fallback;', 1)
    text = text.replace(
        '        VALUES.put(key, value == null ? "" : String.valueOf(value));',
        '        LIVE.remove(key);\n'
        '        VALUES.put(key, value == null ? "" : String.valueOf(value));', 1)
    return text.replace(
        "    public static synchronized String increment(",
        "    /** The value to read an item from: the list, or its text. */\n"
        "    public static Object live(String key, String fallback) {\n"
        "        ApkpyList held = LIVE.get(key);\n"
        "        return held != null ? held : get(key, fallback);\n"
        "    }\n\n"
        "    /** The list itself, to add to without writing its text again. */\n"
        "    public static synchronized ApkpyList list(String key, String fallback) {\n"
        "        ApkpyList held = LIVE.get(key);\n"
        "        if (held == null) {\n"
        "            held = new ApkpyList(get(key, fallback));\n"
        "            LIVE.put(key, held);\n"
        "        }\n"
        "        return held;\n"
        "    }\n\n"
        "    public static synchronized String increment(", 1)


def live_objects(text):
    """ApkpyObjects, holding a list or a dict field as the real thing."""
    text = text.replace("HashMap<String, HashMap<String, String>> FIELDS",
                        "HashMap<String, HashMap<String, Object>> FIELDS", 1)
    text = text.replace("new HashMap<String, String>());", "new HashMap<String, Object>());", 1)
    text = text.replace("HashMap<String, String> fields = FIELDS.get(handle);",
                        "HashMap<String, Object> fields = FIELDS.get(handle);")
    text = text.replace("        return fields.get(name);\n",
                        "        return String.valueOf(fields.get(name));\n", 1)
    return text.replace(
        "    public static synchronized boolean isInstance(",
        "    /** What the field holds, to read an item from. */\n"
        "    public static synchronized Object live(String handle, String name) {\n"
        "        get(handle, name);\n"
        "        return FIELDS.get(handle).get(name);\n"
        "    }\n\n"
        "    /** The field as a list, to add to without writing its text again. */\n"
        "    public static synchronized ApkpyList list(String handle, String name) {\n"
        "        Object held = live(handle, name);\n"
        "        if (held instanceof ApkpyList) return (ApkpyList) held;\n"
        "        ApkpyList made = new ApkpyList(String.valueOf(held));\n"
        "        FIELDS.get(handle).put(name, made);\n"
        "        return made;\n"
        "    }\n\n"
        "    /** The field as a list or a dict when it is one, or its text. */\n"
        "    public static synchronized Object container(String handle, String name) {\n"
        "        Object held = live(handle, name);\n"
        "        if (!(held instanceof String)) return held;\n"
        "        String text = ((String) held).trim();\n"
        "        Object made = text.startsWith(\"[\") ? new ApkpyList(text)\n"
        "                : text.startsWith(\"{\") ? new ApkpyDict(text) : held;\n"
        "        FIELDS.get(handle).put(name, made);\n"
        "        return made;\n"
        "    }\n\n"
        "    public static synchronized boolean isInstance(", 1)


def uses_live(java):
    return re.search(r"\bApkpy(?:Objects|ReactiveState)\.(?:live|list|container)\(", java) is not None


def tighten(java):
    """The class with its locals typed, and the typed helpers it now calls."""
    # A test reading how a line is translated reads it before this pass.
    if dead_methods._KEEP_ALL[0]:
        return java
    declared = set(re.findall(r"^    (?:private|public|protected)[^\n=]*?\b(%s)\(" % _NAME, java, re.M))
    live_used = set()
    if all(name in declared for name in _LIVE_NEEDS):
        java = _change_fields(java, live_used)
        java = _change_state(java, live_used)
        if live_used or "ApkpyObjects.get(" in java or "__apkpy_list_" in java:
            java = _read_live(java, live_used)
    if not _WORTH_A_LOOK.search(java) and not live_used:
        return java
    blank = _blank(java)
    uses = {}
    out, last = [], 0
    for start, end in _methods(blank):
        body = java[start:end]
        if _WORTH_A_LOOK.search(body) and _LOOP.search(body):
            out.append(java[last:start])
            out.append(_tighten_method(body, declared, uses))
            last = end
    if not uses and not live_used:
        return java
    out.append(java[last:])
    result = "".join(out)
    live, lists, dicts = _live_methods(live_used)
    methods = list(live)
    for name in sorted(set(uses.get("list", ())) | lists):
        methods.append(_LIST_METHODS[name])
    for name in sorted(set(uses.get("dict", ())) | dicts):
        methods.append(_DICT_METHODS[name])
    if not methods:
        return result
    end = _blank(result).rindex("}")
    return result[:end] + "\n" + "\n".join(methods) + result[end:]


def uses_list(java):
    return re.search(r"\bApkpyList\b", java) is not None


def uses_dict(java):
    return re.search(r"\bApkpyDict\b", java) is not None
