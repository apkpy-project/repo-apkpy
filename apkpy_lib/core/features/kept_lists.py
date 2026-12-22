"""The rows of a list, across a rotation.

Android builds the Activity again when the phone turns, and onCreate fills
each list with the rows the source starts with: a row the person had removed
came back, and rows added went away, while the app's own variables carried on.

The rows go from the old Activity to the new one through the object Android
hands over for exactly this (onRetainCustomNonConfigurationInstance). Not the
saved-state Bundle: a long list would not fit in it and the app would crash.
They are put back last in onCreate, so what on_mount or the top of the file
wrote there is not counted twice. Only lists the app changes pay for this.

on_mount runs again in the new Activity, and what it fetched from the network
arrives after that. If its first append_items or prepend_items after a
rotation brings only rows the list already has, it is that same load again,
and it is dropped (SEEN_AGAIN).
"""

BODY_KEYS = ("true_body", "false_body", "body", "handler", "final")
CHANGES = frozenset((
    "comp_set_items", "comp_append_items", "comp_prepend_items", "comp_stream_item",
    "comp_update_item", "comp_remove_item", "comp_merge_items", "comp_feed_rollback",
))
KINDS = ("virtual_collection", "list_view")


def _changed(commands, found):
    for command in commands or []:
        if not isinstance(command, dict):
            continue
        if command.get("type") in CHANGES:
            found.add(command.get("py_var"))
        for key in BODY_KEYS:
            _changed(command.get(key), found)


def targets(components, functions, module_commands=None):
    """The lists of this screen whose rows the app changes, or a swipe can."""
    found = set()
    _changed(module_commands, found)
    for info in (functions or {}).values():
        _changed(info.get("cmds") if isinstance(info, dict) else info, found)
    return [c for c in components if c.get("comp_type") in KINDS
            and (c.get("_gestures") or (c.get("_py_var") and c.get("_py_var") in found))]


SEEN_AGAIN = '''
    private final java.util.HashSet<String> _apkpyHandedBack = new java.util.HashSet<>();

    private boolean _apkpySeenAgain(String list, java.util.List<String> rows, java.util.List<String> kept) {
        return _apkpyHandedBack.remove(list) && !rows.isEmpty() && kept.containsAll(rows);
    }
'''


def reloads(owner, comp):
    """on_mount can bring this list's first rows again after a rotation."""
    mount = owner.lifecycle_info.get('on_mount')
    return bool(mount and mount in owner.functions_map
                and comp.get('comp_type') == 'virtual_collection'
                and any(kept is comp for kept in owner.kept_lists))


def guard_append(lines, indent, jv, start):
    """After the rows were added at `start`."""
    lines.append(f'{indent}if (_apkpySeenAgain("{jv}", {jv}_items.subList({start}, {jv}_items.size()), '
                 f'{jv}_items.subList(0, {start}))) {jv}_items.subList({start}, {jv}_items.size()).clear();')


def guard_prepend(lines, indent, jv, page):
    lines.append(f'{indent}if (_apkpySeenAgain("{jv}", {page}, {jv}_items)) {page}.clear();')


def members(comps, scroll, mutated, searched, paginated, reloading=()):
    """The two methods of the Activity."""
    lines = [
        "",
        "    @SuppressWarnings(\"deprecation\")",
        "    @Override public Object onRetainCustomNonConfigurationInstance() {",
        "        java.util.HashMap<String, Object> _kept = new java.util.HashMap<>();",
    ]
    for comp in comps:
        jv = comp["_java_var"]
        lines.append(f'        _kept.put("{jv}", new java.util.ArrayList<>({jv}_items));')
        if comp.get("_py_var") in searched:
            lines.append(f'        _kept.put("{jv}:all", new java.util.ArrayList<>({jv}_src));')
        if paginated(comp):
            lines.append(f'        _kept.put("{jv}:more", {jv}HasMore);')
        if comp.get("comp_type") == "virtual_collection" and comp.get("_py_var") in mutated:
            lines.append(f'        _kept.put("{jv}:undo", new java.util.LinkedHashMap<>({jv}Optimistic));')
            lines.append(f'        _kept.put("{jv}:undoKeys", new java.util.LinkedHashMap<>({jv}OptimisticKeys));')
    lines += [
        "        return _kept;",
        "    }",
        "",
        "    @SuppressWarnings({\"unchecked\", \"deprecation\"})",
        "    private void _apkpyRestoreLists() {",
        "        Object _last = getLastCustomNonConfigurationInstance();",
        "        if (!(_last instanceof java.util.HashMap)) return;",
        "        java.util.HashMap<String, Object> _kept = (java.util.HashMap<String, Object>) _last;",
    ]
    for comp in comps:
        jv = comp["_java_var"]
        lines.append(f'        if (_kept.containsKey("{jv}")) {{')
        lines.append(f"            {jv}_items.clear();")
        lines.append(f'            {jv}_items.addAll((java.util.ArrayList<String>) _kept.get("{jv}"));')
        if comp.get("_py_var") in searched:
            lines.append(f"            {jv}_src.clear();")
            lines.append(f'            {jv}_src.addAll((java.util.ArrayList<String>) _kept.get("{jv}:all"));')
        if paginated(comp):
            lines.append(f'            {jv}HasMore = Boolean.TRUE.equals(_kept.get("{jv}:more"));')
        if comp.get("comp_type") == "virtual_collection" and comp.get("_py_var") in mutated:
            lines.append(f"            {jv}Optimistic.clear();")
            lines.append(f'            {jv}Optimistic.putAll((java.util.LinkedHashMap<String, '
                         f'java.util.ArrayList<String>>) _kept.get("{jv}:undo"));')
            lines.append(f"            {jv}OptimisticKeys.clear();")
            lines.append(f'            {jv}OptimisticKeys.putAll((java.util.LinkedHashMap<String, '
                         f'String>) _kept.get("{jv}:undoKeys"));')
        if comp.get("comp_type") == "list_view" and scroll:
            lines.append(f"            update{jv[0].upper()}{jv[1:]}List();")
        else:
            lines.append(f"            {jv}Adapter.notifyDataSetChanged();")
        if jv in reloading:
            lines.append(f'            _apkpyHandedBack.add("{jv}");')
        lines.append("        }")
    lines += ["    }", ""]
    if reloading:
        lines += SEEN_AGAIN.splitlines()
    return lines
