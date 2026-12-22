import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from phase1.scanner import scan
from phase1.tokentable import errors as lexical_errors
from phase1.words import symbol_table as phase1_symbol_table
from phase2.decls import parse_program
from phase2.parser import init_parser, syntax_errors
from phase3.analyzer import SemanticAnalyzer
from phase3.symtab import all_scopes, format_symbol_table, init_symtab


def format_annotated_tree(node, indent=0):
    """Formats the Phase 2 parse tree augmented with semantic Data Types and
    Symbol Table semantic links (sym_ref) for identifiers and called methods.
    """
    if node is None:
        return ""
    prefix = "  " * indent
    label = node["label"]
    tok = node.get("token")
    node_type = node.get("type")
    node_val = node.get("val")
    sym = node.get("symbol_entry")

    tags = []
    if node_type and node_type != "-":
        tags.append(f"type: {node_type}")
    if node_val is not None:
        tags.append(f"val: {node_val}")
    if isinstance(sym, dict) and sym.get("id"):
        tags.append(f"sym_ref: {sym['id']} ({sym['kind']} @ {sym['scope']})")
    tag_str = f"  [{', '.join(tags)}]" if tags else ""

    if node.get("error"):
        single_line = node["error"].replace("\n", " | ")
        lines = [f"{prefix}[ERROR] {single_line}"]
    elif tok is not None:
        lines = [f"{prefix}{label} ({tok.lexeme}){tag_str}"]
    else:
        lines = [f"{prefix}{label}{tag_str}"]

    for child in node.get("children", []):
        child_text = format_annotated_tree(child, indent + 1)
        if child_text:
            lines.append(child_text)
    return "\n".join(lines)


def analyze_semantic(source_code):
    """Runs Phase 1 (lexer builds initial symbol table without types),
    Phase 2 (parser builds syntax tree), and Phase 3 (semantic analyzer
    enriches the symbol table with types, kinds, scopes, and checks semantics).
    """
    lexical_errors.clear()
    phase1_symbol_table.clear()
    tokens = scan(source_code)
    lex_symtab_snapshot = [dict(row) for row in phase1_symbol_table]

    init_parser(tokens)
    tree = parse_program()

    init_symtab()
    analyzer = SemanticAnalyzer()
    sem_errors = list(analyzer.analyze_program(tree))

    return (
        tree,
        tokens,
        list(lexical_errors),
        list(syntax_errors),
        sem_errors,
        list(all_scopes),
        lex_symtab_snapshot,
    )


def run_file(filepath):
    """Reads a file, runs Phase 1 + 2 + 3, and prints the results."""
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree, _, lex_errors, syn_errors, sem_errors, _, _ = analyze_semantic(source_code)

    print(f"\n>>> Semantic Analysis: {filepath}")

    if lex_errors:
        print("\nLexical Errors:")
        for err in lex_errors:
            print(f"  - {err}")

    if syn_errors:
        print("\nSyntax Errors:")
        for err in syn_errors:
            print(f"  - {err}")

    if sem_errors:
        print("\nSemantic Errors:")
        for err in sem_errors:
            print(f"  - {err}")

    if not lex_errors and not syn_errors and not sem_errors:
        print("Semantic Analysis Successful.")

    print("\nSymbol Table (populated by Phase 3 Semantic Analysis):")
    print(format_symbol_table())


def main():
    if len(sys.argv) > 1:
        for filepath in sys.argv[1:]:
            run_file(filepath)
    else:
        tests_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")
        if not os.path.isdir(tests_dir):
            print(f"Tests directory not found: {tests_dir}")
            return
        test_files = sorted(
            os.path.join(tests_dir, name)
            for name in os.listdir(tests_dir)
            if name.endswith(".txt")
        )
        for filepath in test_files:
            run_file(filepath)


if __name__ == "__main__":
    main()
