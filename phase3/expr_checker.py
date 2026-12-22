"""Member 2: Expressions and Types (The Calculator).

Determines the type of any expression node in the Phase 2 parse tree and
checks type compatibility. Never declares names; only calls symtab.lookup().
"""

try:
    from phase3.symtab import lookup, report_error
except ImportError:
    from symtab import lookup, report_error

ERROR_TYPE = "ERROR"
NUMERIC_TYPES = {"int", "float"}
LOGICAL_OPS = {"&&", "||"}
EQUALITY_OPS = {"==", "!="}
RELATIONAL_OPS = {"<", ">", "<=", ">="}
MATH_OPS = {"+", "-", "*", "/", "%"}


def _set_type(node, type_name, symbol_entry=None, val=None):
    """Stores computed semantic type, optional value, and symbol entry on a tree node."""
    if node is not None:
        node["type"] = type_name
        if val is not None:
            node["val"] = val
        if symbol_entry is not None:
            node["symbol_entry"] = symbol_entry
    return type_name


def _parse_val(val_str):
    """Converts a stored value string back to a Python int/float/bool for evaluation."""
    if val_str is None or val_str == "-":
        return None
    if isinstance(val_str, (int, float, bool)):
        return val_str
    s = str(val_str).strip()
    if s == "true":
        return True
    if s == "false":
        return False
    try:
        return float(s) if "." in s else int(s)
    except ValueError:
        return s


def _format_val(val):
    """Formats a computed Python value cleanly for display (Java-style booleans)."""
    if val is None:
        return None
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float):
        return f"{val:g}"
    return str(val)


def _eval_binary_val(lexeme, left_val, right_val, result_type):
    """Evaluates a binary expression value bottom-up if both operand values are known."""
    lv = _parse_val(left_val)
    rv = _parse_val(right_val)
    if lv is None or rv is None:
        return None
    try:
        if lexeme == "+":
            return _format_val(lv + rv)
        if lexeme == "-":
            return _format_val(lv - rv)
        if lexeme == "*":
            return _format_val(lv * rv)
        if lexeme == "/":
            if rv == 0:
                return None
            return _format_val(int(lv / rv) if result_type == "int" else lv / rv)
        if lexeme == "%":
            if rv == 0:
                return None
            return _format_val(lv % rv)
        if lexeme == "<":
            return _format_val(lv < rv)
        if lexeme == ">":
            return _format_val(lv > rv)
        if lexeme == "<=":
            return _format_val(lv <= rv)
        if lexeme == ">=":
            return _format_val(lv >= rv)
        if lexeme == "==":
            return _format_val(lv == rv)
        if lexeme == "!=":
            return _format_val(lv != rv)
        if lexeme == "&&":
            return _format_val(bool(lv) and bool(rv))
        if lexeme == "||":
            return _format_val(bool(lv) or bool(rv))
    except Exception:
        return None
    return None


def _token_pos(token_or_node, default_line=1, default_col=1):
    """Extracts (line, column) from a Token or parse-tree node."""
    if token_or_node is None:
        return default_line, default_col
    if isinstance(token_or_node, dict):
        tok = token_or_node.get("token")
        if tok is not None:
            return tok.line, tok.column
        for child in token_or_node.get("children", []):
            line, col = _token_pos(child, 0, 0)
            if line:
                return line, col
        return default_line, default_col
    return token_or_node.line, token_or_node.column


# SDD: E -> NUMBER | STRING | BOOLEAN
#      E.type = int (no '.') or float (has '.'); String ("...") or char ('...'); boolean
def type_of_literal(token):
    """Returns the semantic type of a literal Phase 1 Token (or leaf node)."""
    if isinstance(token, dict):
        token = token.get("token")
    if token is None:
        return ERROR_TYPE

    tok_type = token.token
    if tok_type == "NUMBER":
        return "float" if "." in token.lexeme else "int"
    if tok_type == "STRING":
        return "char" if token.lexeme.startswith("'") else "String"
    if tok_type == "BOOLEAN":
        return "boolean"
    if tok_type == "NULL":
        return "null"
    return ERROR_TYPE


