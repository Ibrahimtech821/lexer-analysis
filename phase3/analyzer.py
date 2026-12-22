"""Member 3: semantic walker for the Phase 2 parse tree."""

try:
    from phase3.symtab import (
        init_symtab,
        enter_scope,
        exit_scope,
        lookup,
        lookup_current,
        declare,
        make_entry,
        update_entry_value,
        report_error,
        sem_errors,
        all_scopes,
    )
    from phase3.expr_checker import (
        ERROR_TYPE,
        check_expression,
        is_compatible,
        type_of_binary,
    )
except ImportError:
    from symtab import (
        init_symtab,
        enter_scope,
        exit_scope,
        lookup,
        lookup_current,
        declare,
        make_entry,
        update_entry_value,
        report_error,
        sem_errors,
        all_scopes,
    )
    from expr_checker import (
        ERROR_TYPE,
        check_expression,
        is_compatible,
        type_of_binary,
    )


TYPE_TOKENS = {
    "INT": "int",
    "LONG": "int",
    "FLOAT": "float",
    "DOUBLE": "float",
    "BOOLEAN_TYPE": "boolean",
    "CHAR": "char",
    "STRING_TYPE": "String",
    "VOID": "void",
}


def _node_token(node):
    if node is None:
        return None
    return node.get("token")


def _node_pos(node, default_line=1, default_col=1):
    token = _node_token(node)
    if token is not None:
        return token.line, token.column
    for child in node.get("children", []) if node is not None else []:
        line, col = _node_pos(child, 0, 0)
        if line:
            return line, col
    return default_line, default_col


def _children(node, label=None):
    if node is None:
        return []
    if label is None:
        return node.get("children", [])
    return [child for child in node.get("children", []) if child.get("label") == label]


def _first_child(node, label):
    for child in node.get("children", []) if node is not None else []:
        if child.get("label") == label:
            return child
    return None


def _find_leaf_token(node, token_type=None):
    if node is None:
        return None
    token = _node_token(node)
    if token is not None and (token_type is None or token.token == token_type):
        return token
    for child in node.get("children", []):
        found = _find_leaf_token(child, token_type)
        if found is not None:
            return found
    return None


def _set_node(node, type_name=None, symbol_entry=None):
    if node is not None:
        if type_name is not None:
            node["type"] = type_name
        if symbol_entry is not None:
            node["symbol_entry"] = symbol_entry
    return node


def _type_of_type_node(type_node):
    if type_node is None:
        return "ERROR"
    token = _find_leaf_token(type_node)
    if token is None:
        return "ERROR"
    base = TYPE_TOKENS.get(token.token)
    if base is None:
        base = TYPE_TOKENS.get(token.lexeme)
    if base is None:
        return "ERROR"
    if any(child.get("label") == "LSQU" for child in type_node.get("children", [])):
        base += "[]"
    type_node["type"] = base
    return base


def _node_name(node):
    token = _find_leaf_token(node)
    return token.lexeme if token is not None else ""


def _extract_literal_value(expr_node):
    """Returns the computed semantic value (node['val']) from an Expression node, or '-'."""
    if expr_node is None:
        return "-"
    if expr_node.get("val") is not None:
        return str(expr_node["val"])
    node = expr_node
    while node is not None and node.get("token") is None:
        children = node.get("children", [])
        if node.get("label") == "Expression" and len(children) == 1:
            node = children[0]
            if node.get("val") is not None:
                return str(node["val"])
        else:
            return "-"
    tok = _node_token(node)
    if tok is not None and tok.token in ("NUMBER", "STRING", "BOOLEAN", "NULL"):
        return tok.lexeme
    return "-"


