
import ast
import json
import os
import re
import time
import random
import shutil
import streamlit as st

from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai


load_dotenv()


class TaskCodeGenerator:

    def __init__(self, user_id=None):

        # ==========================================
        # USER IDENTIFICATION
        # ==========================================

        self.user_id = user_id

        # ==========================================
        # GEMINI API CONFIGURATION
        # ==========================================

        try:
            api_key = (
                st.secrets.get("GEMINI_API_KEY")
                or os.getenv("GEMINI_API_KEY")
            )

        except Exception:
            api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. "
                "Check your .env file or Streamlit secrets."
            )

        self.client = genai.Client(api_key=api_key)

        self.model = "gemini-3.5-flash-lite"

        # ==========================================
        # PROJECT STORAGE
        # ==========================================

        current_file = Path(__file__).resolve()

        if current_file.parent.name == "agent":
            project_root = current_file.parent.parent
        else:
            project_root = current_file.parent

        self.base_output_root = (
            project_root / "generated_projects"
        )

        self.output_root = self.base_output_root

        self.output_root.mkdir(
            parents=True,
            exist_ok=True
        )

        # ==========================================
        # GENERATION LIMITS
        # ==========================================

        self.max_files = 15
        self.max_file_size = 50000
        self.max_attempts = 4

    # ==============================================
    # 1. CREATE PROJECT NAME
    # ==============================================

    def create_project_name(self, task):

        words = re.findall(
            r"[a-zA-Z0-9]+",
            task.lower()
        )

        project_name = "_".join(words[:5])

        if not project_name:
            project_name = "python_project"

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        return f"{project_name}_{timestamp}"

    # ==============================================
    # 2. BUILD GENERATION PROMPT
    # ==============================================

    def build_prompt(self, task):

        prompt = f"""
You are an expert Python software developer.

Your task is to generate a complete and working
Python project based on the user's requirement.

USER REQUIREMENT:

{task}

IMPORTANT RULES:

1. Generate Python-based projects only.
2. Create complete and functional source code.
3. Use proper file names and folder structure.
4. Include requirements.txt when external packages are needed.
5. Include README.md with setup and execution instructions.
6. Include error handling wherever necessary.
7. Write clean, readable and maintainable Python code.
8. Do not generate incomplete placeholder code.
9. Do not include explanations outside the JSON.
10. Maximum number of files: {self.max_files}.
11. Each file must be below {self.max_file_size} characters.
12. Include test cases for major functionality.
13. Use relative paths for project files.
14. Ensure all generated Python files have valid syntax.
15. Never put Markdown code fences inside source file content.
16. Use correct Python indentation and complete import statements.
17. Ensure imports refer to modules and functions that actually exist.
18. Ensure main.py can run with the generated project modules.
19. Include runnable pytest tests for the major requirements.
20. Return file contents as JSON strings with all newlines and quotes escaped correctly.

Return ONLY valid JSON in this exact structure:

{{
    "project_name": "project_name",
    "files": [
        {{
            "path": "main.py",
            "content": "Python source code here"
        }},
        {{
            "path": "requirements.txt",
            "content": "package_name"
        }},
        {{
            "path": "README.md",
            "content": "Project instructions"
        }}
    ]
}}

Make sure the JSON is valid.
"""

        return prompt

    # ==============================================
    # 3. EXTRACT JSON RESPONSE
    # ==============================================

    def extract_json(self, response_text):

        if not response_text:
            raise ValueError(
                "Gemini returned an empty response."
            )

        response_text = response_text.strip()

        response_text = re.sub(
            r"^```(?:json)?\s*",
            "",
            response_text,
            flags=re.IGNORECASE
        )

        response_text = re.sub(
            r"\s*```$",
            "",
            response_text
        )

        start = response_text.find("{")
        end = response_text.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Valid JSON was not found in Gemini response."
            )

        json_text = response_text[start:end + 1]

        try:
            return json.loads(json_text)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Gemini returned invalid JSON: {error}"
            )

    # ==============================================
    # 4. VALIDATE PROJECT FILES
    # ==============================================

    def validate_files(self, files):

        if not isinstance(files, list):
            raise ValueError(
                "Generated files must be a list."
            )

        if not files:
            raise ValueError(
                "Gemini did not generate any project files."
            )

        if len(files) > self.max_files:
            raise ValueError(
                f"Maximum {self.max_files} files allowed."
            )

        validated_files = []

        allowed_extensions = (
            ".py",
            ".txt",
            ".md",
            ".json",
            ".csv",
            ".html",
            ".css",
            ".js",
            ".sql",
            ".yaml",
            ".yml",
            ".toml",
            ".ini"
        )

        seen_paths = set()

        for file_data in files:

            if not isinstance(file_data, dict):
                raise ValueError(
                    "Invalid file information."
                )

            file_path = file_data.get("path")
            content = file_data.get("content")

            if not isinstance(file_path, str):
                raise ValueError("Invalid file path.")

            if not isinstance(content, str):
                raise ValueError("Invalid file content.")

            file_path = file_path.strip().replace("\\", "/")

            if not file_path:
                raise ValueError("Empty file path.")

            relative_path = Path(file_path)

            if relative_path.is_absolute():
                raise ValueError(
                    "Absolute file paths are not allowed."
                )

            if ".." in relative_path.parts:
                raise ValueError(
                    "Invalid directory traversal path."
                )

            if not relative_path.parts:
                raise ValueError("Empty file path.")

            if relative_path.suffix.lower() not in allowed_extensions:
                raise ValueError(
                    f"Unsupported file type: {relative_path.suffix}"
                )

            normalized_path = relative_path.as_posix().lower()

            if normalized_path in seen_paths:
                raise ValueError(
                    f"Duplicate file path: {file_path}"
                )

            seen_paths.add(normalized_path)

            if len(content) > self.max_file_size:
                raise ValueError(
                    f"File too large: {file_path}"
                )

            if relative_path.suffix.lower() == ".py":

                try:
                    ast.parse(content)

                except SyntaxError as error:
                    raise ValueError(
                        f"Python syntax error in "
                        f"{file_path}: {error}"
                    )

            validated_files.append({
                "path": relative_path,
                "content": content
            })

        return validated_files

    # ==============================================
    # 5. SAVE GENERATED FILES
    # ==============================================

    def save_project(self, project_data):

        if not isinstance(project_data, dict):
            raise ValueError(
                "Invalid project data."
            )

        files = self.validate_files(
            project_data.get("files")
        )

        project_name = self.create_project_name(
            project_data.get(
                "project_name",
                "python_project"
            )
        )

        project_path = self.output_root / project_name

        project_path.mkdir(
            parents=True,
            exist_ok=False
        )

        try:

            resolved_project = project_path.resolve()

            for file_data in files:

                relative_path = file_data["path"]

                destination = (
                    project_path / relative_path
                ).resolve()

                if (
                    destination != resolved_project
                    and resolved_project not in destination.parents
                ):
                    raise ValueError(
                        "Invalid project file destination."
                    )

                destination.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                destination.write_text(
                    file_data["content"],
                    encoding="utf-8"
                )

            return {
                "project_path": str(project_path),
                "project_name": project_name,
                "files_created": len(files),
                "generation_report": (
                    "Project generated successfully."
                )
            }

        except Exception:

            if project_path.exists():
                shutil.rmtree(
                    project_path,
                    ignore_errors=True
                )

            raise

    # ==============================================
    # 6. GENERATE PROJECT USING GEMINI
    # ==============================================

    def generate_project(self, task, user_id=None):

        if not isinstance(task, str) or not task.strip():
            raise ValueError(
                "Please provide a valid project requirement."
            )

        # ==========================================
        # FIREBASE USER IDENTIFICATION
        # ==========================================

        user_id = user_id or self.user_id

        if not user_id or not isinstance(user_id, str):
            raise ValueError(
                "Valid Firebase user ID is required."
            )

        user_id = user_id.strip()

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", user_id):
            raise ValueError("Invalid Firebase user ID.")

        self.user_id = user_id

        # ==========================================
        # ACCOUNT-WISE PROJECT STORAGE
        # ==========================================

        self.output_root = self.base_output_root / user_id
        self.output_root.mkdir(parents=True, exist_ok=True)

        # ==========================================
        # GENERATION + VALIDATION RETRIES
        # ==========================================

        base_prompt = self.build_prompt(task)
        prompt = base_prompt
        last_error = None

        for attempt in range(1, self.max_attempts + 1):
            try:
                print(
                    f"Generating Python project... "
                    f"Attempt {attempt}/{self.max_attempts}"
                )

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "temperature": 0.2
                    }
                )

                response_text = getattr(response, "text", None)
                if not response_text or not response_text.strip():
                    raise ValueError(
                        "Gemini returned an empty response. "
                        "The response may have been blocked or truncated."
                    )

                project_data = self.extract_json(response_text)
                if not isinstance(project_data, dict):
                    raise ValueError(
                        "Gemini response must contain a JSON object."
                    )

                result = self.save_project(project_data)
                print("Project generated successfully!")
                print("Project location:", result["project_path"])
                return result

            except Exception as error:
                last_error = error
                error_message = str(error)
                error_lower = error_message.lower()

                print(
                    f"Generation attempt {attempt} failed: "
                    f"{error_message}"
                )

                if attempt >= self.max_attempts:
                    break

                # Provider capacity / temporary network / rate-limit errors.
                is_temporary = any(token in error_lower for token in (
                    "503", "unavailable", "429", "resource_exhausted",
                    "500", "internal", "502", "504", "deadline",
                    "timed out", "timeout", "connection reset"
                ))

                if is_temporary:
                    # Exponential backoff with jitter reduces repeated bursts.
                    wait_time = min(5 * (2 ** (attempt - 1)), 40)
                    wait_time += random.uniform(0.5, 2.5)
                    print(
                        "Gemini is temporarily busy or unavailable. "
                        f"Retrying in about {wait_time:.1f} seconds..."
                    )
                    time.sleep(wait_time)
                    # Retry the same request; don't change a valid prompt
                    # just because the provider is temporarily unavailable.
                    prompt = base_prompt
                    continue

                # Invalid JSON, empty output, or invalid generated Python:
                # ask the model to correct the specific previous failure.
                prompt = (
                    base_prompt
                    + "\n\nPREVIOUS GENERATION VALIDATION ERROR:\n"
                    + error_message
                    + "\n\nREGENERATION INSTRUCTIONS:\n"
                    + "Fix the exact error above. Return one complete project. "
                    + "Check every Python file for syntax, indentation, quotes, "
                    + "brackets, imports, and complete statements. Ensure every "
                    + "import points to a file or installed package included in "
                    + "the project. Do not use Markdown code fences. Return only "
                    + "a valid JSON object with project_name and files."
                )

                time.sleep(min(2 * attempt, 6))

        raise RuntimeError(
            f"Project generation failed after {self.max_attempts} attempts. "
            f"Last error: {last_error}"
        )