# SDD: E -> ID
#      E.type = lookup(ID).type; error if not found
def type_of_identifier(name_or_node, line=1, column=1):
    """Looks up an identifier in the symbol table and returns its type."""
    node = name_or_node if isinstance(name_or_node, dict) else None
    if node is not None:
        tok = node.get("token")
        if tok is None:
            return _set_type(node, ERROR_TYPE)
        name = tok.lexeme
        line, column = tok.line, tok.column
    else:
        name = name_or_node

    entry = lookup(name)
    if entry is None:
        report_error(line, column, f"Undeclared variable '{name}'.")
        return _set_type(node, ERROR_TYPE)

    val = entry.get("value")
    return _set_type(node, entry["type"], symbol_entry=entry, val=val if val and val != "-" else None)


# SDD: is_compatible(target, source)
#      Same type OK; int -> float widening OK; ERROR propagates silently
def is_compatible(target, source):
    """Returns True if source can be assigned/passed to target."""
    if target == ERROR_TYPE or source == ERROR_TYPE:
        return True
    if target == source:
        return True
    if target == "float" and source == "int":
        return True
    return False


# SDD: E -> E1 MATHOP E2 | E1 LOGOP E2
#      MATHOP: both numeric, float if either is float else int
#      LOGOP (&& ||): both boolean -> boolean; (< > <= >=): both numeric -> boolean; (== !=): compatible -> boolean
def type_of_binary(op, left_type, right_type, line=1, column=1):
    """Computes the result type of a binary operation, or ERROR on mismatch."""
    if left_type == ERROR_TYPE or right_type == ERROR_TYPE:
        return ERROR_TYPE

    if isinstance(op, dict):
        op = op.get("token")
    if hasattr(op, "lexeme"):
        lexeme = op.lexeme
        line, column = op.line, op.column
    else:
        lexeme = str(op)

    if lexeme in MATH_OPS:
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            return "float" if "float" in (left_type, right_type) else "int"
        report_error(
            line,
            column,
            f"Operator '{lexeme}' requires numeric operands, found '{left_type}' and '{right_type}'.",
        )
        return ERROR_TYPE

    if lexeme in LOGICAL_OPS:
        if left_type == "boolean" and right_type == "boolean":
            return "boolean"
        report_error(
            line,
            column,
            f"Operator '{lexeme}' requires boolean operands, found '{left_type}' and '{right_type}'.",
        )
        return ERROR_TYPE

    if lexeme in RELATIONAL_OPS:
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            return "boolean"
        report_error(
            line,
            column,
            f"Operator '{lexeme}' requires numeric operands, found '{left_type}' and '{right_type}'.",
        )
        return ERROR_TYPE

    if lexeme in EQUALITY_OPS:
        if (
            left_type != "void"
            and right_type != "void"
            and (is_compatible(left_type, right_type) or is_compatible(right_type, left_type))
        ):
            return "boolean"
        report_error(
            line,
            column,
            f"Incompatible operands '{left_type}' and '{right_type}' for '{lexeme}'.",
        )
        return ERROR_TYPE

    report_error(line, column, f"Unknown binary operator '{lexeme}'.")
    return ERROR_TYPE


# SDD: E -> ID ( args )
#      method exists; arg count and types match; E.type = return_type
def check_call(name, arg_types, line=1, column=1, node=None):
    """Validates a method call's existence, argument count, and argument types."""
    entry = lookup(name)
    if entry is None:
        report_error(line, column, f"Undeclared method '{name}'.")
        return ERROR_TYPE

    if entry["kind"] != "method":
        report_error(line, column, f"'{name}' is not a method.")
        return ERROR_TYPE

    if node is not None:
        node["symbol_entry"] = entry

    expected = entry["param_types"]
    if len(arg_types) != len(expected):
        report_error(
            line,
            column,
            f"Method '{name}' expects {len(expected)} argument(s), got {len(arg_types)}.",
        )
        return ERROR_TYPE

    for idx, (param_t, arg_t) in enumerate(zip(expected, arg_types), start=1):
        if not is_compatible(param_t, arg_t):
            report_error(
                line,
                column,
                f"Argument {idx} of '{name}': expected '{param_t}', got '{arg_t}'.",
            )
            return ERROR_TYPE

    return entry["return_type"] or entry["type"]


