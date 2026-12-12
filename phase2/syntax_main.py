import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from phase1.scanner import scan
from phase1.tokentable import errors as lexical_errors
from phase2.parse_tree import make_node, make_leaf, add_child, print_tree
from phase2.parser import init_parser, current, advance, syntax_errors

try:
    from phase2.decls import parse_program
except ImportError:
    def parse_program():
        """Temporary stub until Member 2 adds decls.py."""
        root = make_node("Program (stub - decls.py not added yet)")
        while current() is not None:
            add_child(root, make_leaf(advance()))
        return root


def analyze_source(source_code):
    """Runs Phase 1 (lexer) and Phase 2 (parser) on source_code."""
    lexical_errors.clear()
    tokens = scan(source_code)
    init_parser(tokens)
    tree = parse_program()
    return tree, list(lexical_errors), list(syntax_errors)


def run_file(filepath):
    """Reads a file, runs lexical + syntax analysis, and prints the result."""
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree, lex_errors, syn_errors = analyze_source(source_code)

    print(f"\n>>> Syntax Analysis: {filepath}")

    if lex_errors:
        print("\nLexical Errors:")
        for err in lex_errors:
            print(err)

    if syn_errors:
        print("\nSyntax Errors:")
        for err in syn_errors:
            print(err)

    if not lex_errors and not syn_errors:
        print("Syntax Analysis Successful.")
        print_tree(tree)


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
