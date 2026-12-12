import os
import gradio as gr
import parser as parser_state
from parse_tree import format_tree
from syntax_main import analyze_source
from words import symbol_table


TEST_FILES = [
    ("t1_valid.txt", "tests/t1_valid.txt"),
    ("t2_char.txt", "tests/t2_char.txt"),
    ("t3_ident.txt", "tests/t3_ident.txt"),
    ("t4_string.txt", "tests/t4_string.txt"),
    ("t5_comment.txt", "tests/t5_comment.txt"),
    ("t6_valid.txt", "tests/t6_valid.txt"),
    ("t6_multiline.txt", "tests/t6_multiline.txt"),
    ("t7_dup.txt", "tests/t7_dup.txt"),
]


def load_test_examples():
    """Loads the contents of test files in tests/ to display as clickable examples."""
    examples = []
    labels = []
    for label, path in TEST_FILES:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                examples.append([f.read().strip()])
                labels.append(label)
    return examples, labels


def load_file(file_obj):
    """Reads uploaded file content and puts it into the code editor."""
    if file_obj is None:
        return ""
    filepath = file_obj.name if hasattr(file_obj, "name") else str(file_obj)
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def analyze_code(code_text, uploaded_file=None):
    """Runs Phase 1 (lexer) and Phase 2 (parser) on editor text or uploaded file."""
    if (not code_text or not code_text.strip()) and uploaded_file is not None:
        code_text = load_file(uploaded_file)

    if not code_text or not code_text.strip():
        msg = "Please enter some code or upload a file to analyze."
        return [], [], msg, "", msg

    symbol_table.clear()
    tree, lex_errors, syn_errors = analyze_source(code_text)

    token_rows = [
        [t.lexeme, t.token, t.line, t.column]
        for t in parser_state.tokens
    ]

    symbol_rows = [
        [s["lexeme"], s["type"], s["value"], s["pos"]]
        for s in symbol_table
    ]

    if lex_errors:
        lex_error_output = "\n".join(f"• {err}" for err in lex_errors)
    else:
        lex_error_output = "✅ No lexical errors found!"

    if syn_errors:
        syn_error_output = "\n".join(f"• {err}" for err in syn_errors)
    else:
        syn_error_output = "✅ No syntax errors found!"

    tree_text = format_tree(tree)
    if not lex_errors and not syn_errors:
        parse_tree_output = f"Syntax Analysis Successful.\n\n{tree_text}"
    else:
        parse_tree_output = tree_text

    return (
        token_rows,
        symbol_rows,
        lex_error_output,
        parse_tree_output,
        syn_error_output,
    )


example_data, example_labels = load_test_examples()

with gr.Blocks(title="Mini Java Lexical & Syntax Analyzer") as demo:
    gr.Markdown("# 🔍 Mini Java Lexical & Syntax Analyzer")
    gr.Markdown(
        "Write your code below, click one of the **Test File Examples**, or upload a `.txt` / code file to inspect the **Token Table**, **Symbol Table**, **Lexical Errors**, **Parse Tree**, and **Syntax Errors**."
    )

    with gr.Row():
        with gr.Column(scale=1):
            code_input = gr.Code(
                label="Write or Paste Code Here",
                language=None,
                lines=14,
            )

            if example_data:
                gr.Examples(
                    examples=example_data,
                    example_labels=example_labels,
                    inputs=[code_input],
                    outputs=[],
                    label="📂 Click a Test File from tests/ to Load & Analyze",
                )

            file_input = gr.File(
                label="Or Upload a Code / .txt File",
                file_types=[".txt", ".java", ".c", ".cpp", ".py"],
            )
            with gr.Row():
                analyze_btn = gr.Button("Analyze Code", variant="primary")
                clear_btn = gr.Button("Clear")

        with gr.Column(scale=1):
            with gr.Tabs():
                with gr.Tab("Parse Tree"):
                    parse_tree_output = gr.Textbox(
                        label="Parse Tree",
                        lines=20,
                        interactive=False,
                        placeholder="Parse tree will appear here...",
                    )
                with gr.Tab("Syntax Errors"):
                    syntax_errors_output = gr.Textbox(
                        label="Syntax Errors",
                        lines=10,
                        interactive=False,
                        placeholder="Syntax errors will appear here...",
                    )
                with gr.Tab("Token Table"):
                    token_table_output = gr.Dataframe(
                        headers=["Lexeme", "Token", "Line", "Column"],
                        datatype=["str", "str", "number", "number"],
                        label="Token Table",
                        interactive=False,
                    )
                with gr.Tab("Symbol Table"):
                    symbol_table_output = gr.Dataframe(
                        headers=["Lexeme", "Type", "Value", "Line, Col"],
                        datatype=["str", "str", "str", "str"],
                        label="Symbol Table",
                        interactive=False,
                    )
                with gr.Tab("Lexical Errors"):
                    errors_output = gr.Textbox(
                        label="Lexical Errors",
                        lines=10,
                        interactive=False,
                        placeholder="Lexical errors will appear here...",
                    )

    outputs_list = [
        token_table_output,
        symbol_table_output,
        errors_output,
        parse_tree_output,
        syntax_errors_output,
    ]

    code_input.change(
        fn=lambda code: analyze_code(code, None) if code and code.strip() else ([], [], "", "", ""),
        inputs=[code_input],
        outputs=outputs_list,
    )

    file_input.change(
        fn=load_file,
        inputs=file_input,
        outputs=code_input,
    )

    analyze_btn.click(
        fn=analyze_code,
        inputs=[code_input, file_input],
        outputs=outputs_list,
    )

    clear_btn.click(
        fn=lambda: ("", None, [], [], "", "", ""),
        inputs=None,
        outputs=[code_input, file_input, *outputs_list],
    )


if __name__ == "__main__":
    demo.launch()
