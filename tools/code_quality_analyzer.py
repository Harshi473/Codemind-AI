
import ast
from pathlib import Path
from collections import Counter


IGNORED_DIRS = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", ".pytest_cache",
    "backups", "review", "tests",
}


class CodeQualityAnalyzer(ast.NodeVisitor):

    def __init__(self):
        self.issues = []
        self.current_file = ""
        self.function_count = 0

    def visit_FunctionDef(self, node):
        self._analyze_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self._analyze_function(node)
        self.generic_visit(node)

    def _analyze_function(self, node):
        self.function_count += 1

        name = node.name
        line = node.lineno
        end_line = getattr(node, "end_lineno", line)
        length = end_line - line + 1

        if length > 30:
            self.add_issue(
                line, f"Function '{name}' is long ({length} lines)."
            )

        args = node.args

        parameter_count = (
            len(args.posonlyargs)
            + len(args.args)
            + len(args.kwonlyargs)
            + bool(args.vararg)
            + bool(args.kwarg)
        )

        if parameter_count > 5:
            self.add_issue(
                line,
                f"Function '{name}' has too many parameters "
                f"({parameter_count})."
            )

        if ast.get_docstring(node) is None:
            self.add_issue(
                line, f"Function '{name}' has no docstring."
            )

        defaults = list(args.defaults) + [
            default for default in args.kw_defaults
            if default is not None
        ]

        for default in defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add_issue(
                    line,
                    f"Function '{name}' uses a mutable default argument."
                )
                break

        nesting = self.calculate_nesting(node)

        if nesting > 3:
            self.add_issue(
                line,
                f"Function '{name}' has deep nesting ({nesting} levels)."
            )

        for child in ast.walk(node):
            if isinstance(child, ast.ExceptHandler):
                if child.type is None:
                    self.add_issue(
                        child.lineno,
                        f"Function '{name}' uses a bare except clause."
                    )
                elif (
                    isinstance(child.type, ast.Name)
                    and child.type.id == "Exception"
                ):
                    self.add_issue(
                        child.lineno,
                        f"Function '{name}' catches broad Exception."
                    )

    def add_issue(self, line, message):
        self.issues.append(
            f"{self.current_file}:{line} {message}"
        )

    def calculate_nesting(self, node):
        maximum = 0

        control_types = (
            ast.If, ast.For, ast.AsyncFor,
            ast.While, ast.With, ast.AsyncWith,
            ast.Try,
        )

        def check(body, level):
            nonlocal maximum

            for statement in body:

                if isinstance(statement, control_types):
                    new_level = level + 1
                    maximum = max(maximum, new_level)

                    check(statement.body, new_level)

                    if isinstance(
                        statement,
                        (ast.If, ast.For, ast.AsyncFor, ast.While)
                    ):
                        check(statement.orelse, new_level)

                    if isinstance(statement, ast.Try):
                        check(statement.finalbody, new_level)

                        for handler in statement.handlers:
                            check(handler.body, new_level)

                elif hasattr(ast, "Match") and isinstance(
                    statement, ast.Match
                ):
                    new_level = level + 1
                    maximum = max(maximum, new_level)

                    for case in statement.cases:
                        check(case.body, new_level)

                else:
                    for child in ast.iter_child_nodes(statement):
                        if isinstance(child, ast.stmt):
                            check([child], level)

        check(node.body, 0)
        return maximum


def analyze_code_quality(project_path):

    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        return "Error: Project folder not found."

    all_issues = []
    total_files = 0
    total_functions = 0

    print("\n[Code Quality Analyzer] Starting analysis...")

    try:
        python_files = sorted(root.rglob("*.py"))
    except OSError as error:
        return f"Error scanning project folder: {error}"

    for file_path in python_files:

        try:
            if file_path.is_symlink():
                continue

            relative = file_path.relative_to(root)

            if any(part in IGNORED_DIRS for part in relative.parts):
                continue

            relative_path = str(relative)

            print(
                f"[Code Quality Analyzer] Checking: {relative_path}"
            )

            source = file_path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative_path)

            total_files += 1

        except SyntaxError as error:
            all_issues.append(
                f"{relative_path}: Syntax error at "
                f"line {error.lineno}: {error.msg}"
            )
            continue

        except (OSError, UnicodeError, ValueError) as error:
            all_issues.append(
                f"{file_path}: Could not analyze file: {error}"
            )
            continue

        analyzer = CodeQualityAnalyzer()
        analyzer.current_file = relative_path
        analyzer.visit(tree)

        total_functions += analyzer.function_count
        all_issues.extend(analyzer.issues)

    report = [
        "\n===== CODE QUALITY ANALYSIS REPORT =====",
        f"Python files analyzed: {total_files}",
        f"Functions analyzed: {total_functions}",
        f"Quality issues found: {len(all_issues)}",
    ]

    if all_issues:
        report.append("\n===== QUALITY WARNINGS =====")
        report.extend(f"- {issue}" for issue in all_issues)
    else:
        report.append("\nNo basic code quality issues detected.")

    report.append(
        "\nNote: These are heuristic checks, "
        "not a complete software quality assessment."
    )

    return "\n".join(report)
