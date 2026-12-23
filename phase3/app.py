import os
import sys
import tempfile

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import gradio as gr
from phase2.parse_tree import format_tree, extract_grammar_rules
from phase3.semantic_main import analyze_semantic, format_annotated_tree
from phase3.symtab import format_symbol_table

try:
    import graphviz
except ImportError:
    graphviz = None


TESTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")


def load_test_examples():
    """Loads the contents of test files in phase3/tests/ as clickable examples."""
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


def render_syntax_tree_png(tree):
    """Phase 2: Renders the plain Syntax Parse Tree (without semantic attributes).

    Highlights syntax/lexical errors in red boxes.
    """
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
            node.get("token") is not None and node["token"].token == "ERROR"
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
        elif node.get("token") is not None:
            label = f"{node['label']}\n({node['token'].lexeme})"
            dot.node(node_id, label=label, fillcolor="#dcfce7", color="#16a34a", fontcolor="#14532d")
        else:
            dot.node(node_id, label=str(node["label"]), fillcolor="#e0f2fe", color="#0284c7", fontcolor="#0c4a6e")

        if parent_id is not None:
            if is_error_node or is_error_container:
                dot.edge(parent_id, node_id, color="#dc2626", style="dashed")
            else:
                dot.edge(parent_id, node_id)

        for child in node.get("children", []):
            walk(child, node_id)

    walk(tree)

    try:
        out_base = os.path.join(tempfile.gettempdir(), "mini_java_phase2_syntax_tree")
        return dot.render(out_base, format="png", cleanup=True)
    except Exception:
        return None


def render_annotated_tree_png(tree):
    """Phase 3: Renders the Phase 2 Parse Tree structure augmented with:
    - Data Types on every expression and every leaf node identifier/literal
    - Semantic Links (sym_ref -> sym#N) to the Symbol Table entry for each used identifier & called method
    - Red boxes for syntax/semantic errors
    """
    if tree is None or graphviz is None:
        return None

    dot = graphviz.Digraph()
    dot.attr("graph", rankdir="TB", dpi="150", bgcolor="white")
    dot.attr("node", fontname="Consolas", fontsize="10", style="rounded,filled", shape="box")
    dot.attr("edge", color="#64748b", arrowsize="0.7")

    counter = [0]

    def walk(node, parent_id=None):
        node_id = f"a{counter[0]}"
        counter[0] += 1

        label = node["label"]
        tok = node.get("token")
        node_type = node.get("type")
        node_val = node.get("val")
        sym = node.get("symbol_entry")
        is_syntax_err = bool(node.get("error")) or (tok is not None and tok.token == "ERROR")
        is_err_container = bool(node.get("is_error_container"))
        is_sem_err = node_type == "ERROR"

        if is_syntax_err:
            detail = node.get("error") or f"Invalid token '{tok.lexeme}'"
            dot.node(
                node_id,
                label=f"ERROR\n{detail}",
                fillcolor="#fee2e2",
                color="#dc2626",
                fontcolor="#b91c1c",
                penwidth="2",
            )
        elif is_err_container:
            dot.node(
                node_id,
                label=str(label),
                fillcolor="#fef2f2",
                color="#dc2626",
                fontcolor="#991b1b",
                style="rounded,filled,dashed",
                penwidth="1.8",
            )
        elif is_sem_err:
            lines = [f"{label} ({tok.lexeme})" if tok is not None else str(label)]
            lines.append("type: ERROR")
            if isinstance(sym, dict) and sym.get("id"):
                lines.append(f"ref -> {sym['id']} ({sym['scope']})")
            dot.node(
                node_id,
                label="\n".join(lines),
                fillcolor="#fee2e2",
                color="#dc2626",
                fontcolor="#b91c1c",
                penwidth="2",
            )
        elif tok is not None:
            lines = [f"{label} ({tok.lexeme})"]
            if node_type and node_type != "-":
                lines.append(f"type: {node_type}")
            if node_val is not None:
                lines.append(f"val: {node_val}")
            if isinstance(sym, dict) and sym.get("id"):
                lines.append(f"ref -> {sym['id']} ({sym['scope']})")
            dot.node(
                node_id,
                label="\n".join(lines),
                fillcolor="#dcfce7",
                color="#16a34a",
                fontcolor="#14532d",
            )
        else:
            lines = [str(label)]
            if node_type and node_type != "-":
                lines.append(f"type: {node_type}")
            if node_val is not None:
                lines.append(f"val: {node_val}")
            if isinstance(sym, dict) and sym.get("id") and label in ("FieldName", "MethodName", "Postfix"):
                lines.append(f"ref -> {sym['id']} ({sym['scope']})")
            if len(lines) > 1:
                dot.node(
                    node_id,
                    label="\n".join(lines),
                    fillcolor="#ede9fe",
                    color="#7c3aed",
                    fontcolor="#4c1d95",
                )
            else:
                dot.node(
                    node_id,
                    label=str(label),
                    fillcolor="#e0f2fe",
                    color="#0284c7",
                    fontcolor="#0c4a6e",
                )

        if parent_id is not None:
            if is_syntax_err or is_err_container or is_sem_err:
                dot.edge(parent_id, node_id, color="#dc2626", style="dashed")
            else:
                dot.edge(parent_id, node_id)

        for child in node.get("children", []):
            walk(child, node_id)

    walk(tree)

    try:
        out_base = os.path.join(tempfile.gettempdir(), "mini_java_phase3_annotated_tree")
        return dot.render(out_base, format="png", cleanup=True)
    except Exception:
        return None


