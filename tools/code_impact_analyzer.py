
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


class FunctionAnalyzer(ast.NodeVisitor):

    def __init__(self):
        self.functions = set()
        self.calls = set()

    def visit_FunctionDef(self, node):
        self.functions.add(node.name)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self.functions.add(node.name)
        self.generic_visit(node)

    def visit_Call(self, node):

        if isinstance(node.func, ast.Name):
            self.calls.add(node.func.id)

        elif isinstance(node.func, ast.Attribute):
            self.calls.add(node.func.attr)

        self.generic_visit(node)


def analyze_change_impact(project_path, target_function):

    try:
        root = Path(project_path).resolve()

        if not root.is_dir():
            return "Error: Project folder not found."

    except (OSError, TypeError, ValueError) as error:
        return f"Error: Invalid project path: {error}"

    # Support one function or multiple functions
    if isinstance(target_function, str):
        targets = [target_function]

    elif isinstance(target_function, (list, tuple, set)):
        targets = list(target_function)

    else:
        return "Error: Target function must be a string or a collection of strings."

    targets = sorted(set(targets))

    if not targets:
        return "Error: No target functions provided."

    if not all(
        isinstance(name, str) and name.strip()
        for name in targets
    ):
        return "Error: Every target function must be a non-empty string."

    definitions = {}
    dependencies = {}
    syntax_errors = []
    scanned_files = 0

    print("\n[Code Impact Analyzer] Starting analysis...")

    # STEP 1: Explore Python files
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

            relative_name = str(relative_path)

            source_code = file_path.read_text(
                encoding="utf-8"
            )

            tree = ast.parse(source_code)
            scanned_files += 1

        except SyntaxError as error:
            syntax_errors.append(
                f"{relative_path}: Syntax error at line "
                f"{error.lineno}: {error.msg}"
            )
            continue

        except (OSError, UnicodeDecodeError) as error:
            syntax_errors.append(
                f"{file_path.name}: Unable to read file: {error}"
            )
            continue

        analyzer = FunctionAnalyzer()
        analyzer.visit(tree)

        # STEP 2: Store function definitions
        for function_name in analyzer.functions:

            definitions.setdefault(
                function_name, []
            ).append(relative_name)

        # STEP 3: Store function dependencies
        dependencies[relative_name] = analyzer.calls

    # STEP 4: Prepare report
    report = []

    report.append("\n===== CHANGE IMPACT ANALYSIS =====")
    report.append(f"Python files scanned: {scanned_files}")

    for target in targets:

        report.append(f"\nTarget Function: {target}")

        if target not in definitions:
            report.append(
                f" - Function '{target}' was not found."
            )
            continue

        report.append("\nFunction Definition Locations:")

        for file_name in sorted(definitions[target]):
            report.append(f" - {file_name}")

        # STEP 5: Find direct callers
        impacted_files = []

        for file_name, called_functions in dependencies.items():

            if target in called_functions:
                impacted_files.append(file_name)

        report.append("\nPotential Dependent Files:")

        if impacted_files:

            for file_name in sorted(set(impacted_files)):
                report.append(f" - {file_name}")

        else:
            report.append(
                " - No direct function callers detected."
            )

        report.append("\nImpact Summary:")

        report.append(
            f" - Definition locations: "
            f"{len(definitions[target])}"
        )

        report.append(
            f" - Potential dependent files: "
            f"{len(set(impacted_files))}"
        )

    report.append(
        "\nRecommendation: Review dependent code and "
        "rerun relevant tests after making changes."
    )

    if syntax_errors:
        report.append("\nFiles skipped due to errors:")
        report.extend(syntax_errors)

    report.append(
        "\nNote: This is static analysis. Dynamic calls, "
        "runtime dependencies, and indirect effects "
        "may not be detected."
    )

    return "\n".join(report)
