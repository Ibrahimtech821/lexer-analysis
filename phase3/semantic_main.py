"""Member 4: Phase 3 runner (lexer -> parser -> semantic analyzer -> output)."""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


from phase2.syntax_main import analyze_source
from phase3.annotated_tree import format_annotated_tree, print_errors

try:
    from phase3.analyzer import SemanticAnalyzer
    from phase3.symtab import sem_errors, format_symbol_table
except ImportError:
    from analyzer import SemanticAnalyzer
    from symtab import sem_errors, format_symbol_table


def run_file(filepath):
    """Runs Phase 1, 2 and 3 on one file and prints the result."""
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree, lex_errors, syn_errors = analyze_source(source_code)

    print(f"\n>>> Semantic Analysis: {filepath}")

    # Phase 3 needs a valid tree, so stop here if earlier phases failed.
    if lex_errors or syn_errors:
        if lex_errors:
            print("\nLexical Errors:")
            for err in lex_errors:
                print(err)
        if syn_errors:
            print("\nSyntax Errors:")
            for err in syn_errors:
                print(err)
        print("\nSemantic analysis skipped: fix the errors above first.")
        return

    SemanticAnalyzer().analyze_program(tree)
    errors = list(dict.fromkeys(sem_errors))   # drop exact duplicates

    if errors:
        print_errors(errors)                   # errors: print ONLY the list
    else:
        print("Semantic Analysis Successful. Program is valid.")
        print("\nSymbol Table:\n")
        print(format_symbol_table())
        print("\nAnnotated Parse Tree:\n")
        print(format_annotated_tree(tree))


def main():
    if len(sys.argv) > 1:
        for filepath in sys.argv[1:]:
            run_file(filepath)
    else:
        run_file("phase2/tests/my_valid1.txt")


if __name__ == "__main__":
    main()