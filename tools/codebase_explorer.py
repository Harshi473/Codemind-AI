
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

MAX_FILE_SIZE = 15000


def list_python_files(project_path):

    try:
        root = Path(project_path).resolve()

        if not root.exists() or not root.is_dir():
            print(f"Project folder not found: {root}")
            return []

        files = []

        for path in root.rglob("*.py"):

            try:
                # Skip symbolic links
                if path.is_symlink():
                    continue

                relative_path = path.relative_to(root)

                # Skip ignored folders
                if any(part in IGNORED_DIRS for part in relative_path.parts):
                    continue

                if path.is_file():
                    files.append(str(relative_path))

            except (OSError, ValueError):
                continue

        if not files:
            print("No Python source files found.")
            return []

        return sorted(files)

    except (OSError, TypeError, ValueError) as error:
        print(f"Project exploration failed: {error}")
        return []


def read_python_file(project_path, file_name):

    try:
        root = Path(project_path).resolve()

        if not root.exists() or not root.is_dir():
            return "Project folder not found."

        target = (root / file_name).resolve()

        # Prevent access outside the project folder
        if not target.is_relative_to(root) or target == root:
            return "Access denied."

        if not target.exists() or not target.is_file():
            return "File not found."

        if target.suffix.lower() != ".py":
            return "Only Python files allowed."

        relative_path = target.relative_to(root)

        # Prevent reading ignored folders
        if any(part in IGNORED_DIRS for part in relative_path.parts):
            return "Access denied."

        # Prevent reading symbolic links
        if (root / file_name).is_symlink():
            return "Access denied."

        if target.stat().st_size > MAX_FILE_SIZE:
            return (
                f"File is too large. Maximum allowed size "
                f"is {MAX_FILE_SIZE} bytes."
            )

        return target.read_text(encoding="utf-8")

    except UnicodeDecodeError:
        return "Unable to read file: Invalid text encoding."

    except (OSError, TypeError, ValueError) as error:
        return f"Unable to read file: {error}"
