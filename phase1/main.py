import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from phase1.scanner import scan, print_results_table
from phase1.tokentable import errors
from phase1.words import symbol_table

def run_file(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    # Clear previous state before scanning a new file
    errors.clear()
    symbol_table.clear()

    print(f"\n>>> Scanning file: {filepath}")
    print(f"Source code:\n{source_code.strip()}\n")

    tokens = scan(source_code)
    print_results_table(tokens, errors)

def main():
    # If file paths are passed via command line: python main.py tests/t1_valid.txt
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
