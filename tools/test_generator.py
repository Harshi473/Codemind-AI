
import ast
import os
import re
import subprocess
import sys
import time

from pathlib import Path

from google import genai


MODEL_NAME = "gemini-3.5-flash-lite"

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    "backups",
    "review"
}

MAX_FILES = 12
MAX_FILE_SIZE = 12000


def get_api_key():

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )

    if api_key:
        return api_key

    try:
        import streamlit as st

        api_key = (
            st.secrets.get("GEMINI_API_KEY")
            or st.secrets.get("GOOGLE_API_KEY")
        )

        return api_key

    except Exception:
        return None


def collect_project_context(project_path):

    root = Path(project_path).resolve()

    if not root.is_dir():
        return None, "Project folder not found."

    python_files = []

    for path in sorted(root.rglob("*.py")):

        try:

            if path.is_symlink():
                continue

            relative = path.relative_to(root)

            if any(
                part in IGNORED_DIRS
                for part in relative.parts
            ):
                continue

            if "tests" in relative.parts:
                continue

            if not path.is_file():
                continue

            if path.stat().st_size > MAX_FILE_SIZE:
                continue

            python_files.append(path)

        except (OSError, ValueError):
            continue

    if not python_files:
        return None, "No readable Python source files found."

    python_files.sort(
        key=lambda p: (
            p.name != "main.py",
            len(p.parts),
            str(p)
        )
    )

    context = []

    for path in python_files[:MAX_FILES]:

        try:

            code = path.read_text(
                encoding="utf-8"
            )

            relative = path.relative_to(root)

            context.append(
                f"\n===== FILE: {relative} =====\n"
                f"{code}\n"
            )

        except (OSError, UnicodeDecodeError):
            continue

    if not context:
        return None, "Unable to read project source files."

    return "\n".join(context), None


def extract_python_code(response_text):

    if not response_text:
        return ""

    code = response_text.strip()

    code = re.sub(
        r"^```(?:python)?\s*",
        "",
        code,
        flags=re.IGNORECASE
    )

    code = re.sub(
        r"\s*```$",
        "",
        code
    )

    return code.strip()


def validate_generated_tests(code):

    try:

        tree = ast.parse(code)

    except SyntaxError as error:

        return False, (
            f"Generated test code has syntax errors: {error}"
        )

    test_functions = [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    ]

    meaningful_tests = [
        name
        for name in test_functions
        if name not in (
            "test_module_import",
            "test_import"
        )
    ]

    if not meaningful_tests:

        return False, (
            "Gemini did not generate meaningful functional tests. "
            "Import-only tests are not accepted."
        )

    return True, (
        f"{len(meaningful_tests)} meaningful test cases generated."
    )


