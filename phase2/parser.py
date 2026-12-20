from phase2.parse_tree import make_leaf, make_error_node
from phase1.symbols import DELIMITERS
from phase1.words import TYPE_TOKENS

tokens = []
pos = 0
syntax_errors = []

TOKEN_DISPLAY = {tok: sym for sym, tok in DELIMITERS.items()}
TOKEN_DISPLAY["ASSIGN"] = "="

SYNC_TOKENS = {
    "SEMICOLON",
    "RCUR",
    "IF",
    "WHILE",
    "FOR",
    "RETURN",
    "PUBLIC",
    "PRIVATE",
    "STATIC",
} | TYPE_TOKENS


def init_parser(token_list):
    """Resets parser state with a new list of Phase 1 tokens."""
    global tokens, pos
    tokens = list(token_list)
    pos = 0
    syntax_errors.clear()


def current():
    """Returns the current token, or None if at the end of tokens."""
    if pos < len(tokens):
        return tokens[pos]
    return None


def peek(offset=1):
    """Looks ahead by offset tokens without consuming."""
    idx = pos + offset
    if 0 <= idx < len(tokens):
        return tokens[idx]
    return None


def advance():
    """Consumes and returns the current token, moving pos forward."""
    global pos
    if pos < len(tokens):
        tok = tokens[pos]
        pos += 1
        return tok
    return None


def check(token_type, lexeme=None):
    """Returns True if current() matches token_type (and optional lexeme)."""
    tok = current()
    if tok is None or tok.token != token_type:
        return False
    if lexeme is not None and tok.lexeme != lexeme:
        return False
    return True


def report_syntax_error(expected_text, found_token=None):
    """Appends a formatted syntax error message to syntax_errors and returns an error tree node."""
    tok = found_token if found_token is not None else current()
    if tok is not None:
        line, col, found = tok.line, tok.column, tok.lexeme
    else:
        if tokens:
            line, col = tokens[-1].line, tokens[-1].column
        else:
            line, col = 1, 1
        found = "end of file"
    syntax_errors.append(
        f"Syntax Error: Expected '{expected_text}' at line {line}, column {col}, but found '{found}'."
    )
    return make_error_node(
        f"Expected '{expected_text}'\nFound '{found}' (line {line}, col {col})"
    )


def expect(token_type, expected_text=None):
    """Consumes current token if it matches token_type; otherwise logs an error and returns an error node."""
    if check(token_type):
        return make_leaf(advance())
    label = expected_text if expected_text is not None else TOKEN_DISPLAY.get(token_type, token_type)
    return report_syntax_error(label)


def synchronize():
    """Panic-mode recovery: skips tokens until reaching a safe synchronization point."""
    tok = current()
    if tok is None or tok.token == "RCUR":
        return
    consumed = advance()
    if consumed.token == "SEMICOLON":
        return
    while current() is not None and current().token not in SYNC_TOKENS:
        advance()
    if current() is not None and current().token == "SEMICOLON":
        advance()
        
