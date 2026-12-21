
import ast
import json
import os
import re
import time
import shutil

from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from google import genai


load_dotenv()


class TaskCodeGenerator:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. Check your .env file."
            )

        self.client = genai.Client(api_key=api_key)

        self.model = "gemini-3.5-flash-lite"

        self.output_root = Path("generated_projects")

        self.max_files = 15
        self.max_file_size = 50000

    # ==================================================
    # 1. CREATE PROJECT NAME
    # ==================================================

    def create_project_name(self, task):

        name = task.lower()

        name = re.sub(
            r"[^a-z0-9]+",
            "_",
            name
        )

        name = name.strip("_")

        if not name:
            name = "generated_project"

        return name[:40]

    # ==================================================
    # 2. BUILD AI PROMPT
    # ==================================================

    def build_prompt(self, task):

        return f"""
You are a professional Python software developer.

Your job is to build a complete, functional Python project.

USER TASK:
{task}

PROJECT REQUIREMENTS:

1. Understand the complete user requirement.
2. Generate all necessary project files.
3. Use clean and modular Python code.
4. Include input validation.
5. Include proper exception handling.
6. Use meaningful function and class names.
7. Include a README.md.
8. Include suitable pytest test files.
9. Do not include API keys or passwords.
10. Do not use placeholder implementations.
11. Ensure every Python file has valid syntax.
12. Ensure imports between project files work correctly.
13. Use relative imports or imports compatible with running
    the project from its root directory.
14. Do not use Markdown fences inside JSON string values
    unless they are part of documentation.

Return ONLY valid JSON in this format:

{{
    "project_name": "project_name",
    "files": [
        {{
            "path": "main.py",
            "content": "complete Python source code"
        }},
        {{
            "path": "README.md",
            "content": "project documentation"
        }},
        {{
            "path": "tests/test_main.py",
            "content": "complete pytest tests"
        }}
    ]
}}

IMPORTANT:

- Do not add explanations outside JSON.
- Do not wrap the complete JSON in Markdown fences.
- Use relative file paths only.
- Never use absolute paths.
- Never use parent directory references.
- Do not generate duplicate file paths.
"""

    # ==================================================
    # 3. CALL GEMINI WITH AUTOMATIC RETRIES
    # ==================================================

    def generate_ai_response(self, prompt):

        for attempt in range(3):

            try:

                print(
                    f"\n[Task Generator] Gemini attempt "
                    f"{attempt + 1}/3..."
                )

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )

                if not response or not response.text:

                    raise ValueError(
                        "Gemini returned an empty response."
                    )

                return response.text

            except Exception as error:

                error_message = str(error).upper()

                temporary_error = (
                    "503" in error_message
                    or "UNAVAILABLE" in error_message
                    or "429" in error_message
                    or "RESOURCE_EXHAUSTED" in error_message
                )

                if temporary_error and attempt < 2:

                    wait_time = 5 * (attempt + 1)

                    print(
                        "[Task Generator] Gemini temporarily unavailable."
                    )

                    print(
                        f"[Task Generator] Retrying in {wait_time} seconds..."
                    )

                    time.sleep(wait_time)

                else:
                    raise

        raise RuntimeError(
            "Gemini failed after multiple attempts."
        )

    # ==================================================
    # 4. EXTRACT JSON RESPONSE
    # ==================================================

    def extract_json(self, response_text):

        text = response_text.strip()

        text = re.sub(
            r"^```(?:json)?\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"\s*```$",
            "",
            text
        )

        try:

            return json.loads(text)

        except json.JSONDecodeError:

            start = text.find("{")
            end = text.rfind("}")

            if start == -1 or end == -1:

                raise ValueError(
                    "Gemini did not return valid JSON."
                )

            return json.loads(
                text[start:end + 1]
            )

    # ==================================================
    # 5. VALIDATE GENERATED PROJECT
    # ==================================================

    def validate_response(self, data):

        if not isinstance(data, dict):

            raise ValueError(
                "Invalid project response."
            )

        files = data.get("files")

        if not isinstance(files, list) or not files:

            raise ValueError(
                "No project files were generated."
            )

        if len(files) > self.max_files:

            raise ValueError(
                f"Maximum {self.max_files} files allowed."
            )

        validated_files = []
        seen_paths = set()

        allowed_extensions = {
            ".py",
            ".md",
            ".txt",
            ".json"
        }

        for item in files:

            if not isinstance(item, dict):

                raise ValueError(
                    "Invalid file entry."
                )

            relative_path = item.get("path")
            content = item.get("content")

            if not isinstance(relative_path, str):

                raise ValueError(
                    "Invalid file path."
                )

            if not isinstance(content, str):

                raise ValueError(
                    "Invalid file content."
                )

            relative_path = relative_path.replace("\\", "/")

            path = Path(relative_path)

            if (
                not relative_path
                or path.is_absolute()
                or ".." in path.parts
                or ":" in relative_path
                or relative_path.startswith("/")
                or "\x00" in relative_path
            ):

                raise ValueError(
                    f"Unsafe file path: {relative_path}"
                )

            if path.suffix.lower() not in allowed_extensions:

                raise ValueError(
                    f"Unsupported file type: {path.suffix}"
                )

            normalized_path = path.as_posix().lower()

            if normalized_path in seen_paths:

                raise ValueError(
                    f"Duplicate file path: {relative_path}"
                )

            seen_paths.add(normalized_path)

            if len(content.encode("utf-8")) > self.max_file_size:

                raise ValueError(
                    f"File too large: {relative_path}"
                )

            if path.suffix.lower() == ".py":

                try:

                    ast.parse(content)

                except SyntaxError as error:

                    raise ValueError(
                        f"Python syntax error in {relative_path}: "
                        f"line {error.lineno}: {error.msg}"
                    )

            validated_files.append(
                (relative_path, content)
            )

        return validated_files

    # ==================================================
    # 6. SAVE GENERATED PROJECT
    # ==================================================

    def save_project(self, project_name, files):

        self.output_root.mkdir(
            parents=True,
            exist_ok=True
        )

        safe_name = self.create_project_name(
            project_name
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        project_folder = (
            self.output_root /
            f"{safe_name}_{timestamp}"
        )

        project_folder.mkdir(
            parents=False,
            exist_ok=False
        )

        saved_files = []

        try:

            root = project_folder.resolve()

            for relative_path, content in files:

                destination = project_folder / relative_path

                destination.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Prevent writing outside the project folder.
                resolved_destination = destination.resolve()

                if not resolved_destination.is_relative_to(root):

                    raise ValueError(
                        f"File path escapes project folder: {relative_path}"
                    )

                destination.write_text(
                    content,
                    encoding="utf-8"
                )

                saved_files.append(
                    str(destination)
                )

            return project_folder, saved_files

        except Exception:

            shutil.rmtree(
                project_folder,
                ignore_errors=True
            )

            raise

    # ==================================================
    # 7. GENERATE AND VALIDATE COMPLETE PROJECT
    # ==================================================

    def generate_project(self, task):

        if not isinstance(task, str) or not task.strip():

            return {
                "success": False,
                "message": "Please enter a valid project task.",
                "project_path": None,
                "files": []
            }

        feedback = ""

        for generation_attempt in range(1, 4):

            try:

                print("\n===== AI PROJECT GENERATION =====")

                print(
                    f"[Task Generator] Project generation "
                    f"attempt {generation_attempt}/3"
                )

                print(
                    "[Task Generator] Understanding user task..."
                )

                prompt = self.build_prompt(task)

                if feedback:

                    prompt += f"""

IMPORTANT CORRECTIONS FROM THE PREVIOUS ATTEMPT:

The previous project failed validation.

ERROR:
{feedback}

Please regenerate the COMPLETE project.

Requirements:
- Correct every reported syntax error.
- Ensure every Python file is valid.
- Ensure imports are consistent.
- Ensure tests use the actual generated module names.
- Return complete source code for every file.
- Return only valid JSON.
"""

                print(
                    "[Task Generator] Connecting to Gemini..."
                )

                response_text = self.generate_ai_response(
                    prompt
                )

                print(
                    "[Task Generator] Processing AI response..."
                )

                project_data = self.extract_json(
                    response_text
                )

                project_name = project_data.get(
                    "project_name",
                    self.create_project_name(task)
                )

                print(
                    "[Task Generator] Validating generated files..."
                )

                files = self.validate_response(
                    project_data
                )

                print(
                    "[Task Generator] Saving project files..."
                )

                project_path, saved_files = self.save_project(
                    project_name,
                    files
                )

                print(
                    "\n===== PROJECT GENERATION SUCCESS ====="
                )

                for file in saved_files:

                    print(
                        "[Created]", file
                    )

                return {
                    "success": True,
                    "message": "Project generated successfully.",
                    "project_path": str(project_path),
                    "files": saved_files
                }

            except Exception as error:

                feedback = str(error)

                print(
                    f"\n[Task Generator] Attempt "
                    f"{generation_attempt} failed: {error}"
                )

                if generation_attempt < 3:

                    print(
                        "[Task Generator] Asking Gemini to "
                        "regenerate the complete project..."
                    )

                    time.sleep(2)

                else:

                    print(
                        "[Task Generator] All generation attempts failed."
                    )

        return {
            "success": False,
            "message": (
                "Project generation failed after 3 attempts. "
                f"Last error: {feedback}"
            ),
            "project_path": None,
            "files": []
        }
