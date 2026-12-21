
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

        # Keep the model configuration used by your project.
        self.model = "gemini-3.5-flash-lite"

        self.output_root = Path("generated_projects")
        self.output_root.mkdir(parents=True, exist_ok=True)

        self.max_files = 15
        self.max_file_size = 50000
        self.max_attempts = 3

    # ========================================================
    # PROJECT NAME
    # ========================================================

    def create_project_name(self, task):

        name = re.sub(
            r"[^a-zA-Z0-9]+",
            "_",
            task.lower()
        )

        name = name.strip("_")

        return name[:40] or "generated_project"

    # ========================================================
    # INITIAL GENERATION PROMPT
    # ========================================================

    def build_prompt(self, task):

        return f"""
You are a senior Python software architect and developer.

Build a COMPLETE, FUNCTIONAL Python project for this task:

{task}

RETURN ONLY A VALID JSON OBJECT.

Required JSON structure:

{{
    "project_name": "project_name",
    "files": [
        {{
            "path": "main.py",
            "content": "complete source code"
        }},
        {{
            "path": "tests/test_main.py",
            "content": "complete pytest tests"
        }},
        {{
            "path": "README.md",
            "content": "documentation"
        }}
    ]
}}

STRICT REQUIREMENTS:

1. Generate complete working source code.
2. Generate all necessary project files.
3. Include pytest test files.
4. Every Python file must have valid Python syntax.
5. Use correct Python indentation.
6. Check all brackets, parentheses and quotation marks.
7. Use valid multiline strings.
8. Never put Markdown code fences inside Python files.
9. Never leave incomplete functions or placeholders.
10. Ensure imports match actual generated module names.
11. Ensure tests use existing functions and classes.
12. Avoid circular imports.
13. Use safe relative file paths.
14. Keep the project modular.
15. Include proper exception handling.
16. Do not include unnecessary dependencies.
17. Do not put explanations outside the JSON.
18. Do not use invalid JSON escape sequences.

IMPORTANT PYTHON RULES:

- Use four spaces for indentation.
- Close every bracket and parenthesis.
- Use valid single or double quoted strings.
- Use triple quotes for multiline strings.
- Do not mix Python code with Markdown.
- Check every Python file before returning.

Return the complete JSON project only.
"""

    # ========================================================
    # GEMINI REQUEST
    # ========================================================

    def generate_ai_response(self, prompt):

        for attempt in range(3):

            try:

                print(
                    f"[Task Generator] Gemini attempt "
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

                error_text = str(error)

                print(
                    f"[Task Generator] Gemini error: "
                    f"{error_text}"
                )

                temporary_errors = [
                    "503",
                    "UNAVAILABLE",
                    "429",
                    "RESOURCE_EXHAUSTED",
                    "INTERNAL",
                    "TIMEOUT"
                ]

                is_temporary = any(
                    item in error_text.upper()
                    for item in temporary_errors
                )

                if attempt < 2 and is_temporary:

                    wait_time = 5 * (attempt + 1)

                    print(
                        f"[Task Generator] Retrying in "
                        f"{wait_time} seconds..."
                    )

                    time.sleep(wait_time)

                    continue

                raise

        raise RuntimeError(
            "Gemini failed after multiple attempts."
        )

    # ========================================================
    # JSON EXTRACTION
    # ========================================================

    def extract_json(self, response_text):

        if not isinstance(response_text, str):

            raise ValueError(
                "Gemini response must be text."
            )

        text = response_text.strip()

        # Remove Markdown code fences if present.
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

            pass

        # Find the first valid JSON object.
        decoder = json.JSONDecoder()

        start = text.find("{")

        if start == -1:

            raise ValueError(
                "Gemini response does not contain JSON."
            )

        try:

            data, _ = decoder.raw_decode(text[start:])

            return data

        except json.JSONDecodeError as error:

            raise ValueError(
                f"Invalid JSON returned by Gemini: {error}"
            ) from error

    # ========================================================
    # VALIDATE FILE PATH
    # ========================================================

    def validate_file_path(self, file_path):

        if not isinstance(file_path, str):

            raise ValueError(
                "File path must be a string."
            )

        if not file_path.strip():

            raise ValueError(
                "File path cannot be empty."
            )

        relative = Path(file_path)

        if relative.is_absolute():

            raise ValueError(
                f"Absolute paths are not allowed: {file_path}"
            )

        if ".." in relative.parts:

            raise ValueError(
                f"Unsafe file path: {file_path}"
            )

        if not relative.parts:

            raise ValueError(
                f"Invalid file path: {file_path}"
            )

        if any(":" in part for part in relative.parts):

            raise ValueError(
                f"Invalid file path: {file_path}"
            )

        allowed_extensions = {
            ".py",
            ".md",
            ".txt",
            ".json"
        }

        if relative.suffix.lower() not in allowed_extensions:

            raise ValueError(
                f"Unsupported file type: {file_path}"
            )

        return relative

    # ========================================================
    # GET PYTHON SYNTAX ERRORS
    # ========================================================

    def get_syntax_error_details(self, data):

        details = []

        if not isinstance(data, dict):

            return details

        files = data.get("files", [])

        if not isinstance(files, list):

            return details

        for file_data in files:

            if not isinstance(file_data, dict):

                continue

            file_path = file_data.get("path", "")
            content = file_data.get("content", "")

            if (
                not isinstance(file_path, str)
                or not file_path.lower().endswith(".py")
                or not isinstance(content, str)
            ):

                continue

            try:

                compile(
                    content,
                    file_path,
                    "exec"
                )

            except SyntaxError as error:

                line_number = error.lineno or 1

                lines = content.splitlines()

                start = max(
                    0,
                    line_number - 4
                )

                end = min(
                    len(lines),
                    line_number + 3
                )

                context = "\n".join(
                    f"{index + 1}: {lines[index]}"
                    for index in range(start, end)
                )

                details.append({
                    "path": file_path,
                    "content": content,
                    "line": line_number,
                    "error": error.msg,
                    "context": context
                })

        return details

    # ========================================================
    # VALIDATE COMPLETE PROJECT
    # ========================================================

    def validate_response(self, data):

        if not isinstance(data, dict):

            raise ValueError(
                "Gemini response must be a JSON object."
            )

        files = data.get("files")

        if not isinstance(files, list) or not files:

            raise ValueError(
                "Project must contain a non-empty files list."
            )

        if len(files) > self.max_files:

            raise ValueError(
                f"Project exceeds maximum file limit "
                f"({self.max_files})."
            )

        seen_paths = set()

        for file_data in files:

            if not isinstance(file_data, dict):

                raise ValueError(
                    "Each file must be a JSON object."
                )

            file_path = file_data.get("path")
            content = file_data.get("content")

            relative = self.validate_file_path(file_path)

            if not isinstance(content, str):

                raise ValueError(
                    f"Invalid content for {file_path}."
                )

            normalized_path = relative.as_posix().lower()

            if normalized_path in seen_paths:

                raise ValueError(
                    f"Duplicate file path: {file_path}"
                )

            seen_paths.add(normalized_path)

            if len(content.encode("utf-8")) > self.max_file_size:

                raise ValueError(
                    f"File is too large: {file_path}"
                )

            if relative.suffix.lower() == ".py":

                try:

                    compile(
                        content,
                        file_path,
                        "exec"
                    )

                except SyntaxError as error:

                    raise ValueError(
                        f"Python syntax error in "
                        f"{file_path}: line "
                        f"{error.lineno}: {error.msg}"
                    ) from error

        return files

    # ========================================================
    # BUILD TARGETED REPAIR PROMPT
    # ========================================================

    def build_repair_prompt(
        self,
        task,
        syntax_errors
    ):

        error_sections = []

        for item in syntax_errors:

            error_sections.append(
                f"""
FILE TO REPAIR: {item["path"]}

SYNTAX ERROR:
Line {item["line"]}: {item["error"]}

ERROR CONTEXT:
{item["context"]}

COMPLETE ORIGINAL FILE:
{item["content"]}
"""
            )

        errors_text = "\n\n".join(error_sections)

        return f"""
You are an expert Python debugging engineer.

The following project was generated for this task:

{task}

The project contains Python syntax errors.

YOUR TASK:

Repair ONLY the invalid Python files listed below.

{errors_text}

STRICT RULES:

1. Correct every reported syntax error.
2. Preserve the original file paths exactly.
3. Preserve the original functionality.
4. Do not remove important functions or classes.
5. Check indentation carefully.
6. Check all brackets and parentheses.
7. Check all quotation marks.
8. Use valid Python multiline strings.
9. Do not add Markdown code fences.
10. Do not return explanations.
11. Do not rename the files.
12. Do not return unchanged files that were not listed.
13. Return complete corrected file contents, not partial snippets.
14. Make sure each corrected Python file can compile.

RETURN ONLY VALID JSON IN THIS FORMAT:

{{
    "files": [
        {{
            "path": "exact_original_file_path.py",
            "content": "complete corrected Python source code"
        }}
    ]
}}

Return every requested repaired file.
Do not return the complete project.
"""

    # ========================================================
    # MERGE REPAIRED FILES
    # ========================================================

    def merge_repaired_files(
        self,
        original_data,
        repair_data,
        syntax_errors
    ):

        original_files = original_data.get("files", [])

        repaired_files = repair_data.get("files", [])

        if not isinstance(repaired_files, list):

            raise ValueError(
                "Gemini repair response has no valid files list."
            )

        expected_paths = {
            item["path"]
            for item in syntax_errors
        }

        repaired_map = {}

        for item in repaired_files:

            if not isinstance(item, dict):

                continue

            path = item.get("path")
            content = item.get("content")

            if (
                not isinstance(path, str)
                or not isinstance(content, str)
            ):

                continue

            if path not in expected_paths:

                continue

            repaired_map[path] = content

        missing_files = expected_paths - set(repaired_map)

        if missing_files:

            raise ValueError(
                "Gemini did not repair all invalid files: "
                + ", ".join(sorted(missing_files))
            )

        merged_files = []

        for file_data in original_files:

            updated_file = file_data.copy()

            path = updated_file.get("path")

            if path in repaired_map:

                updated_file["content"] = repaired_map[path]

            merged_files.append(updated_file)

        result = original_data.copy()

        result["files"] = merged_files

        return result

    # ========================================================
    # SAVE PROJECT
    # ========================================================

    def save_project(self, project_name, files):

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        safe_name = self.create_project_name(
            project_name
        )

        folder_name = f"{safe_name}_{timestamp}"

        project_path = self.output_root / folder_name

        project_path.mkdir(
            parents=True,
            exist_ok=False
        )

        try:

            for file_data in files:

                relative_path = self.validate_file_path(
                    file_data["path"]
                )

                target_path = (
                    project_path / relative_path
                ).resolve()

                resolved_project = project_path.resolve()

                if (
                    target_path != resolved_project
                    and resolved_project not in target_path.parents
                ):

                    raise ValueError(
                        f"Unsafe output path: {relative_path}"
                    )

                target_path.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                target_path.write_text(
                    file_data["content"],
                    encoding="utf-8"
                )

            return project_path

        except Exception:

            shutil.rmtree(
                project_path,
                ignore_errors=True
            )

            raise

    # ========================================================
    # MAIN PROJECT GENERATION
    # ========================================================

    def generate_project(self, task):

        if not isinstance(task, str) or not task.strip():

            return {
                "success": False,
                "message": "Please enter a valid project task.",
                "project_path": None
            }

        print("\n===== AI PROJECT GENERATION =====")

        print(
            "[Task Generator] Understanding user task..."
        )

        base_prompt = self.build_prompt(task)

        last_error = ""

        for generation_attempt in range(self.max_attempts):

            try:

                print(
                    f"\n[Task Generator] Project generation "
                    f"attempt {generation_attempt + 1}/"
                    f"{self.max_attempts}..."
                )

                # --------------------------------------------
                # INITIAL GENERATION
                # --------------------------------------------

                response_text = self.generate_ai_response(
                    base_prompt
                )

                data = self.extract_json(response_text)

                # --------------------------------------------
                # SYNTAX VALIDATION
                # --------------------------------------------

                syntax_errors = (
                    self.get_syntax_error_details(data)
                )

                if syntax_errors:

                    print(
                        "[Task Generator] Python syntax errors found."
                    )

                    for item in syntax_errors:

                        print(
                            f"[Task Generator] Invalid file: "
                            f"{item['path']}"
                        )

                        print(
                            f"[Task Generator] Line "
                            f"{item['line']}: {item['error']}"
                        )

                    # ----------------------------------------
                    # TARGETED REPAIR
                    # ----------------------------------------

                    repair_prompt = self.build_repair_prompt(
                        task,
                        syntax_errors
                    )

                    print(
                        "[Task Generator] Requesting targeted "
                        "file repairs from Gemini..."
                    )

                    repair_response = self.generate_ai_response(
                        repair_prompt
                    )

                    repair_data = self.extract_json(
                        repair_response
                    )

                    data = self.merge_repaired_files(
                        data,
                        repair_data,
                        syntax_errors
                    )

                # --------------------------------------------
                # FINAL VALIDATION
                # --------------------------------------------

                files = self.validate_response(data)

                print(
                    "[Task Generator] All Python files "
                    "passed syntax validation."
                )

                # --------------------------------------------
                # SAVE PROJECT
                # --------------------------------------------

                project_name = data.get(
                    "project_name",
                    self.create_project_name(task)
                )

                project_path = self.save_project(
                    project_name,
                    files
                )

                print(
                    "\n[Task Generator] Project generated "
                    "successfully!"
                )

                print(
                    f"[Task Generator] Saved at: {project_path}"
                )

                return {
                    "success": True,
                    "message": "Project generated successfully.",
                    "project_name": project_name,
                    "project_path": str(project_path),
                    "files": files
                }

            except Exception as error:

                last_error = str(error)

                print(
                    f"[Task Generator] Generation failed: "
                    f"{last_error}"
                )

                if generation_attempt < self.max_attempts - 1:

                    print(
                        "[Task Generator] Starting a new "
                        "generation attempt..."
                    )

                    time.sleep(2)

        print(
            "\n[Task Generator] All generation attempts failed."
        )

        return {
            "success": False,
            "message": last_error or "Project generation failed.",
            "project_path": None
        }