class SemanticAnalyzer:
    def __init__(self):
        init_symtab()
        self._main_found = False
        self._current_method = None
        self._current_class = None

    # SDD: Program -> ClassDecl ... ; public static void main must exist.
    def analyze_program(self, root):
        init_symtab()
        self._main_found = False
        self._current_method = None
        self._current_class = None
        _set_node(root)

        if root is not None:
            for child in root.get("children", []):
                if child.get("label") == "ClassDecl":
                    self.visit_class(child)
                else:
                    self.visit_node(child)

        if not self._main_found:
            line, col = 1, 1
            if root is not None:
                token = _find_leaf_token(root)
                if token is not None:
                    line, col = token.line, token.column
            report_error(
                line,
                col,
                "Missing entry point: at least one class must declare 'public static void main()'.",
            )
        if root is not None:
            root["attrs"] = {
                "scope": "global",
                "entry_point": "main()" if self._main_found else "MISSING",
            }
            if not self._main_found:
                root["type"] = "ERROR"
        return sem_errors

    def visit_node(self, node):
        if node is None:
            return
        label = node.get("label")
        if label == "ClassDecl":
            self.visit_class(node)
        elif label == "MethodDecl":
            self.visit_method(node)
        elif label == "FieldDecl":
            self.visit_field_decl(node)
        elif label == "Block":
            self.visit_block(node)
        elif label == "StatementList":
            self.visit_statement_list(node)
        elif label in ("LocalDecl", "ForInit"):
            self.visit_var_decl(node)
        elif label == "IfStmt":
            self.visit_if(node)
        elif label == "WhileStmt":
            self.visit_while(node)
        elif label == "ForStmt":
            self.visit_for(node)
        elif label == "ReturnStmt":
            self.visit_return(node)
        elif label == "ExpressionStmt":
            expr = node.get("children", [None])[0]
            expr_type = self.visit_expression(expr)
            node["type"] = expr_type
            node["attrs"] = {"type": expr_type}
        else:
            for child in node.get("children", []):
                if isinstance(child, dict):
                    self.visit_node(child)

    # SDD: ClassDecl -> CLASS ID '{' Members '}'
    def visit_class(self, node):
        children = node.get("children", [])
        class_name_node = children[1] if len(children) > 1 else None
        class_tok = _node_token(class_name_node)
        if class_tok is None:
            return

        entry = make_entry(
            class_tok.lexeme,
            "class",
            "-",
            class_tok.line,
            class_tok.column,
            scope_name="global",
        )
        existing = declare(entry)
        if existing is not None:
            report_error(
                class_tok.line,
                class_tok.column,
                f"Class '{class_tok.lexeme}' is already declared in this scope "
                f"(first declared at line {existing['line']}, column {existing['column']}).",
            )
        else:
            class_name_node["type"] = "class"
            class_name_node["symbol_entry"] = entry
            class_name_node["attrs"] = {"kind": "class", "scope": "global"}

        node["symbol_entry"] = entry
        node["attrs"] = {"kind": "class", "name": class_tok.lexeme, "scope": f"class {class_tok.lexeme}"}
        enter_scope(f"class {class_tok.lexeme}")
        self._current_class = entry
        for child in children:
            if child.get("label") == "MemberList":
                for member in child.get("children", []):
                    if member.get("label") == "MethodDecl":
                        self.visit_method(member)
                    elif member.get("label") == "FieldDecl":
                        self.visit_field_decl(member)
        exit_scope()
        self._current_class = None

    def _modifier_names(self, modifiers_node):
        names = set()
        if modifiers_node is not None:
            for child in modifiers_node.get("children", []):
                token = _node_token(child)
                if token is not None:
                    names.add(token.lexeme)
        return names

    # SDD: MethodDecl -> Modifiers ReturnType ID (Params) Block
    def visit_method(self, node):
        children = node.get("children", [])
        modifiers = children[0] if len(children) > 0 else None
        return_node = children[1] if len(children) > 1 else None
        name_node = children[2] if len(children) > 2 else None

        return_type = "void"
        if return_node is not None:
            if return_node.get("label") == "ReturnType":
                if return_node.get("children"):
                    first = return_node["children"][0]
                    if first.get("label") == "Type":
                        return_type = _type_of_type_node(first)
                    else:
                        token = _node_token(first)
                        return_type = TYPE_TOKENS.get(token.token, "void") if token is not None else "void"
            elif return_node.get("label") == "Type":
                return_type = _type_of_type_node(return_node)

        name_tok = _find_leaf_token(name_node)
        if name_tok is None:
            return

        param_types = []
        params_node = next((child for child in children if child.get("label") == "ParamList"), None)
        param_nodes = []
        if params_node is not None:
            param_nodes = [child for child in params_node.get("children", []) if child.get("label") == "Param"]
            for param in param_nodes:
                type_node = _first_child(param, "Type")
                param_types.append(_type_of_type_node(type_node))

        method_entry = make_entry(
            name_tok.lexeme,
            "method",
            return_type,
            name_tok.line,
            name_tok.column,
            param_types=param_types,
            return_type=return_type,
        )

        existing = lookup_current(name_tok.lexeme)
        if existing is not None:
            same_signature = (
                existing.get("kind") == "method"
                and existing.get("param_types", []) == param_types
            )
            if same_signature:
                report_error(
                    name_tok.line,
                    name_tok.column,
                    f"Method '{name_tok.lexeme}' is already declared with the same signature "
                    f"(first declared at line {existing['line']}, column {existing['column']}).",
                )
            elif existing.get("kind") == "method":
                declare(method_entry)
            else:
                report_error(
                    name_tok.line,
                    name_tok.column,
                    f"Name '{name_tok.lexeme}' is already declared in this scope "
                    f"(first declared at line {existing['line']}, column {existing['column']}).",
                )
        else:
            declare(method_entry)

        modifiers_set = self._modifier_names(modifiers)
        if (
            name_tok.lexeme == "main"
            and "public" in modifiers_set
            and "static" in modifiers_set
            and return_type == "void"
            and not param_types
        ):
            self._main_found = True

        enter_scope(f"method {name_tok.lexeme}")
        old_method = self._current_method
        self._current_method = {
            "name": name_tok.lexeme,
            "return_type": return_type,
            "entry": method_entry,
            "name_node": name_node,
        }
        name_node["type"] = return_type
        name_node["symbol_entry"] = method_entry
        name_node["attrs"] = {"kind": "method", "return": return_type}
        if name_node.get("children"):
            name_node["children"][0]["type"] = return_type
            name_node["children"][0]["symbol_entry"] = method_entry
        if return_node is not None:
            return_node["type"] = return_type
        node["type"] = return_type
        node["symbol_entry"] = method_entry
        node["attrs"] = {
            "kind": "method",
            "scope": f"method {name_tok.lexeme}",
            "return": return_type,
            "params": f"[{', '.join(param_types)}]",
        }

        for param in param_nodes:
            type_node = _first_child(param, "Type")
            param_type = _type_of_type_node(type_node)
            id_node = next(
                (child for child in param.get("children", []) if child.get("label") == "IDENTIFIER"),
                None,
            )
            if id_node is None:
                token = _find_leaf_token(param, "IDENTIFIER")
                if token is not None:
                    id_node = {"label": "IDENTIFIER", "children": [], "token": token, "type": None, "symbol_entry": None}
            if id_node is not None:
                tok = _node_token(id_node)
                if tok is not None:
                    entry = make_entry(tok.lexeme, "parameter", param_type, tok.line, tok.column)
                    existing_param = lookup_current(tok.lexeme)
                    if existing_param is not None:
                        report_error(
                            tok.line,
                            tok.column,
                            f"Parameter '{tok.lexeme}' is already declared in this scope "
                            f"(first declared at line {existing_param['line']}, column {existing_param['column']}).",
                        )
                    else:
                        declare(entry)
                        id_node["type"] = param_type
                        id_node["symbol_entry"] = entry
                        id_node["attrs"] = {"kind": "parameter", "type": param_type}
                        param["type"] = param_type
                        param["symbol_entry"] = entry
                        param["attrs"] = {"kind": "parameter", "type": param_type}

        body = next((child for child in children if child.get("label") == "Block"), None)
        if body is not None:
            statement_list = _first_child(body, "StatementList")
            if statement_list is not None:
                self.visit_statement_list(statement_list)

            if return_type != "void" and not self._method_guarantees_return(statement_list):
                line, col = name_tok.line, name_tok.column
                report_error(
                    line,
                    col,
                    f"Non-void method '{name_tok.lexeme}' must return a value on all paths.",
                )
                node["type"] = "ERROR"
                node["attrs"]["return_check"] = "ERROR (missing return)"

        exit_scope()
        self._current_method = old_method

    # SDD: FieldDecl -> Type FieldName [= E] ;
    def visit_field_decl(self, node):
        children = node.get("children", [])
        type_node = next((child for child in children if child.get("label") == "Type"), None)
        field_type = _type_of_type_node(type_node)
        name_node = next((child for child in children if child.get("label") == "FieldName"), None)
        name_tok = _find_leaf_token(name_node)
        if name_tok is None:
            return

        entry = make_entry(name_tok.lexeme, "field", field_type, name_tok.line, name_tok.column)
        existing = declare(entry)
        if existing is not None:
            report_error(
                name_tok.line,
                name_tok.column,
                f"Field '{name_tok.lexeme}' is already declared in this scope "
                f"(first declared at line {existing['line']}, column {existing['column']}).",
            )
        else:
            name_node["type"] = field_type
            name_node["symbol_entry"] = entry
            name_node["attrs"] = {"kind": "field", "type": field_type}
            if name_node.get("children"):
                name_node["children"][0]["type"] = field_type
                name_node["children"][0]["symbol_entry"] = entry

        node["type"] = field_type
        node["symbol_entry"] = entry
        node["attrs"] = {"kind": "field", "type": field_type, "scope": entry["scope"]}

        expr = next((child for child in children if child.get("label") == "Expression"), None)
        if expr is not None:
            source_type = self.visit_expression(expr)
            if source_type != "ERROR" and not is_compatible(field_type, source_type):
                line, col = _node_pos(expr)
                report_error(
                    line,
                    col,
                    f"Type mismatch: field '{name_tok.lexeme}' is declared as {field_type}, "
                    f"but a {source_type} value was provided.",
                )
                node["type"] = "ERROR"
                node["attrs"]["init_check"] = f"ERROR ({source_type} -> {field_type})"
            elif existing is None:
                val = _extract_literal_value(expr)
                if val != "-":
                    update_entry_value(entry, val)
                    node["val"] = val
                    name_node["val"] = val

    def visit_block(self, node):
        enter_scope("block")
        node["attrs"] = {"scope": "block"}
        statement_list = _first_child(node, "StatementList")
        if statement_list is not None:
            self.visit_statement_list(statement_list)
        exit_scope()

    def visit_statement_list(self, node):
        for child in node.get("children", []) if node is not None else []:
            self.visit_node(child)

    # SDD: Decl -> Type ID [= E]
    def visit_var_decl(self, node):
        children = node.get("children", [])
        type_node = next((child for child in children if child.get("label") == "Type"), None)
        declared_type = _type_of_type_node(type_node)

        id_node = next((child for child in children if child.get("label") == "IDENTIFIER"), None)
        if id_node is None:
            for child in children:
                token = _node_token(child)
                if token is not None and token.token == "IDENTIFIER":
                    id_node = child
                    break
        if id_node is None:
            return

        id_tok = _node_token(id_node)
        expr = next((child for child in children if child.get("label") == "Expression"), None)
        source_type = "ERROR"
        if expr is not None:
            source_type = self.visit_expression(expr)

        kind = "variable"
        entry = make_entry(
            id_tok.lexeme,
            kind,
            declared_type,
            id_tok.line,
            id_tok.column,
        ) if id_tok is not None else None
        rejected_redeclaration = False

        existing_same_scope = lookup_current(id_tok.lexeme) if id_tok is not None else None
        if existing_same_scope is not None:
            if id_tok is not None:
                report_error(
                    id_tok.line,
                    id_tok.column,
                    f"Variable '{id_tok.lexeme}' is already declared in this scope "
                    f"(first declared at line {existing_same_scope['line']}, "
                    f"column {existing_same_scope['column']}).",
                )
            rejected_redeclaration = True
        elif id_tok is not None:
            # For nested scopes, parameters and enclosing method variables are
            # redeclarations in the method; fields and sibling-block variables are not.
            enclosing_reuse = lookup(id_tok.lexeme)
            if enclosing_reuse is not None and enclosing_reuse.get("kind") in ("parameter", "variable"):
                rejected_redeclaration = True
                if self._current_method is not None:
                    report_error(
                        id_tok.line,
                        id_tok.column,
                        f"Variable '{id_tok.lexeme}' is already declared in this method "
                        f"(first declared at line {enclosing_reuse['line']}, "
                        f"column {enclosing_reuse['column']}).",
                    )
            else:
                declare(entry)
                id_node["type"] = declared_type
                id_node["symbol_entry"] = entry
                id_node["attrs"] = {"kind": "variable", "type": declared_type}

        node["type"] = "ERROR" if rejected_redeclaration else declared_type
        node["symbol_entry"] = entry
        node["attrs"] = {
            "kind": "variable",
            "type": declared_type,
            "scope": entry["scope"] if entry is not None else "-",
        }
        if rejected_redeclaration:
            node["attrs"]["redecl"] = "ERROR (duplicate)"

        if expr is not None and source_type != "ERROR" and not is_compatible(declared_type, source_type):
            line, col = _node_pos(expr)
            report_error(
                line,
                col,
                f"Type mismatch: variable '{id_tok.lexeme}' is declared as {declared_type}, "
                f"but a {source_type} value was provided.",
            )
            node["type"] = "ERROR"
            node["attrs"]["init_check"] = f"ERROR ({source_type} -> {declared_type})"
        elif expr is not None and not rejected_redeclaration and source_type != "ERROR":
            val = _extract_literal_value(expr)
            if val != "-":
                update_entry_value(entry, val)
                node["val"] = val
                id_node["val"] = val

    def visit_expression(self, node):
        if node is None:
            return "ERROR"

        label = node.get("label")
        if label == "Expression" and node.get("children"):
            first = node["children"][0]
            if first.get("label") == "Assignment":
                res = self.visit_assignment(first)
            else:
                res = self.visit_expression(first)
            node["type"] = res
            if first.get("val") is not None:
                node["val"] = first["val"]
            node["attrs"] = {"type": res}
            return res

        if label == "Assignment":
            return self.visit_assignment(node)

        res = check_expression(node)
        node["type"] = res
        return res

    # SDD: Stmt -> ID = E
    def visit_assignment(self, node):
        children = node.get("children", [])
        if len(children) < 3:
            return check_expression(node)

        lhs = children[0]
        rhs = children[2]
        lhs_type = self.visit_expression(lhs)

        rhs_type = self.visit_expression(rhs)
        lhs_tok = _find_leaf_token(lhs)
        lhs_entry = lhs.get("symbol_entry")
        if lhs_entry is None:
            lhs_entry = _find_leaf_token(lhs)

        if lhs_tok is not None:
            if lhs_entry is not None and not isinstance(lhs_entry, dict):
                lhs_entry = lookup(lhs_tok.lexeme)
            if lhs_entry is None:
                entry = lookup(lhs_tok.lexeme)
                if entry is not None:
                    lhs["symbol_entry"] = entry
                    lhs_type = entry["type"]

        op_node = children[1]
        op_tok = _node_token(op_node)
        if op_tok is not None and op_tok.lexeme != "=":
            base_op = op_tok.lexeme[0]
            effective_rhs = type_of_binary(base_op, lhs_type, rhs_type, op_tok.line, op_tok.column)
        else:
            effective_rhs = rhs_type

        if lhs_type != "ERROR" and effective_rhs != "ERROR" and not is_compatible(lhs_type, effective_rhs):
            line, col = _node_pos(rhs)
            report_error(
                line,
                col,
                f"Type mismatch: cannot assign '{effective_rhs}' to '{lhs_type}'.",
            )
            effective_rhs = "ERROR"
        elif op_tok is not None and op_tok.lexeme == "=" and isinstance(lhs_entry, dict) and effective_rhs != "ERROR":
            val = _extract_literal_value(rhs)
            if val != "-":
                update_entry_value(lhs_entry, val)
                node["val"] = val

        final_type = "ERROR" if (lhs_type == "ERROR" or effective_rhs == "ERROR") else lhs_type
        node["type"] = final_type
        node["attrs"] = {"type": final_type}
        return final_type

    def _visit_condition(self, node, keyword):
        expr = next((child for child in node.get("children", []) if child.get("label") in (
            "Expression", "Assignment", "LogicalOr", "Additive", "Postfix"
        ) and child.get("label") != "Block"), None)
        if expr is None:
            return
        expr_type = self.visit_expression(expr)
        if expr_type != "ERROR" and expr_type != "boolean":
            line, col = _node_pos(expr)
            report_error(
                line,
                col,
                f"Condition must be boolean at '{keyword}' statement. Found {expr_type}, expected boolean.",
            )

    def visit_if(self, node):
        children = node.get("children", [])
        expr_index = next((i for i, child in enumerate(children) if child.get("label") == "Expression"), None)
        if expr_index is not None:
            expr_type = self.visit_expression(children[expr_index])
            node["attrs"] = {"cond.type": expr_type}
            if expr_type != "ERROR" and expr_type != "boolean":
                line, col = _node_pos(children[expr_index])
                report_error(line, col, f"Condition must be boolean. Found {expr_type}, expected boolean.")
                node["type"] = "ERROR"

        for child in children:
            if child.get("label") == "Block":
                self.visit_block(child)
            elif child.get("label") in (
                "IfStmt", "WhileStmt", "ForStmt", "LocalDecl",
                "ReturnStmt", "ExpressionStmt", "EmptyStmt",
            ):
                self.visit_node(child)

    def visit_while(self, node):
        children = node.get("children", [])
        expr_index = next((i for i, child in enumerate(children) if child.get("label") == "Expression"), None)
        if expr_index is not None:
            expr_type = self.visit_expression(children[expr_index])
            node["attrs"] = {"cond.type": expr_type}
            if expr_type != "ERROR" and expr_type != "boolean":
                line, col = _node_pos(children[expr_index])
                report_error(line, col, f"Condition must be boolean. Found {expr_type}, expected boolean.")
                node["type"] = "ERROR"
        for child in children:
            if child.get("label") == "Block":
                self.visit_block(child)
            elif child.get("label") in (
                "IfStmt", "WhileStmt", "ForStmt", "LocalDecl",
                "ReturnStmt", "ExpressionStmt", "EmptyStmt",
            ):
                self.visit_node(child)

    def visit_for(self, node):
        enter_scope("for")
        node["attrs"] = {"scope": "for"}
        children = node.get("children", [])

        for child in children:
            label = child.get("label")
            if label == "ForInit":
                init_children = child.get("children", [])
                if init_children and init_children[0].get("label") == "Type":
                    self.visit_var_decl(child)
                else:
                    expr = next((item for item in init_children if item.get("label") == "Expression"), None)
                    if expr is not None:
                        self.visit_expression(expr)
            elif label == "ForCondition":
                expr = next((item for item in child.get("children", []) if item.get("label") == "Expression"), None)
                if expr is not None:
                    expr_type = self.visit_expression(expr)
                    child["type"] = expr_type
                    node["attrs"]["cond.type"] = expr_type
                    if expr_type != "ERROR" and expr_type != "boolean":
                        line, col = _node_pos(expr)
                        report_error(line, col, f"Condition must be boolean. Found {expr_type}, expected boolean.")
                        child["type"] = "ERROR"
                        node["type"] = "ERROR"
            elif label == "ForUpdate":
                expr = next((item for item in child.get("children", []) if item.get("label") == "Expression"), None)
                if expr is not None:
                    self.visit_expression(expr)
            elif label == "Block":
                self.visit_block(child)
            elif label in (
                "LocalDecl", "IfStmt", "WhileStmt", "ForStmt",
                "ReturnStmt", "ExpressionStmt", "EmptyStmt",
            ):
                self.visit_node(child)

        exit_scope()

    # SDD: ReturnStmt -> return [E] ;
    def visit_return(self, node):
        expr = next((child for child in node.get("children", []) if child.get("label") == "Expression"), None)
        expected = self._current_method["return_type"] if self._current_method is not None else "void"
        if expr is None:
            node["type"] = "void"
            node["attrs"] = {"actual": "void", "expected": expected}
            if expected != "void":
                line, col = _node_pos(node)
                report_error(
                    line,
                    col,
                    f"Missing return value: method '{self._current_method['name']}' expects '{expected}'.",
                )
                node["type"] = "ERROR"
            return

        actual = self.visit_expression(expr)
        node["type"] = actual
        if expr.get("val") is not None:
            node["val"] = expr["val"]
        node["attrs"] = {"actual": actual, "expected": expected}
        if actual == "ERROR":
            return
        if expected == "void":
            line, col = _node_pos(expr)
            report_error(
                line,
                col,
                f"Void method '{self._current_method['name'] if self._current_method else ''}' "
                f"must not return a value.",
            )
            node["type"] = "ERROR"
        elif not is_compatible(expected, actual):
            line, col = _node_pos(expr)
            report_error(
                line,
                col,
                f"Type mismatch: method '{self._current_method['name']}' expects '{expected}', "
                f"but got '{actual}'.",
            )
            node["type"] = "ERROR"

    def _method_guarantees_return(self, statement_list):
        if statement_list is None:
            return False
        for child in statement_list.get("children", []):
            label = child.get("label")
            if label == "ReturnStmt":
                return True
            if label == "IfStmt":
                children = child.get("children", [])
                blocks = [item for item in children if item.get("label") == "Block"]
                if len(blocks) >= 2:
                    then_list = _first_child(blocks[0], "StatementList")
                    else_list = _first_child(blocks[1], "StatementList")
                    if (
                        self._method_guarantees_return(then_list)
                        and self._method_guarantees_return(else_list)
                    ):
                        return True
                if blocks:
                    children_before = _first_child(blocks[0], "StatementList")
                    # An else-if can still guarantee return in a nested IfStmt.
                    for item in children:
                        if item.get("label") == "IfStmt":
                            return self._method_guarantees_return(
                                _first_child(item, "StatementList")
                            )
                    if children_before is not None:
                        pass
        return False
