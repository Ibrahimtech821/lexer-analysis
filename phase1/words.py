from phase1.tokentable import Token, report_error

KEYWORDS = {
    "class": "CLASS",
    "public": "PUBLIC",
    "private": "PRIVATE",
    "static": "STATIC",
    "void": "VOID",
    "main": "MAIN",
    "int": "INT",
    "long": "LONG",
    "float": "FLOAT",
    "double": "DOUBLE",
    "boolean": "BOOLEAN_TYPE",
    "char": "CHAR",
    "String": "STRING_TYPE",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "for": "FOR",
    "break": "BREAK",
    "continue": "CONTINUE",
    "return": "RETURN",
    "new": "NEW",
    "null": "NULL",
    "true": "BOOLEAN",
    "false": "BOOLEAN",
}

TYPE_TOKENS = {"INT", "LONG", "FLOAT", "DOUBLE", "BOOLEAN_TYPE", "CHAR", "STRING_TYPE", "CLASS", "VOID"}

symbol_table = []

def scan_word(source_code, i, line, column):
    start_i = i
    start_col = column

    while i < len(source_code) and (source_code[i].isalnum() or source_code[i] == "_"):
        i += 1
        column += 1

    lexeme = source_code[start_i:i]

    if lexeme in KEYWORDS:
        token_type = KEYWORDS[lexeme]
    else:
        token_type = "IDENTIFIER"

    return Token(lexeme, token_type, line, start_col), i, line, column

def update_symbol_table(tokens):
    """Populates symbol_table with dicts: {lexeme, type, value, pos}.

    Phase 1 (Lexer) only records identifier lexemes and positions;
    types and values are left as '-' until Phase 3 (Semantic Analysis) adds them.
    """
    symbol_table.clear()
    seen = set()

    for t in tokens:
        if t.token != "IDENTIFIER":
            continue

        if t.lexeme not in seen:
            seen.add(t.lexeme)
            symbol_table.append({
                "lexeme": t.lexeme,
                "type": "-",
                "value": "-",
                "pos": f"{t.line}, {t.column}",
            })

def scan_number(source_code, i, line, column):
    start_i = i
    start_col = column

    while i < len(source_code) and source_code[i].isdigit():
        i += 1
        column += 1

    if (
        i < len(source_code)
        and source_code[i] == "."
        and i + 1 < len(source_code)
        and source_code[i + 1].isdigit()
    ):
        i += 1
        column += 1
        while i < len(source_code) and source_code[i].isdigit():
            i += 1
            column += 1

    if i < len(source_code) and (source_code[i].isalpha() or source_code[i] == "_"):
        while i < len(source_code) and (source_code[i].isalnum() or source_code[i] == "_"):
            i += 1
            column += 1
        lexeme = source_code[start_i:i]
        report_error(line, start_col, f"invalid identifier '{lexeme}'")
        return Token(lexeme, "ERROR", line, start_col), i, line, column

    lexeme = source_code[start_i:i]
    return Token(lexeme, "NUMBER", line, start_col), i, line, column
