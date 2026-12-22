

sem_errors = []
all_scopes = []
current_scope = None
_entry_counter = 0


def report_error(line, column, message):
    """Appends a formatted semantic error message to sem_errors."""
    sem_errors.append(f"Semantic Error at line {line}, column {column}: {message}")


def make_entry(name, kind, type_name, line, column, scope_name=None, param_types=None, return_type=None, value="-"):
    """Creates one symbol table entry card."""
    if scope_name is None and current_scope is not None:
        scope_name = current_scope["name"]
    return {
        "id": None,
        "name": name,
        "kind": kind,
        "type": type_name,
        "value": value if value is not None else "-",
        "line": line,
        "column": column,
        "scope": scope_name,
        "param_types": list(param_types) if param_types is not None else [],
        "return_type": return_type,
    }


def make_scope(name, parent=None):
    """Creates one scope box with a name, parent link, and entries dict."""
    return {
        "name": name,
        "parent": parent,
        "entries": {},
    }


def init_symtab():
    """Resets symbol table and errors, then opens the global scope."""
    global current_scope, _entry_counter
    sem_errors.clear()
    all_scopes.clear()
    _entry_counter = 0
    current_scope = make_scope("global", parent=None)
    all_scopes.append(current_scope)
    return current_scope


def enter_scope(name):
    """Opens a new scope linked to current_scope and saves it in all_scopes."""
    global current_scope
    if current_scope is None:
        init_symtab()
    new_scope = make_scope(name, parent=current_scope)
    all_scopes.append(new_scope)
    current_scope = new_scope
    return new_scope


def exit_scope():
    """Returns to the parent scope."""
    global current_scope
    if current_scope is not None and current_scope["parent"] is not None:
        current_scope = current_scope["parent"]
    return current_scope


def lookup_current(name):
    """Searches only the current scope for name."""
    if current_scope is None:
        return None
    return current_scope["entries"].get(name)


def _enrich_phase1_symbol_table(entry):
    """Updates the existing Phase 1 symbol table entry with semantic info (type, kind, scope)."""
    try:
        from phase1.words import symbol_table as phase1_symtab
    except ImportError:
        return

    pos_str = f"{entry['line']}, {entry['column']}"
    target = None
    for row in phase1_symtab:
        if row["lexeme"] == entry["name"] and row["pos"] == pos_str:
            target = row
            break
    if target is None:
        for row in phase1_symtab:
            if row["lexeme"] == entry["name"] and row.get("type", "-") == "-":
                target = row
                break

    if target is not None:
        target["type"] = entry["type"]
        target["value"] = entry.get("value", "-")
        target["kind"] = entry["kind"]
        target["scope"] = entry["scope"]
    else:
        phase1_symtab.append({
            "lexeme": entry["name"],
            "type": entry["type"],
            "value": entry.get("value", "-"),
            "pos": pos_str,
            "kind": entry["kind"],
            "scope": entry["scope"],
        })


def update_entry_value(entry, value):
    """Updates an entry's value in both Phase 3 symtab and the enriched Phase 1 table."""
    if entry is None or value is None or value == "-":
        return
    entry["value"] = value
    _enrich_phase1_symbol_table(entry)


def declare(entry):
    """Adds entry to the current scope and enriches the Phase 1 symbol table with its type.

    If the name already exists in the current scope, does not overwrite it
    and returns the existing entry so the caller can report redeclaration.
    """
    global _entry_counter
    if current_scope is None:
        init_symtab()
    if entry["scope"] is None:
        entry["scope"] = current_scope["name"]

    existing = lookup_current(entry["name"])
    if existing is not None:
        return existing

    _entry_counter += 1
    entry["id"] = f"sym#{_entry_counter}"
    current_scope["entries"][entry["name"]] = entry
    _enrich_phase1_symbol_table(entry)
    return None


def lookup(name):
    """Searches current scope, then parent scopes up to global."""
    scope = current_scope
    while scope is not None:
        if name in scope["entries"]:
            return scope["entries"][name]
        scope = scope["parent"]
    return None


def format_symbol_table():
    """Formats every scope (including closed ones) for display."""
    lines = []
    for scope in all_scopes:
        parent_name = scope["parent"]["name"] if scope["parent"] is not None else "none"
        lines.append(f"Scope: {scope['name']} (parent: {parent_name})")
        lines.append(f"  {'ID':<7} {'Name':<15} {'Kind':<12} {'Type':<10} {'Value':<12} {'Line':<6}")
        for entry in scope["entries"].values():
            eid = entry.get("id") or "-"
            val = entry.get("value", "-")
            line_text = f"  {eid:<7} {entry['name']:<15} {entry['kind']:<12} {entry['type']:<10} {val:<12} {entry['line']:<6}"
            if entry["kind"] == "method":
                line_text += f" params: {entry['param_types']}  return: {entry['return_type']}"
            lines.append(line_text)
        lines.append("")
    return "\n".join(lines).rstrip()


def dump_symbol_table():
    """Prints every scope from all_scopes."""
    print(format_symbol_table())
