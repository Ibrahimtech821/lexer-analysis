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


RULE_SOURCE_FILE = {
    "Program": "phase2/decls.py",
    "ClassDecl": "phase2/decls.py",
    "MemberList": "phase2/decls.py",
    "FieldDecl": "phase2/decls.py",
    "MethodDecl": "phase2/decls.py",
    "Modifiers": "phase2/decls.py",
    "Type": "phase2/decls.py",
    "ReturnType": "phase2/decls.py",
    "MethodName": "phase2/decls.py",
    "FieldName": "phase2/decls.py",
    "ParamList": "phase2/decls.py",
    "Param": "phase2/decls.py",
    "Block": "phase2/stmts.py",
    "StatementList": "phase2/stmts.py",
    "LocalDecl": "phase2/stmts.py",
    "IfStmt": "phase2/stmts.py",
    "WhileStmt": "phase2/stmts.py",
    "ForStmt": "phase2/stmts.py",
    "ForInit": "phase2/stmts.py",
    "ForCondition": "phase2/stmts.py",
    "ForUpdate": "phase2/stmts.py",
    "ReturnStmt": "phase2/stmts.py",
    "BreakStmt": "phase2/stmts.py",
    "ContinueStmt": "phase2/stmts.py",
    "EmptyStmt": "phase2/stmts.py",
    "ExpressionStmt": "phase2/stmts.py",
    "Expression": "phase2/exprs.py",
    "Assignment": "phase2/exprs.py",
    "LogicalOr": "phase2/exprs.py",
    "LogicalAnd": "phase2/exprs.py",
    "Equality": "phase2/exprs.py",
    "Relational": "phase2/exprs.py",
    "Additive": "phase2/exprs.py",
    "Multiplicative": "phase2/exprs.py",
    "Unary": "phase2/exprs.py",
    "Postfix": "phase2/exprs.py",
    "Primary": "phase2/exprs.py",
    "NewExpr": "phase2/exprs.py",
    "ArgList": "phase2/exprs.py",
}


def extract_grammar_rules(node):
    """Returns deduplicated [Grammar Rule, Defined In] rows actually used in the parse tree."""
    rows = []
    seen = set()

    def walk(cur):
        if cur is None or cur.get("error") or cur.get("is_error_container"):
            return
        if cur.get("token") is not None:
            return
        label = cur["label"]
        children = [ch for ch in cur.get("children", []) if not ch.get("error") and not ch.get("is_error_container")]
        if children:
            rhs = " ".join(ch["token"].lexeme if ch.get("token") is not None and ch["label"] not in ("IDENTIFIER", "NUMBER", "STRING", "BOOLEAN", "NULL") else ch["label"] for ch in children)
        else:
            rhs = "ε"
        rule = f"{label} -> {rhs}"
        if rule not in seen:
            seen.add(rule)
            rows.append([rule, RULE_SOURCE_FILE.get(label, "phase2/")])
        for ch in cur.get("children", []):
            walk(ch)

    walk(node)
    return rows
