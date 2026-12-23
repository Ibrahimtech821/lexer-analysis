import os
import sys
import tempfile

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import gradio as gr
import phase2.parser as parser_state
from phase2.parse_tree import format_tree, extract_grammar_rules
from phase2.syntax_main import analyze_source
from phase1.words import symbol_table

try:
    import graphviz
except ImportError:
    graphviz = None


TESTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")


def load_test_examples():
    """Loads the contents of test files in phase2/tests/ to display as clickable examples."""
    examples = []
    labels = []
    if not os.path.isdir(TESTS_DIR):
        return examples, labels
    for filename in sorted(os.listdir(TESTS_DIR)):
        if filename.endswith(".txt"):
            path = os.path.join(TESTS_DIR, filename)
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                examples.append([f.read().strip()])
                labels.append(filename)
    return examples, labels


def load_file(file_obj):
    """Reads uploaded file content and puts it into the code editor."""
    if file_obj is None:
        return ""
    filepath = file_obj.name if hasattr(file_obj, "name") else str(file_obj)
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def render_graphviz_png(tree):
    """Renders the parse tree as a PNG file via Graphviz and returns its path."""
    if tree is None or graphviz is None:
        return None

    dot = graphviz.Digraph()
    dot.attr("graph", rankdir="TB", dpi="150")
    dot.attr("node", fontname="Consolas", fontsize="11", style="rounded,filled", shape="box")
    dot.attr("edge", color="#64748b", arrowsize="0.7")

    counter = [0]

    def walk(node, parent_id=None):
        node_id = f"n{counter[0]}"
        counter[0] += 1

        is_error_node = bool(node.get("error")) or (
            node["token"] is not None and node["token"].token == "ERROR"
        )
        is_error_container = bool(node.get("is_error_container"))

        if is_error_node:
            detail = node.get("error") or f"Invalid token '{node['token'].lexeme}'"
            label = f"ERROR\n{detail}"
            dot.node(
                node_id,
                label=label,
                fillcolor="#fee2e2",
                color="#dc2626",
                fontcolor="#b91c1c",
                penwidth="2",
            )
        elif is_error_container:
            dot.node(
                node_id,
                label=str(node["label"]),
                fillcolor="#fef2f2",
                color="#dc2626",
                fontcolor="#991b1b",
                style="rounded,filled,dashed",
                penwidth="1.8",
            )
        elif node["token"] is not None:
            label = f"{node['label']}\n({node['token'].lexeme})"
            dot.node(node_id, label=label, fillcolor="#dcfce7", color="#16a34a", fontcolor="#14532d")
        else:
            dot.node(node_id, label=str(node["label"]), fillcolor="#e0f2fe", color="#0284c7", fontcolor="#0c4a6e")

        if parent_id is not None:
            if is_error_node or is_error_container:
                dot.edge(parent_id, node_id, color="#dc2626", style="dashed")
            else:
                dot.edge(parent_id, node_id)

        for child in node["children"]:
            walk(child, node_id)

    walk(tree)

    try:
        out_base = os.path.join(tempfile.gettempdir(), "mini_java_parse_tree")
        return dot.render(out_base, format="png", cleanup=True)
    except Exception:
        return None


def analyze_code(code_text, uploaded_file=None):
    """Runs Phase 1 (lexer) and Phase 2 (parser) on editor text or uploaded file."""
    if (not code_text or not code_text.strip()) and uploaded_file is not None:
        code_text = load_file(uploaded_file)

    if not code_text or not code_text.strip():
        msg = "Please enter some code or upload a file to analyze."
        return [], [], msg, "", None, [], msg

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
        lex_error_output = "No lexical errors found!"

    if syn_errors:
        syn_error_output = "\n".join(f"• {err}" for err in syn_errors)
    else:
        syn_error_output = "No syntax errors found!"

    tree_text = format_tree(tree)
    if not lex_errors and not syn_errors:
        parse_tree_output = f"Syntax Analysis Successful.\n\n{tree_text}"
    else:
        parse_tree_output = tree_text

    tree_graph_png = render_graphviz_png(tree)
    grammar_rows = extract_grammar_rules(tree)

    return (
        token_rows,
        symbol_rows,
        lex_error_output,
        parse_tree_output,
        tree_graph_png,
        grammar_rows,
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
                with gr.Tab("Parse Tree (Graph)"):
                    parse_tree_graph_output = gr.Image(
                        label="Visual Parse Tree",
                        type="filepath",
                        interactive=False,
                    )
                    grammar_rules_output = gr.Dataframe(
                        headers=["Grammar Rule Used (CFG)", "File"],
                        datatype=["str", "str"],
                        label="Grammar Rules Used in This Parse Tree",
                        interactive=False,
                    )
                with gr.Tab("Parse Tree (Text)"):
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
        parse_tree_graph_output,
        grammar_rules_output,
        syntax_errors_output,
    ]

    code_input.change(
        fn=lambda code: analyze_code(code, None) if code and code.strip() else ([], [], "", "", None, [], ""),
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
        fn=lambda: ("", None, [], [], "", "", None, [], ""),
        inputs=None,
        outputs=[code_input, file_input, *outputs_list],
    )


if __name__ == "__main__":
    demo.launch()