def _scopes_to_rows(scopes):
    """Converts Phase 3 semantic symbol table scopes into table rows."""
    rows = []
    for scope in scopes:
        scope_name = scope["name"]
        for entry in scope["entries"].values():
            params = ", ".join(entry["param_types"]) if entry["kind"] == "method" else "-"
            ret = entry["return_type"] if entry["kind"] == "method" and entry["return_type"] else "-"
            rows.append([
                entry.get("id") or "-",
                scope_name,
                entry["name"],
                entry["kind"],
                entry["type"],
                entry.get("value", "-"),
                params,
                ret,
                entry["line"],
                entry["column"],
            ])
    return rows


def analyze_code(code_text, uploaded_file=None):
    """Runs Phase 1 (lexer), Phase 2 (parser), and Phase 3 (semantic analyzer)."""
    if (not code_text or not code_text.strip()) and uploaded_file is not None:
        code_text = load_file(uploaded_file)

    if not code_text or not code_text.strip():
        msg = "Please enter some code or upload a file to analyze."
        return [], [], msg, "", None, [], msg, [], "", msg, "", None

    tree, tokens, lex_errors, syn_errors, sem_errors, scopes, lex_symtab = analyze_semantic(code_text)

    # Phase 1 outputs (tokens + initial symbol table without types + lexical errors)
    token_rows = [[t.lexeme, t.token, t.line, t.column] for t in tokens]
    lex_symbol_rows = [
        [s["lexeme"], s["type"], s["value"], s["pos"]]
        for s in lex_symtab
    ]
    lex_error_output = (
        "\n".join(f"• {err}" for err in lex_errors)
        if lex_errors
        else "No lexical errors found!"
    )

    # Phase 2 outputs (plain syntax parse tree + syntax errors)
    syntax_tree_text = format_tree(tree)
    if not lex_errors and not syn_errors:
        syntax_tree_output = f"Syntax Analysis Successful.\n\n{syntax_tree_text}"
    else:
        syntax_tree_output = syntax_tree_text
    syntax_tree_png = render_syntax_tree_png(tree)
    grammar_rows = extract_grammar_rules(tree)
    syn_error_output = (
        "\n".join(f"• {err}" for err in syn_errors)
        if syn_errors
        else "No syntax errors found!"
    )

    # Phase 3 outputs (scoped symbol table, semantic errors, annotated parse tree)
    symbol_rows = _scopes_to_rows(scopes)
    symbol_text = format_symbol_table()
    sem_error_output = (
        "\n".join(f"• {err}" for err in sem_errors)
        if sem_errors
        else "No semantic errors found!"
    )
    annotated_tree_text = format_annotated_tree(tree)
    if not lex_errors and not syn_errors and not sem_errors:
        annotated_tree_output = f"Semantic Analysis Successful.\n\n{annotated_tree_text}"
    else:
        annotated_tree_output = annotated_tree_text
    annotated_tree_png = render_annotated_tree_png(tree)

    return (
        token_rows,
        lex_symbol_rows,
        lex_error_output,
        syntax_tree_output,
        syntax_tree_png,
        grammar_rows,
        syn_error_output,
        symbol_rows,
        symbol_text,
        sem_error_output,
        annotated_tree_output,
        annotated_tree_png,
    )


example_data, example_labels = load_test_examples()

