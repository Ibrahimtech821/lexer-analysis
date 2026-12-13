

sem_errors = []
all_scopes = []
current_scope = None


def report_error(line, column, message):
    """Appends a formatted semantic error message to sem_errors."""
    sem_errors.append(f"Semantic Error at line {line}, column {column}: {message}")


def make_entry(name, kind, type_name, line, column, scope_name=None, param_types=None, return_type=None):
    """Creates one symbol table entry card."""
    if scope_name is None and current_scope is not None:
        scope_name = current_scope["name"]
    return {
        "name": name,
        "kind": kind,
        "type": type_name,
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
    global current_scope
    sem_errors.clear()
    all_scopes.clear()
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


def declare(entry):
    """Adds entry to the current scope.

    If the name already exists in the current scope, does not overwrite it
    and returns the existing entry so the caller can report redeclaration.
    """
    if current_scope is None:
        init_symtab()
    if entry["scope"] is None:
        entry["scope"] = current_scope["name"]

    existing = lookup_current(entry["name"])
    if existing is not None:
        return existing

    current_scope["entries"][entry["name"]] = entry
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
        lines.append(f"  {'Name':<15} {'Kind':<12} {'Type':<10} {'Line':<6}")
        for entry in scope["entries"].values():
            line_text = f"  {entry['name']:<15} {entry['kind']:<12} {entry['type']:<10} {entry['line']:<6}"
            if entry["kind"] == "method":
                line_text += f" params: {entry['param_types']}  return: {entry['return_type']}"
            lines.append(line_text)
        lines.append("")
    return "\n".join(lines).rstrip()


def dump_symbol_table():
    """Prints every scope from all_scopes."""
    print(format_symbol_table())
