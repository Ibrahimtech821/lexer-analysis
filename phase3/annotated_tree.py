"""Member 4: printing for Phase 3 (annotated parse tree and error list).

Nodes are dictionaries: {"label", "children", "token"}.
The analyzer adds node["type"] and node["symbol_entry"].
"""

import re


def _entry_value(entry, key):
    """Reads a field from an entry that is either a dict or an object."""
    if isinstance(entry, dict):
        return entry.get(key)
    return getattr(entry, key, None)


def _entry_text(entry):
    name = _entry_value(entry, "name")
    scope = _entry_value(entry, "scope")
    line = _entry_value(entry, "line")
    return f"-> symtab: {name} @ {scope}, line {line}"


def _label(node):
    """One line of text for a node, with its type and symbol link."""
    text = node["label"]
    if node.get("token") is not None:
        text += f" ({node['token'].lexeme})"
    notes = []
    if node.get("type") is not None:
        notes.append(f"type={node['type']}")
    if node.get("symbol_entry") is not None:
        notes.append(_entry_text(node["symbol_entry"]))
    if notes:
        text += " [" + ", ".join(notes) + "]"
    return text


def format_annotated_tree(node, prefix="", is_last=True, is_root=True):
    """Returns the annotated tree as text, drawn with |- and '- lines."""
    if node is None:
        return ""
    if is_root:
        lines = [_label(node)]
        child_prefix = ""
    else:
        connector = "'- " if is_last else "|- "
        lines = [prefix + connector + _label(node)]
        child_prefix = prefix + ("   " if is_last else "|  ")
    children = [c for c in node["children"] if c is not None]
    for i, child in enumerate(children):
        lines.append(
            format_annotated_tree(child, child_prefix, i == len(children) - 1, False)
        )
    return "\n".join(lines)


def print_annotated_tree(node):
    print(format_annotated_tree(node))


_POSITION = re.compile(r"line (\d+)(?:, column (\d+))?")


def _sort_key(message):
    """Sorts errors by line, then column, taken from the message text."""
    match = _POSITION.search(str(message))
    if not match:
        return (10 ** 9, 0)
    return (int(match.group(1)), int(match.group(2) or 0))


def print_errors(errors):
    """Prints all semantic errors, sorted by line."""
    for err in sorted(errors, key=_sort_key):
        print(err)