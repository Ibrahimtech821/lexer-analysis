"""Member 2: declarations (Program, ClassDecl, members, fields, methods,
modifiers, types, parameters).

Recursive descent, predictive, no backtracking.
"""

from phase2.parser import current, advance, check, expect, report_syntax_error, synchronize
from phase2.parse_tree import make_node, make_leaf, add_child
from phase1.words import TYPE_TOKENS

# The lexer's TYPE_TOKENS also contains CLASS and VOID, which are not valid
# declaration types here, so remove them for this file only.
TYPE_TOKENS = TYPE_TOKENS - {"CLASS", "VOID"}

# ---------------------------------------------------------------------------
# TOKEN NAMES (confirmed against symbols.py and words.py)
# ---------------------------------------------------------------------------
T_CLASS = "CLASS"
T_IDENT = "IDENTIFIER"
T_LCUR = "LCUR"
T_RCUR = "RCUR"
T_LPAR = "LPAR"
T_RPAR = "RPAR"
T_LSQB = "LSQU"
T_RSQB = "RSQU"
T_COMMA = "COMMA"
T_SEMI = "SEMICOLON"
T_ASSIGN = "ASSIGN"
T_VOID = "VOID"
T_MAIN = "MAIN"
MODIFIER_TOKENS = {"PUBLIC", "PRIVATE", "STATIC"}

# ---------------------------------------------------------------------------
# Cross-file functions. Real ones are used when the files exist, otherwise
# temporary stubs so you are never blocked.
# ---------------------------------------------------------------------------
try:
    from phase2.stmts import parse_block
except ImportError:
    def parse_block():
        """TEMP STUB: swallows a balanced { ... } as a Block node."""
        node = make_node("Block")
        if not check(T_LCUR):
            report_syntax_error("{")
            return node
        depth = 0
        while current() is not None:
            tok = advance()
            add_child(node, make_leaf(tok))
            if tok.token == T_LCUR:
                depth += 1
            elif tok.token == T_RCUR:
                depth -= 1
                if depth == 0:
                    break
        return node

try:
    from phase2.exprs import parse_expression
except ImportError:
    def parse_expression():
        """TEMP STUB: swallows one token as an Expression node."""
        node = make_node("Expression")
        if current() is None:
            report_syntax_error("expression")
        else:
            add_child(node, make_leaf(advance()))
        return node


# ---------------------------------------------------------------------------
# Small rules
# ---------------------------------------------------------------------------
def parse_modifiers():
    """Modifiers -> { PUBLIC | PRIVATE | STATIC }   (zero or more, any order)"""
    node = make_node("Modifiers")
    while current() is not None and current().token in MODIFIER_TOKENS:
        add_child(node, make_leaf(advance()))
    return node


def parse_type():
    """Type -> (INT|LONG|FLOAT|DOUBLE|BOOLEAN_TYPE|CHAR|STRING_TYPE) [ '[' ']' ]
    Returns None (without consuming) if the current token is not a type."""
    tok = current()
    if tok is None or tok.token not in TYPE_TOKENS:
        report_syntax_error("type")
        return None
    node = make_node("Type")
    add_child(node, make_leaf(advance()))
    if check(T_LSQB):
        add_child(node, make_leaf(advance()))
        add_child(node, expect(T_RSQB))
    return node


def parse_return_type():
    """ReturnType -> VOID | Type"""
    node = make_node("ReturnType")
    if check(T_VOID):
        add_child(node, make_leaf(advance()))
        return node
    typ = parse_type()
    if typ is None:
        return None
    add_child(node, typ)
    return node


def parse_method_name():
    """MethodName -> IDENTIFIER | MAIN"""
    if check(T_IDENT) or check(T_MAIN):
        node = make_node("MethodName")
        add_child(node, make_leaf(advance()))
        return node
    report_syntax_error("identifier")
    return None


def parse_param():
    """Param -> Type IDENTIFIER"""
    node = make_node("Param")
    typ = parse_type()
    if typ is None:
        return None
    add_child(node, typ)
    add_child(node, expect(T_IDENT, "identifier"))
    return node


def parse_param_list():
    """ParamList -> empty | Param { ',' Param }"""
    node = make_node("ParamList")
    if check(T_RPAR) or current() is None:
        return node
    add_child(node, parse_param())
    while check(T_COMMA):
        add_child(node, make_leaf(advance()))
        before = current()
        param = parse_param()
        if param is None:
            # bad parameter: stop here so the caller can look for ')'
            if current() is before and current() is not None \
                    and not check(T_RPAR) and not check(T_LCUR):
                advance()
            break
        add_child(node, param)
    return node


# ---------------------------------------------------------------------------
# Members
# ---------------------------------------------------------------------------
def parse_member():
    """Member -> FieldDecl | MethodDecl

    Both begin with: Modifiers (Type | VOID) Name. The token after the name
    decides: '(' means method, '=' or ';' means field.
    Returns the node, or None if the member was too broken to build.
    """
    mods = parse_modifiers()

    is_void = check(T_VOID)
    ret = parse_return_type()          # handles VOID or a Type
    if ret is None:
        synchronize()
        return None

    name = parse_method_name()
    if name is None:
        synchronize()
        return None

    # ---- method ----
    if check(T_LPAR):
        node = make_node("MethodDecl")
        add_child(node, mods)
        add_child(node, ret)
        add_child(node, name)
        add_child(node, make_leaf(advance()))        # (
        add_child(node, parse_param_list())
        add_child(node, expect(T_RPAR))
        add_child(node, parse_block())
        return node

    # ---- field ----
    if is_void:
        report_syntax_error("(")          # a field cannot be void
        synchronize()
        return None

    name["label"] = "FieldName"           # it is a field, not a method
    node = make_node("FieldDecl")
    add_child(node, mods)
    add_child(node, ret["children"][0])   # the Type node itself
    add_child(node, name)
    if check(T_ASSIGN):
        add_child(node, make_leaf(advance()))
        add_child(node, parse_expression())
        add_child(node, expect(T_SEMI))
    elif check(T_SEMI):
        add_child(node, make_leaf(advance()))
    else:
        report_syntax_error("( or = or ;")
        synchronize()
    return node


def parse_member_list():
    """MemberList -> { Member }   (stops at '}' or end of file)"""
    node = make_node("MemberList")
    while current() is not None and not check(T_RCUR):
        before = current()
        add_child(node, parse_member())
        if current() is before:        # no progress: force one token forward
            advance()
    return node


# ---------------------------------------------------------------------------
# Class and Program
# ---------------------------------------------------------------------------
def parse_class_decl():
    """ClassDecl -> CLASS IDENTIFIER '{' MemberList '}'"""
    node = make_node("ClassDecl")
    add_child(node, expect(T_CLASS, "class"))
    add_child(node, expect(T_IDENT, "identifier"))
    add_child(node, expect(T_LCUR))
    add_child(node, parse_member_list())
    add_child(node, expect(T_RCUR))
    return node


def parse_program():
    """Program -> ClassDecl { ClassDecl }   (entry point of the parser)"""
    node = make_node("Program")
    if current() is None:
        report_syntax_error("class")
        return node
    while current() is not None:
        before = current()
        if check(T_CLASS):
            add_child(node, parse_class_decl())
        else:
            report_syntax_error("class")
            synchronize()
        if current() is before:        # no progress: force one token forward
            advance()
    return node