# SDD: E -> Arr [ Idx ]
#      Arr.type must be T[], Idx.type must be int; E.type = T
def check_array_index(arr_type, idx_type, line=1, column=1):
    """Validates array indexing and returns the element type."""
    if arr_type == ERROR_TYPE or idx_type == ERROR_TYPE:
        return ERROR_TYPE

    if not arr_type.endswith("[]"):
        report_error(line, column, f"Cannot index non-array type '{arr_type}'.")
        return ERROR_TYPE

    if idx_type != "int":
        report_error(line, column, f"Array index must be 'int', got '{idx_type}'.")
        return ERROR_TYPE

    return arr_type[:-2]


def _check_assignment(node):
    """Evaluates an Assignment node: lhs (= | += | -= | *= | /= | %=) rhs."""
    children = node["children"]
    if len(children) < 3:
        return _set_type(node, ERROR_TYPE)

    lhs_node, op_node, rhs_node = children[0], children[1], children[2]
    lhs_t = check_expression(lhs_node)
    rhs_t = check_expression(rhs_node)
    op_tok = op_node["token"]
    line, col = op_tok.line, op_tok.column

    if lhs_t == ERROR_TYPE or rhs_t == ERROR_TYPE:
        return _set_type(node, ERROR_TYPE)

    effective_rhs = rhs_t
    if op_tok.lexeme != "=":
        effective_rhs = type_of_binary(op_tok.lexeme[0], lhs_t, rhs_t, line, col)
        if effective_rhs == ERROR_TYPE:
            return _set_type(node, ERROR_TYPE)

    if not is_compatible(lhs_t, effective_rhs):
        report_error(
            line,
            col,
            f"Type mismatch: cannot assign '{effective_rhs}' to '{lhs_t}'.",
        )
        return _set_type(node, ERROR_TYPE)

    return _set_type(node, lhs_t)


def _check_unary(node):
    """Evaluates a Unary node: ('!' | '-' | '++' | '--') operand."""
    children = node["children"]
    if len(children) < 2:
        return _set_type(node, ERROR_TYPE)

    op_tok = children[0]["token"]
    operand_t = check_expression(children[1])
    operand_v = _parse_val(children[1].get("val"))
    if operand_t == ERROR_TYPE:
        return _set_type(node, ERROR_TYPE)

    if op_tok.lexeme == "!":
        if operand_t == "boolean":
            val = _format_val(not operand_v) if isinstance(operand_v, bool) else None
            return _set_type(node, "boolean", val=val)
        report_error(op_tok.line, op_tok.column, f"Operator '!' requires 'boolean', got '{operand_t}'.")
        return _set_type(node, ERROR_TYPE)

    if operand_t in NUMERIC_TYPES:
        val = None
        if isinstance(operand_v, (int, float)) and not isinstance(operand_v, bool):
            if op_tok.lexeme == "-":
                val = _format_val(-operand_v)
            elif op_tok.lexeme == "++":
                val = _format_val(operand_v + 1)
            elif op_tok.lexeme == "--":
                val = _format_val(operand_v - 1)
        return _set_type(node, operand_t, val=val)
    report_error(
        op_tok.line,
        op_tok.column,
        f"Operator '{op_tok.lexeme}' requires numeric operand, got '{operand_t}'.",
    )
    return _set_type(node, ERROR_TYPE)


def _collect_arg_types(arg_list_node):
    """Evaluates every expression inside an ArgList node and returns their types."""
    if arg_list_node is None:
        return []
    return [
        check_expression(child)
        for child in arg_list_node.get("children", [])
        if child["label"] != "COMMA"
    ]