def generate_tests(project_path, file_name):

    root = Path(project_path).resolve()

    if not root.is_dir():
        return "[Test Generator] Project folder not found."

    source_file = (root / file_name).resolve()

    if not source_file.is_relative_to(root):
        return "[Test Generator] Invalid source file path."

    if not source_file.is_file():
        return "[Test Generator] Source file not found."

    if source_file.suffix.lower() != ".py":
        return "[Test Generator] Only Python files are supported."

    if any(
        part in IGNORED_DIRS
        for part in source_file.relative_to(root).parts
    ):
        return "[Test Generator] Source file is excluded."

    try:

        source_code = source_file.read_text(
            encoding="utf-8"
        )

        ast.parse(source_code)

    except SyntaxError as error:

        return (
            "[Test Generator] Source file has syntax errors: "
            f"{error}"
        )

    except (OSError, UnicodeDecodeError) as error:

        return (
            f"[Test Generator] Unable to read source file: {error}"
        )

    context, error = collect_project_context(root)

    if error:
        return f"[Test Generator] {error}"

    api_key = get_api_key()

    if not api_key:

        return (
            "[Test Generator] Gemini API key not found. "
            "Configure GEMINI_API_KEY in your environment "
            "or Streamlit secrets."
        )

    existing_tests = sorted(
        (root / "tests").glob("test_*.py")
    ) if (root / "tests").is_dir() else []

    existing_test_names = [
        path.name for path in existing_tests
    ]

    prompt = f"""
You are an expert Python QA engineer.

Generate meaningful pytest test cases for the given Python project.

TARGET FILE:
{source_file.relative_to(root)}

PROJECT SOURCE CODE:
{context}

EXISTING TEST FILES:
{existing_test_names}

REQUIREMENTS:

1. Generate tests for actual functions and behavior.
2. Do not generate import-only tests.
3. Do not duplicate tests already covered by existing test files.
4. Cover normal inputs, invalid inputs and edge cases.
5. Use pytest.
6. Use temporary databases or tmp_path for database tests.
7. Mock input(), external services and interactive operations when needed.
8. Do not execute the application's interactive main loop during import.
9. Use correct project imports.
10. Do not modify original project source files.
11. Do not create or delete existing test files.
12. Generate at least two meaningful tests if the target file has testable behavior.
13. If no meaningful behavior can be tested in the target file, explain that instead of creating fake tests.

Return ONLY Python pytest source code.
Do not use Markdown code fences.
"""

    try:

        client = genai.Client(
            api_key=api_key
        )

        response = None

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt
                )

                break

            except Exception as error:

                error_text = str(error).lower()

                temporary_error = any(
                    item in error_text
                    for item in (
                        "503",
                        "429",
                        "unavailable",
                        "high demand",
                        "resource_exhausted"
                    )
                )

                if not temporary_error or attempt == 2:
                    raise

                time.sleep(2 ** (attempt + 1))

        generated_code = extract_python_code(
            response.text
        )

        if not generated_code:

            return (
                "[Test Generator] Gemini returned empty test code."
            )

        valid, validation_message = (
            validate_generated_tests(generated_code)
        )

        if not valid:

            return (
                "[Test Generator] "
                + validation_message
            )

        test_dir = root / "tests"

        test_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        test_file = (
            test_dir
            / f"test_{source_file.stem}_ai_generated.py"
        )

        if test_file.exists():

            return (
                "[Test Generator] Existing AI-generated test file "
                "was preserved: "
                f"{test_file}\n"
                "Delete or rename that file manually if you want "
                "to generate a fresh version."
            )

        ast.parse(generated_code)

        test_file.write_text(
            generated_code + "\n",
            encoding="utf-8"
        )

        return (
            "[Test Generator] Meaningful test file generated successfully.\n"
            f"File: {test_file}\n"
            f"{validation_message}\n"
            "Existing test files were preserved."
        )

    except Exception as error:

        return (
            "[Test Generator] Test generation failed: "
            f"{error}"
        )


def run_tests(project_path):

    root = Path(project_path).resolve()

    if not root.is_dir():
        return "[Test Generator] Project folder not found."

    test_dir = root / "tests"

    if not test_dir.is_dir():

        return (
            "[Test Generator] No tests directory found. "
            "Test execution skipped."
        )

    test_files = list(
        test_dir.glob("test_*.py")
    )

    if not test_files:

        return (
            "[Test Generator] No pytest test files found. "
            "Test execution skipped."
        )

    print("\n[Test Generator] Running pytest...\n")

    try:

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                str(test_dir),
                "-v",
                "--tb=short"
            ],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=90
        )

        output = (
            result.stdout
            + "\n"
            + result.stderr
        )

        output += (
            f"\n\nPytest exit code: {result.returncode}"
        )

        return output

    except subprocess.TimeoutExpired:

        return (
            "[Test Generator] Test execution timed out "
            "after 90 seconds."
        )

    except Exception as error:

        return (
            "[Test Generator] Test execution failed: "
            f"{error}"
        )


if __name__ == "__main__":

    project = "workspace"

    generation_result = generate_tests(
        project,
        "sample.py"
    )

    print(generation_result)

    print(
        run_tests(project)
    )

