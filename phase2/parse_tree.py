def make_node(label, children=None, token=None):
    """Creates a parse tree node as a dictionary."""
    return {
        "label": label,
        "children": list(children) if children is not None else [],
        "token": token,
        "type": None,
        "symbol_entry": None,
    }


def make_leaf(token):
    """Creates a leaf node from a Phase 1 Token."""
    if token is None:
        return None
    return make_node(token.token, token=token)


def make_error_node(message):
    """Creates a parse tree error node so errors appear visibly in the tree."""
    node = make_node("ERROR")
    node["error"] = message
    return node


def add_child(parent, child):
    """Attaches a child node to parent (ignoring None)."""
    if parent is not None and child is not None:
        parent["children"].append(child)


def format_tree(node, indent=0):
    """Returns the parse tree as an indented multi-line string."""
    if node is None:
        return ""
    prefix = "  " * indent
    if node.get("error"):
        single_line = node["error"].replace("\n", " | ")
        lines = [f"{prefix}[ERROR] {single_line}"]
    elif node["token"] is not None:
        lines = [f"{prefix}{node['label']} ({node['token'].lexeme})"]
    else:
        lines = [f"{prefix}{node['label']}"]
    for child in node["children"]:
        child_text = format_tree(child, indent + 1)
        if child_text:
            lines.append(child_text)
    return "\n".join(lines)


def print_tree(node):
    """Prints the formatted parse tree."""
    print(format_tree(node))
