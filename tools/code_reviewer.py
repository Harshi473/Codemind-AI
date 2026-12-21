
import ast
import re
from pathlib import Path
from datetime import datetime


def extract_python_code(code):
    """Extract Python code from an AI response containing Markdown fences."""
    match = re.search(
        r"```(?:python)?\s*(.*?)```",
        code,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return code.strip()


def get_definitions(code):
    """Get top-level function and class names from Python source code."""
    tree = ast.parse(code)

    functions = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    classes = {
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }

    return functions, classes


def validate_suggested_code(original_code, suggested_code):
    """Check syntax and ensure existing functions/classes are preserved."""
    try:
        original_functions, original_classes = get_definitions(original_code)
    except SyntaxError as error:
        return False, f"Original file has a syntax error: {error}"

    try:
        suggested_functions, suggested_classes = get_definitions(
            suggested_code
        )
    except SyntaxError as error:
        return False, f"Suggested code has a syntax error: {error}"

    missing_functions = original_functions - suggested_functions
    missing_classes = original_classes - suggested_classes

    print("\n===== AI FIX VALIDATION =====")

    print("Python syntax valid: Pass")

    for name in sorted(original_functions):
        result = "Pass" if name in suggested_functions else "Fail"
        print(f"Original function '{name}' preserved: {result}")

    for name in sorted(original_classes):
        result = "Pass" if name in suggested_classes else "Fail"
        print(f"Original class '{name}' preserved: {result}")

    if missing_functions or missing_classes:
        print("\nApply fix: Blocked")

        if missing_functions:
            print(
                "Missing functions:",
                ", ".join(sorted(missing_functions))
            )

        if missing_classes:
            print(
                "Missing classes:",
                ", ".join(sorted(missing_classes))
            )

        return False, "Suggested code does not preserve all existing definitions."

    print("Apply fix: Allowed")
    return True, "All existing functions and classes are preserved."


def save_suggested_code(project_path, file_name, suggested_code):
    """Validate and save AI-suggested code without changing the original."""
    project_root = Path(project_path).resolve()
    original_path = (project_root / file_name).resolve()

    if not original_path.is_relative_to(project_root):
        return "Error: Invalid source file path."

    if not original_path.is_file() or original_path.suffix != ".py":
        return "Error: Original Python file not found."

    original_code = original_path.read_text(encoding="utf-8")
    suggested_code = extract_python_code(suggested_code)

    is_valid, message = validate_suggested_code(
        original_code,
        suggested_code
    )

    if not is_valid:
        return f"Fix rejected: {message}"

    review_folder = project_root / "review"
    review_folder.mkdir(parents=True, exist_ok=True)

    suggested_path = review_folder / f"suggested_{original_path.name}"
    suggested_path.write_text(suggested_code, encoding="utf-8")

    return (
        "Suggested code saved successfully.\n"
        f"Review file: {suggested_path}"
    )


def apply_approved_fix(project_path, file_name):
    """Apply a validated suggestion after the user approves it."""
    project_root = Path(project_path).resolve()
    original_path = (project_root / file_name).resolve()

    if not original_path.is_relative_to(project_root):
        return "Error: Invalid source file path."

    if not original_path.is_file() or original_path.suffix != ".py":
        return "Error: Original Python file not found."

    review_folder = project_root / "review"
    suggested_path = review_folder / f"suggested_{original_path.name}"

    if not suggested_path.is_file():
        return "Error: Suggested code file not found."

    original_code = original_path.read_text(encoding="utf-8")
    suggested_code = suggested_path.read_text(encoding="utf-8")

    is_valid, message = validate_suggested_code(
        original_code,
        suggested_code
    )

    if not is_valid:
        return f"Fix blocked: {message}"

    # Create a backup before changing the original file.
    backup_folder = project_root / "backups"
    backup_folder.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = backup_folder / f"{original_path.stem}_{timestamp}.py"

    backup_path.write_text(original_code, encoding="utf-8")

    original_path.write_text(suggested_code, encoding="utf-8")

    return (
        "Approved fix applied successfully!\n"
        f"Backup saved at: {backup_path}\n"
        f"Updated file: {original_path}"
    )


def restore_backup(project_path, file_name, backup_name):
    """Restore the original file from a saved backup."""
    project_root = Path(project_path).resolve()
    original_path = (project_root / file_name).resolve()

    if not original_path.is_relative_to(project_root):
        return "Error: Invalid source file path."

    backup_folder = (project_root / "backups").resolve()
    backup_path = (backup_folder / Path(backup_name).name).resolve()

    if not backup_path.is_relative_to(backup_folder):
        return "Error: Invalid backup path."

    if not backup_path.is_file() or backup_path.suffix != ".py":
        return "Error: Backup file not found."

    backup_code = backup_path.read_text(encoding="utf-8")

    try:
        ast.parse(backup_code)
    except SyntaxError as error:
        return f"Error: Backup has invalid Python syntax: {error}"

    original_path.write_text(backup_code, encoding="utf-8")

    return "Original code restored successfully."
