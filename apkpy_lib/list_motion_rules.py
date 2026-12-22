"""How the rows of a list arrive and leave: the numbers both sides read.

    virtual_collection(items, row=song_row, appear="rise", stagger=40)

The rows on screen arrive one after the other when the list first has rows.
After that, a row added arrives, a row removed fades, and the rows around it
close the gap, in that order: what leaves, then what moves, then what arrives.
The Previewer (features/list_motion.py) and the phone (ApkpyItemMotion,
core/features/list_motion.py) take their times and distances from here.
"""

from . import animate_rules, motion

# What a row is like before it arrives: (dp below its place, its size).
APPEARS = {
    "fade": (0.0, 1.0),
    "rise": (16.0, 1.0),
    "scale": (0.0, 0.92),
}

STAGGER_MS = 40
MAX_STAGGER_MS = 200
# Past this many rows the rest arrive with the last: a long page of rows must
# not keep anybody waiting for the bottom of it.
STAGGERED_ROWS = 10

ARRIVE_MOMENTS = 1.5
LEAVE_MOMENTS = 0.8
MOVE_MOMENTS = 1.0
ARRIVE_CURVE = "emphasized_decelerate"
LEAVE_CURVE = "emphasized_accelerate"
MOVE_CURVE = "standard"


def parse(appear, stagger, line=0):
    """(the word, the ms between rows), or (None, 0) for a list that does not move."""
    if appear is None:
        if stagger is not None:
            animate_rules.refuse(
                "stagger= is the time between rows arriving, so it needs appear=.",
                "stagger=%r" % (stagger,), line,
                suggestions=['virtual_collection(items, appear="rise", stagger=%s)' % (stagger,)])
        return None, 0
    if appear not in APPEARS:
        animate_rules.refuse(
            "appear=%r is not a way for a row to arrive." % (appear,),
            "appear=%r" % (appear,), line,
            suggestions=['appear="%s"' % name for name in sorted(APPEARS)])
    if stagger is None:
        return appear, STAGGER_MS
    if isinstance(stagger, bool) or not isinstance(stagger, (int, float)) \
            or not 0 <= stagger <= MAX_STAGGER_MS:
        animate_rules.refuse(
            "stagger= is a number of milliseconds from 0 to %d." % MAX_STAGGER_MS,
            "stagger=%r" % (stagger,), line,
            suggestions=['virtual_collection(items, appear="%s", stagger=40)' % appear])
    return appear, int(stagger)


def times(preset=None):
    """(ms to arrive, ms to leave, ms to close the gap) in this Theme(motion=)."""
    base = motion.duration("visibility", preset)
    return (int(round(base * ARRIVE_MOMENTS)), int(round(base * LEAVE_MOMENTS)),
            int(round(base * MOVE_MOMENTS)))


def delay(order, stagger):
    """How long the row that is `order`-th to arrive waits for the ones before it."""
    return min(order, STAGGERED_ROWS - 1) * stagger


def starts(leaving, moving, leave_ms, move_ms):
    """(when the gap starts closing, when the rows arrive): one after the other."""
    move_at = leave_ms if leaving else 0
    return move_at, move_at + (move_ms if moving else 0)


def keys_of(items, key="id"):
    """A name for each row that survives a change: its id, or what it holds.
    The second of two identical rows is a different row."""
    seen, names = {}, []
    for item in items:
        name = item.get(key) if isinstance(item, dict) else None
        name = repr(item) if name is None else "%s:%r" % (key, name)
        count = seen.get(name, 0)
        seen[name] = count + 1
        names.append((name, count))
    return names


def plan(before, after):
    """What a change did to the rows: {"leaving", "moved", "arriving", "staying"}.

    `before` and `after` are the names of the rows in order. moved holds the
    rows that are in both and changed place, by their name.
    """
    was = {name: index for index, name in enumerate(before)}
    now = {name: index for index, name in enumerate(after)}
    return {
        "leaving": [name for name in before if name not in now],
        "arriving": [name for name in after if name not in was],
        "moved": [name for name in after if name in was and was[name] != now[name]],
        "staying": [name for name in after if name in was and was[name] == now[name]],
    }
