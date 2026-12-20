"""Member 4: expressions (precedence levels, unary, postfix, primary, argument lists).

Recursive descent, predictive, no backtracking, no left recursion.
"""

from phase2.parser import current, advance, check, expect, report_syntax_error
from phase2.parse_tree import make_node, make_leaf, add_child
from phase1.words import TYPE_TOKENS

ASSIGN_TOKENS = {
    "ASSIGN",
    "ADDASSIGN",
    "SUBASSIGN",
    "MULASSIGN",
    "DIVASSIGN",
    "MODASSIGN",
}

PRIMARY_LEAF_TOKENS = {"NUMBER", "STRING", "BOOLEAN", "NULL", "IDENTIFIER"}
NEW_TYPE_TOKENS = TYPE_TOKENS - {"CLASS", "VOID"}


def parse_expression():
    """Expression -> Assignment"""
    node = make_node("Expression")
    add_child(node, parse_assignment())
    return node


def parse_assignment():
    """Assignment -> LogicalOr [ ('=' | '+=' | '-=' | '*=' | '/=' | '%=') Assignment ]"""
    left = parse_logical_or()
    tok = current()
    if tok is not None and tok.token in ASSIGN_TOKENS:
        node = make_node("Assignment")
        add_child(node, left)
        add_child(node, make_leaf(advance()))
        add_child(node, parse_assignment())
        return node
    return left


def _parse_binary(label, parse_operand, match_fn):
    """Parses a left-associative binary operator level without left recursion."""
    left = parse_operand()
    if not match_fn():
        return left
    node = make_node(label)
    add_child(node, left)
    while match_fn():
        add_child(node, make_leaf(advance()))
        add_child(node, parse_operand())
    return node


def parse_logical_or():
    """LogicalOr -> LogicalAnd { '||' LogicalAnd }"""
    return _parse_binary("LogicalOr", parse_logical_and, lambda: check("LOGOP", "||"))


def parse_logical_and():
    """LogicalAnd -> Equality { '&&' Equality }"""
    return _parse_binary("LogicalAnd", parse_equality, lambda: check("LOGOP", "&&"))


def parse_equality():
    """Equality -> Relational { ('==' | '!=') Relational }"""
    return _parse_binary(
        "Equality",
        parse_relational,
        lambda: check("LOGOP", "==") or check("LOGOP", "!="),
    )


def parse_relational():
    """Relational -> Additive { ('<' | '>' | '<=' | '>=') Additive }"""
    return _parse_binary(
        "Relational",
        parse_additive,
        lambda: (
            check("LOGOP", "<")
            or check("LOGOP", ">")
            or check("LOGOP", "<=")
            or check("LOGOP", ">=")
        ),
    )


def parse_additive():
    """Additive -> Multiplicative { ('+' | '-') Multiplicative }"""
    return _parse_binary(
        "Additive",
        parse_multiplicative,
        lambda: check("MATHOP", "+") or check("MATHOP", "-"),
    )


def parse_multiplicative():
    """Multiplicative -> Unary { ('*' | '/' | '%') Unary }"""
    return _parse_binary(
        "Multiplicative",
        parse_unary,
        lambda: check("MATHOP", "*") or check("MATHOP", "/") or check("MATHOP", "%"),
    )


def parse_unary():
    """Unary -> ('!' | '-' | '++' | '--') Unary | Postfix"""
    if check("LOGOP", "!") or check("MATHOP", "-") or check("INC") or check("DEC"):
        node = make_node("Unary")
        add_child(node, make_leaf(advance()))
        add_child(node, parse_unary())
        return node
    return parse_postfix()


def parse_postfix():
    """Postfix -> Primary { '[' Expression ']' | '(' ArgList ')' | '.' IDENTIFIER | '++' | '--' }"""
    base = parse_primary()
    if base is None or base.get("error"):
        return base

    node = None
    while check("LSQU") or check("LPAR") or check("DOT") or check("INC") or check("DEC"):
        if node is None:
            node = make_node("Postfix")
            add_child(node, base)

        if check("LSQU"):
            add_child(node, make_leaf(advance()))
            add_child(node, parse_expression())
            add_child(node, expect("RSQU"))
        elif check("LPAR"):
            add_child(node, make_leaf(advance()))
            add_child(node, parse_arg_list())
            add_child(node, expect("RPAR"))
        elif check("DOT"):
            add_child(node, make_leaf(advance()))
            add_child(node, expect("IDENTIFIER", "identifier"))
        else:
            add_child(node, make_leaf(advance()))

    return node if node is not None else base


def parse_primary():
    """Primary -> NUMBER | STRING | BOOLEAN | NULL | IDENTIFIER | '(' Expression ')' | NewExpr"""
    tok = current()
    if tok is None:
        return report_syntax_error("expression")

    if tok.token in PRIMARY_LEAF_TOKENS:
        return make_leaf(advance())

    if check("LPAR"):
        node = make_node("Primary")
        add_child(node, make_leaf(advance()))
        add_child(node, parse_expression())
        add_child(node, expect("RPAR"))
        return node

    if check("NEW"):
        return parse_new_expression()

    return report_syntax_error("expression")


def parse_new_expression():
    """NewExpr -> 'new' ( IDENTIFIER '(' ArgList ')' | (Type | IDENTIFIER) '[' Expression ']' )"""
    node = make_node("NewExpr")
    add_child(node, make_leaf(advance()))  # new

    tok = current()
    if tok is not None and tok.token in NEW_TYPE_TOKENS:
        add_child(node, make_leaf(advance()))
        add_child(node, expect("LSQU"))
        add_child(node, parse_expression())
        add_child(node, expect("RSQU"))
        return node

    add_child(node, expect("IDENTIFIER", "identifier"))
    if check("LSQU"):
        add_child(node, make_leaf(advance()))
        add_child(node, parse_expression())
        add_child(node, expect("RSQU"))
    else:
        add_child(node, expect("LPAR"))
        add_child(node, parse_arg_list())
        add_child(node, expect("RPAR"))
    return node


def parse_arg_list():
    """ArgList -> empty | Expression { ',' Expression }"""
    node = make_node("ArgList")
    if check("RPAR") or current() is None:
        return node

    add_child(node, parse_expression())
    while check("COMMA"):
        add_child(node, make_leaf(advance()))
        if check("RPAR") or current() is None:
            add_child(node, report_syntax_error("expression"))
            break
        add_child(node, parse_expression())
    return node