def _check_postfix(node):
    """Evaluates a Postfix node: calls, array indexing, member access, ++/--."""
    children = node["children"]
    if not children:
        return _set_type(node, ERROR_TYPE)

    base = children[0]
    i = 1

    # Direct method call: IDENTIFIER '(' ArgList ')'
    if (
        i + 2 < len(children)
        and children[i]["label"] == "LPAR"
        and base.get("token") is not None
        and base["token"].token == "IDENTIFIER"
    ):
        tok = base["token"]
        arg_types = _collect_arg_types(children[i + 1])
        cur_t = check_call(tok.lexeme, arg_types, tok.line, tok.column, node=base)
        _set_type(base, cur_t)
        i += 3
    else:
        cur_t = check_expression(base)

    while i < len(children):
        suffix = children[i]
        label = suffix["label"]

        if label == "LSQU" and i + 2 < len(children):
            idx_t = check_expression(children[i + 1])
            line, col = _token_pos(suffix)
            cur_t = check_array_index(cur_t, idx_t, line, col)
            i += 3
        elif label == "LPAR" and i + 2 < len(children):
            _collect_arg_types(children[i + 1])
            i += 3
        elif label == "DOT" and i + 1 < len(children):
            i += 2
        elif label in ("INC", "DEC"):
            if cur_t != ERROR_TYPE and cur_t not in NUMERIC_TYPES:
                line, col = _token_pos(suffix)
                report_error(line, col, f"Operator '{suffix['token'].lexeme}' requires numeric operand, got '{cur_t}'.")
                cur_t = ERROR_TYPE
            i += 1
        else:
            i += 1

    return _set_type(node, cur_t)


def _check_new_expr(node):
    """Evaluates a NewExpr node: new Type[expr] or new ClassName(args)."""
    children = node["children"]
    if len(children) < 4:
        return _set_type(node, ERROR_TYPE)

    target_tok = children[1].get("token")
    if target_tok is None:
        return _set_type(node, ERROR_TYPE)

    if children[2]["label"] == "LSQU":
        idx_t = check_expression(children[3])
        if idx_t != ERROR_TYPE and idx_t != "int":
            line, col = _token_pos(children[3])
            report_error(line, col, f"Array size must be 'int', got '{idx_t}'.")
            return _set_type(node, ERROR_TYPE)
        return _set_type(node, f"{target_tok.lexeme}[]")

    if children[2]["label"] == "LPAR":
        _collect_arg_types(children[3])
        entry = lookup(target_tok.lexeme)
        if entry is None:
            report_error(target_tok.line, target_tok.column, f"Undeclared class '{target_tok.lexeme}'.")
            return _set_type(node, ERROR_TYPE)
        return _set_type(node, target_tok.lexeme, symbol_entry=entry)

    return _set_type(node, ERROR_TYPE)


def check_expression(node):
    """Evaluates any Phase 2 expression subtree, sets node['type'], and returns the type."""
    if node is None:
        return ERROR_TYPE

    label = node["label"]

    if node.get("token") is not None:
        if label == "IDENTIFIER":
            return type_of_identifier(node)
        lit_t = type_of_literal(node["token"])
        return _set_type(node, lit_t, val=node["token"].lexeme)

    if label == "Expression":
        if not node["children"]:
            return _set_type(node, ERROR_TYPE)
        child = node["children"][0]
        res = check_expression(child)
        return _set_type(node, res, symbol_entry=child.get("symbol_entry"), val=child.get("val"))

    if label == "Primary":
        if len(node["children"]) >= 2:
            inner = node["children"][1]
            res = check_expression(inner)
            return _set_type(node, res, val=inner.get("val"))
        return _set_type(node, ERROR_TYPE)

    if label == "Assignment":
        return _check_assignment(node)

    if label in ("LogicalOr", "LogicalAnd", "Equality", "Relational", "Additive", "Multiplicative"):
        children = node["children"]
        if not children:
            return _set_type(node, ERROR_TYPE)
        acc = check_expression(children[0])
        acc_val = children[0].get("val")
        for idx in range(1, len(children) - 1, 2):
            op_node = children[idx]
            rhs_t = check_expression(children[idx + 1])
            rhs_val = children[idx + 1].get("val")
            acc = type_of_binary(op_node["token"], acc, rhs_t)
            if acc != ERROR_TYPE:
                acc_val = _eval_binary_val(op_node["token"].lexeme, acc_val, rhs_val, acc)
            else:
                acc_val = None
        return _set_type(node, acc, val=acc_val)

    if label == "Unary":
        return _check_unary(node)

    if label == "Postfix":
        return _check_postfix(node)

    if label == "NewExpr":
        return _check_new_expr(node)

    return _set_type(node, ERROR_TYPE)
