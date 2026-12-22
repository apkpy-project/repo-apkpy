"""comp.disable() and comp.enable() -- the Android side.

    send.disable()          # until the form is filled in
    send.enable()

A disabled component does not answer taps, and neither does anything inside
it: setEnabled(false) on the view and on every view under it. It is drawn as
its ``:disabled`` block says (state_rules.py): the background and border come
from the item ``android:state_enabled="false"`` of its drawable (translate.py
writes it), the text colour and the opacity from here. Without a block it is
drawn at 38% opacity, Material's disabled, as the Previewer draws it.
"""

import ast

from ... import state_rules as _rules

METHODS = ("enable", "disable")


def is_call(reader, func):
    """`comp.enable()` / `comp.disable()` on a component (made above or below)."""
    return (isinstance(func, ast.Attribute) and func.attr in METHODS
            and isinstance(func.value, ast.Name)
            and (func.value.id in getattr(reader, "component_vars", {})
                 or func.value.id in getattr(reader, "component_names_ahead", ())))


def parse(reader, call, func):
    if call.args or call.keywords:
        from ...diagnostics import ApkpyError
        raise ApkpyError(
            '%s.%s() takes nothing.' % (func.value.id, func.attr),
            code='U2052',
            title='enable() and disable() take nothing',
            cause='A component is enabled or it is not; what it looks like while '
                  'disabled is its :disabled block in the stylesheet.',
            expected='%s.%s()' % (func.value.id, func.attr),
            received='%s.%s(...)' % (func.value.id, func.attr),
            suggestions=['%s.disable()' % func.value.id,
                         '#%s:disabled { opacity: 0.5; }' % func.value.id],
            docs='https://repo-apkpy.pages.dev/reference/motion/',
            line=getattr(call, 'lineno', 0),
        )
    return {"type": "comp_enabled", "py_var": func.value.id, "on": func.attr == "enable"}


def java(indent, cmd, jv):
    return ["%s_apkpyEnable(R.id.%s, %s);" % (indent, jv, "true" if cmd["on"] else "false")]


def targets(cmd_lists):
    """The py_vars disable()/enable() name anywhere in these command lists."""
    found = []

    def walk(cmds):
        for command in cmds or []:
            if not isinstance(command, dict):
                if isinstance(command, (list, tuple)):
                    walk(command)
                continue
            if command.get('type') == 'comp_enabled' and command['py_var'] not in found:
                found.append(command['py_var'])
            for value in command.values():
                if isinstance(value, list):
                    walk(value)
    for cmds in cmd_lists:
        walk(cmds)
    return found


def method_java(views):
    """_apkpyEnable for this Activity. `views` is [(java id, opacity while
    disabled or None to leave it, text colour while disabled or None)].

    A themed button or field has disabled colours of its own, and they would
    be faded a second time: while disabled it keeps its enabled ones, so what
    shows is the :disabled block or the 38%, as in the Previewer."""
    lines = [
        "",
        "    private final java.util.WeakHashMap<View, Object[]> _apkpyEnabledLook ="
        " new java.util.WeakHashMap<>();",
        "",
        "    private void _apkpyEnable(int id, boolean on) {",
        "        View v = findViewById(id);",
        "        if (v == null) return;",
        "        _apkpyEnableTree(v, on);",
        "        if (on) return;",
        "        float dim = %sf;" % _rules.DISABLED_OPACITY,
        "        String text = null;",
    ]
    for jv, opacity, text in views:
        parts = []
        if opacity != _rules.DISABLED_OPACITY:
            parts.append("dim = %sf;" % (-1.0 if opacity is None else opacity))
        if text:
            parts.append('text = "%s";' % text)
        if parts:
            lines.append("        if (id == R.id.%s) { %s }" % (jv, " ".join(parts)))
    lines += [
        "        if (dim >= 0f) v.setAlpha(dim);",
        "        if (text != null && v instanceof TextView) {",
        "            ((TextView) v).setTextColor(android.graphics.Color.parseColor(text));",
        "        }",
        "    }",
        "",
        "    private void _apkpyEnableTree(View v, boolean on) {",
        "        if (!on && !_apkpyEnabledLook.containsKey(v)) {",
        "            android.content.res.ColorStateList tint = v.getBackgroundTintList();",
        "            android.content.res.ColorStateList ink = v instanceof TextView"
        " ? ((TextView) v).getTextColors() : null;",
        "            _apkpyEnabledLook.put(v, new Object[]{v.getAlpha(), ink, tint});",
        "            int[] enabled = {android.R.attr.state_enabled};",
        "            if (tint != null && tint.isStateful()) {",
        "                v.setBackgroundTintList(android.content.res.ColorStateList.valueOf(",
        "                        tint.getColorForState(enabled, tint.getDefaultColor())));",
        "            }",
        "            if (ink != null && ink.isStateful()) {",
        "                ((TextView) v).setTextColor(ink.getColorForState(enabled, ink.getDefaultColor()));",
        "            }",
        "        }",
        "        v.setEnabled(on);",
        "        if (on) {",
        "            Object[] look = _apkpyEnabledLook.remove(v);",
        "            if (look != null) {",
        "                v.setAlpha((Float) look[0]);",
        "                if (look[1] != null) {",
        "                    ((TextView) v).setTextColor((android.content.res.ColorStateList) look[1]);",
        "                }",
        "                if (look[2] != null) {",
        "                    v.setBackgroundTintList((android.content.res.ColorStateList) look[2]);",
        "                }",
        "            }",
        "        }",
        "        if (v instanceof android.view.ViewGroup) {",
        "            android.view.ViewGroup group = (android.view.ViewGroup) v;",
        "            for (int i = 0; i < group.getChildCount(); i++) _apkpyEnableTree(group.getChildAt(i), on);",
        "        }",
        "    }",
    ]
    return lines


def disabled_look(styles, comp):
    """(opacity, text colour or None) of a component while disabled."""
    kind = comp.get('comp_type')
    comp_id = comp.get('id')
    block = _rules.block(styles, kind, comp_id, "disabled")
    return _rules.disabled_opacity(styles, kind, comp_id), block.get('color')
