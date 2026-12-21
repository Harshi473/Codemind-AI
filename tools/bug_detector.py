
import ast
from pathlib import Path


IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    "backups",
    "review",
    "tests"
}


class SmartBugDetector(ast.NodeVisitor):

    def __init__(self):
        self.bugs = []
        self.guarded_divisions = []
        self.current_function = "module"
        self.zero_checked = set()
        self.empty_checked = set()
        self.length_variables = {}

    def contains_raise(self, node):
        return any(
            isinstance(child, ast.Raise)
            for child in ast.walk(node)
        )

    def visit_FunctionDef(self, node):

        previous_function = self.current_function
        previous_zero = self.zero_checked
        previous_empty = self.empty_checked
        previous_lengths = self.length_variables

        self.current_function = node.name
        self.zero_checked = set()
        self.empty_checked = set()
        self.length_variables = {}

        # Detect guards throughout the function.
        for child in ast.walk(node):

            if not isinstance(child, ast.If):
                continue

            test = child.test

            # Example: if b == 0: raise ValueError
            if isinstance(test, ast.Compare):

                if (
                    isinstance(test.left, ast.Name)
                    and len(test.ops) == 1
                    and isinstance(test.ops[0], ast.Eq)
                    and len(test.comparators) == 1
                    and isinstance(test.comparators[0], ast.Constant)
                    and test.comparators[0].value == 0
                    and self.contains_raise(child)
                ):

                    self.zero_checked.add(test.left.id)

            # Example: if not numbers: raise ValueError
            elif isinstance(test, ast.UnaryOp):

                if (
                    isinstance(test.op, ast.Not)
                    and isinstance(test.operand, ast.Name)
                    and self.contains_raise(child)
                ):

                    self.empty_checked.add(test.operand.id)

        # Recognize: length = len(numbers)
        for child in ast.walk(node):

            if not isinstance(child, ast.Assign):
                continue

            value = child.value

            if (
                isinstance(value, ast.Call)
                and isinstance(value.func, ast.Name)
                and value.func.id == "len"
                and value.args
                and isinstance(value.args[0], ast.Name)
            ):

                collection = value.args[0].id

                if collection in self.empty_checked:

                    for target in child.targets:

                        if isinstance(target, ast.Name):

                            self.length_variables[target.id] = collection

        self.generic_visit(node)

        self.current_function = previous_function
        self.zero_checked = previous_zero
        self.empty_checked = previous_empty
        self.length_variables = previous_lengths

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)

    def visit_BinOp(self, node):

        if isinstance(node.op, ast.Div):

            denominator = node.right

            # Case 1: denominator is a variable
            if isinstance(denominator, ast.Name):

                variable = denominator.id

                if variable in self.zero_checked:

                    self.guarded_divisions.append(
                        f"Line {node.lineno}: Division by "
                        f"'{variable}' in function "
                        f"'{self.current_function}' "
                        f"has a detected zero-check guard."
                    )

                elif variable in self.length_variables:

                    collection = self.length_variables[variable]

                    self.guarded_divisions.append(
                        f"Line {node.lineno}: Division by "
                        f"'{variable}' (length of '{collection}') "
                        f"in function '{self.current_function}' "
                        f"has a detected empty-collection guard."
                    )

                else:

                    self.bugs.append(
                        f"Line {node.lineno}: Potential division "
                        f"by zero using variable '{variable}' "
                        f"in function '{self.current_function}'."
                    )

            # Case 2: denominator is len(collection)
            elif (
                isinstance(denominator, ast.Call)
                and isinstance(denominator.func, ast.Name)
                and denominator.func.id == "len"
                and denominator.args
                and isinstance(denominator.args[0], ast.Name)
            ):

                collection = denominator.args[0].id

                if collection in self.empty_checked:

                    self.guarded_divisions.append(
                        f"Line {node.lineno}: Division by "
                        f"len({collection}) in function "
                        f"'{self.current_function}' "
                        f"has a detected empty-collection guard."
                    )

                else:

                    self.bugs.append(
                        f"Line {node.lineno}: Potential division "
                        f"by zero if '{collection}' is empty "
                        f"in function '{self.current_function}'."
                    )

            # Case 3: Constant zero denominator
            elif (
                isinstance(denominator, ast.Constant)
                and isinstance(denominator.value, (int, float))
                and denominator.value == 0
            ):

                self.bugs.append(
                    f"Line {node.lineno}: Division by constant "
                    f"zero in function '{self.current_function}'."
                )

        self.generic_visit(node)


def detect_bugs(project_path):

    try:
        root = Path(project_path).resolve()

        if not root.exists() or not root.is_dir():
            return "Error: Project folder not found."

    except (OSError, TypeError, ValueError) as error:
        return f"Error: Invalid project path: {error}"

    report = []
    total_bugs = 0
    total_guarded = 0
    scanned_files = 0

    print("\n[Smart Bug Detector] Starting analysis...")

    for file_path in root.rglob("*.py"):

        try:

            if file_path.is_symlink():
                continue

            relative_path = file_path.relative_to(root)

            if any(
                part in IGNORED_DIRS
                for part in relative_path.parts
            ):
                continue

            if not file_path.is_file():
                continue

            scanned_files += 1

            print(
                f"[Smart Bug Detector] Checking: "
                f"{relative_path}"
            )

            source_code = file_path.read_text(
                encoding="utf-8"
            )

            tree = ast.parse(source_code)

        except SyntaxError as error:

            report.append(
                f"\nFile: {relative_path}\n"
                f"  - Syntax Error at line "
                f"{error.lineno}: {error.msg}"
            )

            total_bugs += 1
            continue

        except (OSError, UnicodeDecodeError) as error:

            report.append(
                f"\nFile: {relative_path}\n"
                f"  - Unable to analyze file: {error}"
            )

            continue

        detector = SmartBugDetector()
        detector.visit(tree)

        if detector.bugs:

            report.append(f"\nFile: {relative_path}")

            for bug in detector.bugs:
                report.append(f"  - {bug}")
                total_bugs += 1

        if detector.guarded_divisions:

            report.append(
                f"\nGuarded Operations: {relative_path}"
            )

            for guarded in detector.guarded_divisions:
                report.append(f"  - {guarded}")
                total_guarded += 1

    report.insert(
        0,
        "\n===== SMART BUG DETECTION REPORT ====="
    )

    report.append("\n===== SMART ANALYSIS SUMMARY =====")
    report.append(f"Python files scanned: {scanned_files}")
    report.append(f"Potential issues found: {total_bugs}")
    report.append(f"Guarded divisions detected: {total_guarded}")

    report.append(
        "\nNote: This detector uses static AST pattern matching. "
        "It cannot prove runtime safety or detect every bug."
    )

    if total_bugs == 0:
        report.append(
            "\nNo unguarded division patterns detected."
        )

    return "\n".join(report)
