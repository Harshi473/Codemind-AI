
import ast
import subprocess
import sys
from pathlib import Path


# ==========================================
# AUTOMATIC TEST GENERATOR
# ==========================================

def generate_tests(project_path, file_name):

    try:
        root = Path(project_path).resolve()

        if not root.is_dir():
            return "Error: Project folder not found."

        source_file = (root / file_name).resolve()

        if not source_file.is_relative_to(root):
            return "Error: File is outside the project."

        if not source_file.is_file() or source_file.suffix != ".py":
            return "Error: Valid Python file not found."

        if not source_file.stem.isidentifier():
            return "Error: Invalid Python module name."

        relative_source = source_file.relative_to(root)

        source = source_file.read_text(encoding="utf-8")
        tree = ast.parse(source)

    except SyntaxError as error:
        return f"Syntax error in source file: {error}"

    except (OSError, UnicodeDecodeError, TypeError, ValueError) as error:
        return f"Unable to inspect source file: {error}"

    # Detect top-level functions
    function_names = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    test_dir = root / "tests"

    try:
        test_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        return f"Unable to create test directory: {error}"

    # Preserve the existing test_sample.py
    test_file = test_dir / f"test_{source_file.stem}_generated.py"

    source_path_literal = repr(str(relative_source))

    test_code = f'''
import importlib.util
from pathlib import Path
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = PROJECT_ROOT / {source_path_literal}

spec = importlib.util.spec_from_file_location(
    "target_module",
    SOURCE_FILE
)

target = importlib.util.module_from_spec(spec)
spec.loader.exec_module(target)


'''

    generated_count = 0

    # ======================================
    # DIVIDE TESTS
    # ======================================

    if "divide" in function_names:

        test_code += '''
def test_divide_normal():
    assert target.divide(10, 2) == 5


def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        target.divide(10, 0)


'''
        generated_count += 2

    # ======================================
    # GREET TEST
    # ======================================

    if "greet" in function_names:

        test_code += '''
def test_greet():
    result = target.greet("Harshi")
    assert result is None or isinstance(result, str)


'''
        generated_count += 1

    # ======================================
    # AVERAGE TESTS
    # ======================================

    if "calculate_average" in function_names:

        test_code += '''
def test_calculate_average():
    assert target.calculate_average([10, 20, 30]) == 20


def test_calculate_average_empty():
    with pytest.raises((ZeroDivisionError, ValueError)):
        target.calculate_average([])


'''
        generated_count += 2

    # ======================================
    # GENERIC IMPORT TEST
    # ======================================

    if generated_count == 0:

        test_code += '''
def test_module_import():
    assert target is not None


'''
        generated_count += 1

    try:
        test_file.write_text(test_code, encoding="utf-8")

    except OSError as error:
        return f"Unable to generate tests: {error}"

    return (
        f"Test file generated successfully: {test_file}\\n"
        f"Functions detected: {', '.join(function_names) or 'None'}\\n"
        f"Test cases generated: {generated_count}\\n"
        f"Existing test files were preserved."
    )


# ==========================================
# AUTOMATIC TEST EXECUTION
# ==========================================

def run_tests(project_path):

    try:
        root = Path(project_path).resolve()

        if not root.is_dir():
            return "Error: Project folder not found."

        test_dir = root / "tests"

        if (
            not test_dir.is_dir()
            or not list(test_dir.glob("test_*.py"))
        ):
            return "No test files found."

    except (OSError, TypeError, ValueError) as error:
        return f"Invalid project path: {error}"

    print("\\n[Test Generator] Running pytest...")

    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                str(test_dir),
                "-v"
            ],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=60
        )

        output = (
            result.stdout
            + "\\n"
            + result.stderr
            + f"\\nPytest exit code: {result.returncode}"
        )

        return output

    except subprocess.TimeoutExpired:
        return "Tests stopped: execution timed out."

    except OSError as error:
        return f"Unable to run pytest: {error}"


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    project = "workspace"

    print("\\n===== AUTOMATIC TEST GENERATOR =====")

    generation_result = generate_tests(
        project,
        "sample.py"
    )

    print(generation_result)

    print("\\n===== TEST RESULTS =====")
    print(run_tests(project))
