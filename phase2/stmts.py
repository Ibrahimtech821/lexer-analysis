from phase2.parser import current, advance, check, expect, report_syntax_error, synchronize, SYNC_TOKENS
from phase2.parse_tree import make_node, make_leaf, add_child
from phase1.words import TYPE_TOKENS

try:
    from phase2.exprs import parse_expression
except ImportError:
    def parse_expression():
        """Temporary expression parser until Member 4 provides exprs.py."""
        node = make_node("Expression")
        if current() is None:
            report_syntax_error("expression")
            return node

        depth = 0
        while current() is not None:
            tok = current()
            if tok.token == "LPAR":
                depth += 1
            elif tok.token == "RPAR":
                if depth == 0:
                    break
                depth -= 1
            elif tok.token == "LCUR" and depth == 0:
                break
            elif tok.token in ("SEMICOLON", "RCUR") and depth == 0:
                break
            add_child(node, make_leaf(advance()))

            # Stop an expression before an else keyword.
            if check("ELSE"):
                break
        return node


T_LCUR = "LCUR"
T_RCUR = "RCUR"
T_LPAR = "LPAR"
T_RPAR = "RPAR"
T_SEMI = "SEMICOLON"
T_COMMA = "COMMA"
LOCAL_TYPE_TOKENS = TYPE_TOKENS - {"CLASS", "VOID"}


def _has_error(node):
    """Returns True if node is an error node or contains an error node directly."""
    if node is None:
        return False
    if node.get("error"):
        return True
    return any(_has_error(child) for child in node.get("children", []))


def _recover_to_sync():
    """Calls synchronize() only when not already sitting on a statement boundary token."""
    tok = current()
    if tok is not None and tok.token not in SYNC_TOKENS:
        synchronize()


def parse_block():
    """Block -> '{' StatementList '}'"""
    node = make_node("Block")
    add_child(node, expect(T_LCUR))
    add_child(node, parse_statement_list())
    add_child(node, expect(T_RCUR))
    return node


def parse_statement_list():
    """StatementList -> { Statement }"""
    node = make_node("StatementList")
    while current() is not None and not check(T_RCUR):
        before = current()
        add_child(node, parse_statement())
        if current() is before:
            advance()
    return node


def parse_local_decl():
    """LocalDecl -> Type IDENTIFIER [ '=' Expression ] ';'"""
    node = make_node("LocalDecl")

    typ = make_node("Type")
    add_child(typ, make_leaf(advance()))
    if check("LSQU"):
        add_child(typ, make_leaf(advance()))
        add_child(typ, expect("RSQU"))
    add_child(node, typ)

    id_node = expect("IDENTIFIER", "identifier")
    add_child(node, id_node)
    if _has_error(id_node) and not check("ASSIGN") and not check(T_SEMI):
        _recover_to_sync()
        return node
    if check("ASSIGN"):
        add_child(node, make_leaf(advance()))
        expr = parse_expression()
        add_child(node, expr)
        if _has_error(expr):
            _recover_to_sync()
            return node
    semi = expect(T_SEMI)
    add_child(node, semi)
    if _has_error(semi):
        _recover_to_sync()
    return node


def parse_if_statement():
    """IfStmt -> IF '(' Expression ')' Statement [ ELSE Statement ]"""
    node = make_node("IfStmt")
    add_child(node, make_leaf(advance()))
    add_child(node, expect(T_LPAR))
    add_child(node, parse_expression())
    add_child(node, expect(T_RPAR))
    add_child(node, parse_statement())

    if check("ELSE"):
        add_child(node, make_leaf(advance()))
        add_child(node, parse_statement())
    return node


def parse_while_statement():
    """WhileStmt -> WHILE '(' Expression ')' Statement"""
    node = make_node("WhileStmt")
    add_child(node, make_leaf(advance()))
    add_child(node, expect(T_LPAR))
    add_child(node, parse_expression())
    add_child(node, expect(T_RPAR))
    add_child(node, parse_statement())
    return node


def parse_for_local_init():
    """ForInit -> Type IDENTIFIER [ '=' Expression ] (without the clause ';')."""
    node = make_node("ForInit")
    typ = make_node("Type")
    add_child(typ, make_leaf(advance()))
    if check("LSQU"):
        add_child(typ, make_leaf(advance()))
        add_child(typ, expect("RSQU"))
    add_child(node, typ)
    add_child(node, expect("IDENTIFIER", "identifier"))
    if check("ASSIGN"):
        add_child(node, make_leaf(advance()))
        add_child(node, parse_expression())
    return node


def parse_for_statement():
    """ForStmt -> FOR '(' [ForInit] ';' [Expression] ';' [ForUpdate] ')' Statement"""
    node = make_node("ForStmt")
    add_child(node, make_leaf(advance()))
    add_child(node, expect(T_LPAR))

    if not check(T_SEMI):
        if current() is not None and current().token in LOCAL_TYPE_TOKENS:
            add_child(node, parse_for_local_init())
        else:
            init_node = make_node("ForInit")
            add_child(init_node, parse_expression())
            add_child(node, init_node)
    add_child(node, expect(T_SEMI))

    if not check(T_SEMI):
        cond = make_node("ForCondition")
        add_child(cond, parse_expression())
        add_child(node, cond)
    add_child(node, expect(T_SEMI))

    if not check(T_RPAR):
        update = make_node("ForUpdate")
        add_child(update, parse_expression())
        add_child(node, update)
    add_child(node, expect(T_RPAR))
    add_child(node, parse_statement())
    return node


def parse_return_statement():
    """ReturnStmt -> RETURN [ Expression ] ';'"""
    node = make_node("ReturnStmt")
    add_child(node, make_leaf(advance()))
    if not check(T_SEMI):
        expr = parse_expression()
        add_child(node, expr)
        if _has_error(expr):
            _recover_to_sync()
            return node
    semi = expect(T_SEMI)
    add_child(node, semi)
    if _has_error(semi):
        _recover_to_sync()
    return node


def parse_simple_statement():
    """Assignment, increment/decrement, call, or other expression statement."""
    node = make_node("ExpressionStmt")
    expr = parse_expression()
    add_child(node, expr)
    if _has_error(expr):
        _recover_to_sync()
        return node
    semi = expect(T_SEMI)
    add_child(node, semi)
    if _has_error(semi):
        _recover_to_sync()
    return node


def parse_statement():
    """Statement -> Block | LocalDecl | IfStmt | WhileStmt | ForStmt
    | ReturnStmt | BreakStmt | ContinueStmt | ExpressionStmt
    """
    if check(T_LCUR):
        return parse_block()
    if current() is not None and current().token in LOCAL_TYPE_TOKENS:
        return parse_local_decl()
    if check("IF"):
        return parse_if_statement()
    if check("WHILE"):
        return parse_while_statement()
    if check("FOR"):
        return parse_for_statement()
    if check("RETURN"):
        return parse_return_statement()
    if check("BREAK"):
        node = make_node("BreakStmt")
        add_child(node, make_leaf(advance()))
        add_child(node, expect(T_SEMI))
        return node
    if check("CONTINUE"):
        node = make_node("ContinueStmt")
        add_child(node, make_leaf(advance()))
        add_child(node, expect(T_SEMI))
        return node
    if check(T_SEMI):
        node = make_node("EmptyStmt")
        add_child(node, make_leaf(advance()))
        return node

    return parse_simple_statement()