with gr.Blocks(title="Mini Java Compiler (Phases 1, 2 & 3)") as demo:
    gr.Markdown("# Mini Java Compiler — Phases 1, 2 & 3 (Lexer + Parser + Semantic Analyzer)")
    gr.Markdown(
        "Write code below, click a **Test File Example** from `phase3/tests/`, or upload a file to inspect **Phase 1 (Lexical)**, **Phase 2 (Syntax)**, and **Phase 3 (Semantic: Annotated Parse Tree, Scoped Symbol Table & Semantic Errors)**."
    )

    with gr.Row():
        with gr.Column(scale=1):
            code_input = gr.Code(
                label="Write or Paste Code Here",
                language=None,
                lines=16,
            )

            if example_data:
                gr.Examples(
                    examples=example_data,
                    example_labels=example_labels,
                    inputs=[code_input],
                    outputs=[],
                    label="Click a Test File from phase3/tests/ to Load & Analyze",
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
                with gr.Tab("Phase 1: Lexical"):
                    token_table_output = gr.Dataframe(
                        headers=["Lexeme", "Token", "Line", "Column"],
                        datatype=["str", "str", "number", "number"],
                        label="Token Table (Phase 1 Lexer)",
                        interactive=False,
                    )
                    lex_symbol_table_output = gr.Dataframe(
                        headers=["Lexeme", "Type", "Value", "Line, Col"],
                        datatype=["str", "str", "str", "str"],
                        label="Initial Symbol Table (Phase 1 — Types & Values Empty Until Phase 3)",
                        interactive=False,
                    )
                    lexical_errors_output = gr.Textbox(
                        label="Lexical Errors",
                        lines=5,
                        interactive=False,
                        placeholder="Lexical errors will appear here...",
                    )

                with gr.Tab("Phase 2: Syntax"):
                    with gr.Tabs():
                        with gr.Tab("Parse Tree (Graph)"):
                            syntax_tree_graph_output = gr.Image(
                                label="Phase 2 Syntax Parse Tree",
                                type="filepath",
                                interactive=False,
                            )
                        with gr.Tab("Parse Tree (Text)"):
                            syntax_tree_text_output = gr.Textbox(
                                label="Phase 2 Syntax Parse Tree (Text)",
                                lines=18,
                                interactive=False,
                                placeholder="Syntax parse tree will appear here...",
                            )
                    grammar_rules_output = gr.Dataframe(
                        headers=["Grammar Rule Used (CFG)", "File"],
                        datatype=["str", "str"],
                        label="Grammar Rules Used in This Parse Tree",
                        interactive=False,
                    )
                    syntax_errors_output = gr.Textbox(
                        label="Syntax Errors",
                        lines=6,
                        interactive=False,
                        placeholder="Syntax errors will appear here...",
                    )

                with gr.Tab("Phase 3: Annotated Parse Tree"):
                    with gr.Tabs():
                        with gr.Tab("Annotated Tree (Graph)"):
                            annotated_tree_graph_output = gr.Image(
                                label="Phase 3 Annotated Parse Tree (with Semantic Attributes)",
                                type="filepath",
                                interactive=False,
                            )
                        with gr.Tab("Annotated Tree (Text)"):
                            annotated_tree_text_output = gr.Textbox(
                                label="Phase 3 Annotated Parse Tree (Text with Attributes)",
                                lines=20,
                                interactive=False,
                                placeholder="Annotated parse tree will appear here...",
                            )

                with gr.Tab("Phase 3: Symbol Table"):
                    symbol_table_output = gr.Dataframe(
                        headers=["ID", "Scope", "Name", "Kind", "Type", "Value", "Params", "Return", "Line", "Col"],
                        datatype=["str", "str", "str", "str", "str", "str", "str", "str", "number", "number"],
                        label="Scoped Symbol Table (Types & Values Assigned by Phase 3 Semantic Analysis)",
                        interactive=False,
                    )
                    symbol_table_text_output = gr.Textbox(
                        label="Scoped Symbol Table (Hierarchy View)",
                        lines=12,
                        interactive=False,
                        placeholder="Scoped symbol table hierarchy will appear here...",
                    )

                with gr.Tab("Phase 3: Semantic Errors"):
                    semantic_errors_output = gr.Textbox(
                        label="Semantic Errors",
                        lines=12,
                        interactive=False,
                        placeholder="Semantic errors will appear here...",
                    )

    outputs_list = [
        token_table_output,
        lex_symbol_table_output,
        lexical_errors_output,
        syntax_tree_text_output,
        syntax_tree_graph_output,
        grammar_rules_output,
        syntax_errors_output,
        symbol_table_output,
        symbol_table_text_output,
        semantic_errors_output,
        annotated_tree_text_output,
        annotated_tree_graph_output,
    ]

    code_input.change(
        fn=lambda code: analyze_code(code, None) if code and code.strip() else ([], [], "", "", None, [], "", [], "", "", "", None),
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
        fn=lambda: ("", None, [], [], "", "", None, [], "", [], "", "", "", None),
        inputs=None,
        outputs=[code_input, file_input, *outputs_list],
    )


if __name__ == "__main__":
    demo.launch()
