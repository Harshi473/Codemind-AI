
import os
import ast
import time

from dotenv import load_dotenv
from google import genai

from agent.task_generator import TaskCodeGenerator

from tools.codebase_explorer import (
    list_python_files,
    read_python_file
)

from tools.bug_detector import detect_bugs
from tools.test_generator import generate_tests, run_tests
from tools.code_fixer import CodeFixer
from tools.code_reviewer import save_suggested_code
from tools.code_impact_analyzer import analyze_change_impact
from tools.code_quality_analyzer import analyze_code_quality


load_dotenv()


# ============================================================
# 1. SAFE TEXT CONVERSION
# ============================================================

def safe_text(value):

    if value is None:
        return "No information available."

    if isinstance(value, (list, tuple)):
        return "\n".join(str(item) for item in value)

    if isinstance(value, dict):
        return "\n".join(
            f"{key}: {safe_text(item)}"
            for key, item in value.items()
        )

    return str(value)


# ============================================================
# 2. GENERATED FILE LIST CONVERSION
# ============================================================

def get_generated_file_names(files):

    if not isinstance(files, list):
        return "No generated files available."

    file_names = []

    for file_data in files:

        if isinstance(file_data, dict):
            file_names.append(
                str(file_data.get("path", "Unknown"))
            )

        elif isinstance(file_data, str):
            file_names.append(file_data)

    if not file_names:
        return "No generated files available."

    return "\n".join(file_names)


# ============================================================
# 3. FINAL REPORT BUILDER
# ============================================================

def build_final_report(results):

    results = results or {}

    sections = [
        ("TASK UNDERSTANDING", "task"),
        ("PROJECT GENERATION", "generation_report"),
        ("PROJECT EXPLORATION", "exploration"),
        ("BUG DETECTION", "bug_report"),
        ("TEST GENERATION", "test_generation"),
        ("INITIAL TEST EXECUTION", "test_execution"),
        ("CHANGE IMPACT ANALYSIS", "impact_analysis"),
        ("CODE QUALITY ANALYSIS", "quality_analysis"),
        ("AI CODE FIX SUGGESTION", "fix_suggestion"),
        ("SUGGESTION SAVE STATUS", "save_report"),
        ("GEMINI AI ANALYSIS", "final_report"),
    ]

    report = [
        "=" * 65,
        "          AI SOFTWARE DEVELOPER AGENT",
        "                    FINAL REPORT",
        "=" * 65,
    ]

    for heading, key in sections:

        if results.get(key) is None:
            continue

        report.extend([
            "",
            "-" * 65,
            heading,
            "-" * 65,
            safe_text(results.get(key))
        ])

    for heading, key, default in [
        ("CODE REVIEW AND APPROVAL", "approval_status", "Not reviewed"),
        ("CODE MODIFICATION STATUS", "code_modified", "Not modified"),
        ("BACKUP INFORMATION", "backup_path", "Not available"),
        ("POST-FIX TEST RESULTS", "post_fix_tests", "Not executed"),
        ("ROLLBACK STATUS", "rollback_result", "Not required"),
    ]:

        report.extend([
            "",
            heading,
            safe_text(results.get(key, default))
        ])

    report.extend([
        "",
        "=" * 65,
        "                 END OF REPORT",
        "=" * 65
    ])

    return "\n".join(report)


# ============================================================
# 4. MAIN AI SOFTWARE DEVELOPER AGENT
# ============================================================

class SoftwareDeveloperAgent:

    def __init__(self):

        self.project_path = "workspace"
        self.target_file = "sample.py"

        self.generated_project_path = None

        self.code_fixer = None
        self.client = None
        self.task_generator = None

        self.model = "gemini-3.5-flash-lite"

        api_key = os.getenv("GEMINI_API_KEY")

        if api_key:

            try:

                self.code_fixer = CodeFixer()
                self.client = genai.Client(api_key=api_key)
                self.task_generator = TaskCodeGenerator()

                print("[Agent] Gemini services initialized.")

            except Exception as error:

                print(
                    "[Agent] Gemini initialization warning:",
                    error
                )

        else:

            print(
                "[Agent] Gemini key unavailable. "
                "Local analysis will still run."
            )

    # ========================================================
    # 5. TASK-BASED PROJECT GENERATION
    # ========================================================

    def generate_project_from_task(self, task):

        print("\n[Agent] Starting task-based project generation...")

        if not self.task_generator:

            return {
                "success": False,
                "message": "Task Generator is unavailable.",
                "project_path": None,
                "files": []
            }

        try:

            result = self.task_generator.generate_project(task)

            if not result.get("success"):

                print(
                    "[Agent] Project generation failed:",
                    result.get("message")
                )

                return result

            self.generated_project_path = result["project_path"]

            self.project_path = self.generated_project_path

            self.target_file = "main.py"

            print(
                "\n[Agent] Working directory changed to:",
                self.project_path
            )

            print(
                "[Agent] Generated project is ready for analysis."
            )

            return result

        except Exception as error:

            return {
                "success": False,
                "message": f"Project generation error: {error}",
                "project_path": None,
                "files": []
            }

    # ========================================================
    # 6. PROJECT FILE MANAGEMENT
    # ========================================================

    def get_project_files(self):

        return list_python_files(self.project_path)

    def get_target_file(self):

        files = self.get_project_files()

        if not files:
            return None

        if self.target_file in files:
            return self.target_file

        return files[0]

    # ========================================================
    # 7. PROJECT EXPLORATION
    # ========================================================

    def explore_project(self):

        print("\n[Agent] Exploring project files...")

        try:

            files = self.get_project_files()

            if not files:
                return "No Python files found in project."

            report = [
                "===== PROJECT EXPLORATION REPORT =====",
                f"Project location: {self.project_path}",
                f"Python files found: {len(files)}"
            ]

            for file_name in files:

                report.append(f"\nFile: {file_name}")

                try:

                    content = read_python_file(
                        self.project_path,
                        file_name
                    )

                    report.append(
                        safe_text(content)[:3000]
                    )

                except Exception as error:

                    report.append(f"Read error: {error}")

            return "\n".join(report)

        except Exception as error:

            return f"Project exploration failed: {error}"

    # ========================================================
    # 8. BUG DETECTION
    # ========================================================

    def run_bug_detection(self):

        print("\n[Agent] Running Smart Bug Detector...")

        try:

            return safe_text(
                detect_bugs(self.project_path)
            )

        except Exception as error:

            return f"Bug detection failed: {error}"

    # ========================================================
    # 9. TEST GENERATION
    # ========================================================

    def run_test_generation(self):

        print("\n[Agent] Generating test cases...")

        try:

            file_name = self.get_target_file()

            if not file_name:
                return "No Python file available for test generation."

            return safe_text(
                generate_tests(
                    self.project_path,
                    file_name
                )
            )

        except Exception as error:

            return f"Test generation failed: {error}"

    # ========================================================
    # 10. TEST EXECUTION
    # ========================================================

    def run_test_execution(self):

        print("\n[Agent] Running project tests...")

        try:

            return safe_text(
                run_tests(self.project_path)
            )

        except Exception as error:

            return f"Test execution failed: {error}"

    # ========================================================
    # 11. CHANGE IMPACT ANALYSIS
    # ========================================================

    def run_impact_analysis(self):

        print("\n[Agent] Running change impact analysis...")

        try:

            file_name = self.get_target_file()

            if not file_name:
                return "No Python files available."

            source = read_python_file(
                self.project_path,
                file_name
            )

            tree = ast.parse(source)

            functions = [
                node.name
                for node in tree.body
                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                )
            ]

            if not functions:
                return "No top-level functions found for impact analysis."

            return safe_text(
                analyze_change_impact(
                    self.project_path,
                    functions
                )
            )

        except Exception as error:

            return f"Impact analysis failed: {error}"

    # ========================================================
    # 12. CODE QUALITY ANALYSIS
    # ========================================================

    def run_quality_analysis(self):

        print("\n[Agent] Running code quality analysis...")

        try:

            return safe_text(
                analyze_code_quality(self.project_path)
            )

        except Exception as error:

            return f"Code quality analysis failed: {error}"

    # ========================================================
    # 13. AI CODE FIX SUGGESTION
    # ========================================================

    def generate_code_fix(self, bug_report):

        print("\n[Agent] Generating AI code fix suggestion...")

        if not self.code_fixer:
            return "[AI_FIX_FAILED] Gemini CodeFixer is unavailable."

        try:

            file_name = self.get_target_file()

            if not file_name:
                return "[AI_FIX_FAILED] No source file found."

            source_code = read_python_file(
                self.project_path,
                file_name
            )

            if not source_code:
                return "[AI_FIX_FAILED] Unable to read source code."

            suggestion = self.code_fixer.suggest_fix(
                source_code,
                bug_report
            )

            return safe_text(suggestion)

        except Exception as error:

            return f"[AI_FIX_FAILED] {error}"

    # ========================================================
    # 14. SAVE CODE SUGGESTION FOR REVIEW
    # ========================================================

    def save_code_suggestion(self, suggestion):

        print("\n[Agent] Saving suggestion for review...")

        if suggestion.startswith("[AI_FIX_FAILED]"):

            return (
                "Suggestion not saved because "
                "AI code generation failed."
            )

        try:

            file_name = self.get_target_file()

            if not file_name:
                return "No source file available."

            return safe_text(
                save_suggested_code(
                    self.project_path,
                    file_name,
                    suggestion
                )
            )

        except Exception as error:

            return f"Unable to save suggestion: {error}"

    # ========================================================
    # 15. LOCAL REPORT
    # ========================================================

    def generate_local_report(self, results):

        return (
            "AI SOFTWARE DEVELOPER AGENT - ANALYSIS REPORT\n"
            + "=" * 60
            + "\n"
            + build_final_report(results)
        )

    # ========================================================
    # 16. GEMINI PROFESSIONAL REPORT
    # ========================================================

    def generate_professional_report(self, results):

        local_report = self.generate_local_report(results)

        if not self.client:

            return (
                local_report
                + "\n\nGemini unavailable. Local report generated."
            )

        prompt = f"""
You are a senior software development engineer.

Create a professional technical report using the information below.

Include:

1. Project overview
2. Task understanding
3. Project generation results
4. Files explored
5. Bugs detected
6. Test generation results
7. Test execution results
8. Change impact analysis
9. Code quality analysis
10. AI suggested fixes
11. Recommendations
12. Final conclusion

Rules:

- Do not invent results.
- Do not claim a fix was applied unless confirmed.
- Clearly identify failed tests.
- Distinguish suggestions from applied modifications.

REPORT DATA:

{local_report}
"""

        for attempt in range(3):

            try:

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )

                if response and response.text:
                    return response.text

            except Exception as error:

                print(
                    f"[Agent] Gemini report attempt "
                    f"{attempt + 1} failed: {error}"
                )

                time.sleep(2)

        return (
            local_report
            + "\n\nGemini report unavailable. "
            "Local report generated instead."
        )

    # ========================================================
    # 17. COMPLETE PROJECT ANALYSIS
    # ========================================================

    def analyze_codebase(self):

        print("\n===== AI SOFTWARE DEVELOPER AGENT =====")

        results = {}

        results["exploration"] = self.explore_project()

        results["bug_report"] = self.run_bug_detection()

        results["test_generation"] = self.run_test_generation()

        results["test_execution"] = self.run_test_execution()

        results["impact_analysis"] = self.run_impact_analysis()

        results["quality_analysis"] = self.run_quality_analysis()

        results["fix_suggestion"] = self.generate_code_fix(
            results["bug_report"]
        )

        results["save_report"] = self.save_code_suggestion(
            results["fix_suggestion"]
        )

        results["approval_status"] = "Pending review"
        results["code_modified"] = "Not modified"
        results["backup_path"] = "Not available"
        results["post_fix_tests"] = "Not executed"
        results["rollback_result"] = "Not required"

        results["final_report"] = self.generate_professional_report(
            results
        )

        print("\n[Agent] Project analysis completed.")

        return results

    # ========================================================
    # 18. MAIN ENTRY POINT
    # ========================================================

    def run(self, task=None):

        print("\n===== AI SOFTWARE DEVELOPER AGENT =====")

        print("[Agent] Starting AI Software Developer Agent...")

        # ----------------------------------------------------
        # MODE 1: TASK-BASED PROJECT GENERATION
        # ----------------------------------------------------

        if task and str(task).strip():

            print(f"\n[Agent] User Task: {task}")

            generation_result = self.generate_project_from_task(
                str(task).strip()
            )

            if not generation_result.get("success"):

                return {
                    "task": task,
                    "generation_report": generation_result.get(
                        "message",
                        "Project generation failed."
                    ),
                    "exploration": "Not executed.",
                    "bug_report": "Not executed.",
                    "test_generation": "Not executed.",
                    "test_execution": "Not executed.",
                    "impact_analysis": "Not executed.",
                    "quality_analysis": "Not executed.",
                    "fix_suggestion": "Not generated.",
                    "save_report": "Not saved.",
                    "final_report": "Project generation failed.",
                    "approval_status": "Not reviewed",
                    "code_modified": "Not modified",
                    "backup_path": "Not available",
                    "post_fix_tests": "Not executed",
                    "rollback_result": "Not required"
                }

            print("\n[Agent] Starting analysis of generated project...")

            try:

                results = self.analyze_codebase()

                results["task"] = task

                generated_file_names = get_generated_file_names(
                    generation_result.get("files", [])
                )

                results["generation_report"] = (
                    "Project generated successfully.\n"
                    f"Project path: {generation_result['project_path']}\n"
                    "Generated files:\n"
                    f"{generated_file_names}"
                )

                # Refresh the report with generation details.
                results["final_report"] = (
                    self.generate_professional_report(results)
                )

                return results

            except Exception as error:

                print(
                    "[Agent] Generated project analysis failed:",
                    error
                )

                return {
                    "task": task,
                    "generation_report": (
                        "Project generated successfully.\n"
                        f"Project path: {generation_result['project_path']}\n"
                        "Generated files:\n"
                        + get_generated_file_names(
                            generation_result.get("files", [])
                        )
                    ),
                    "exploration": "Analysis interrupted.",
                    "bug_report": "Analysis interrupted.",
                    "test_generation": "Analysis interrupted.",
                    "test_execution": "Analysis interrupted.",
                    "impact_analysis": "Analysis interrupted.",
                    "quality_analysis": "Analysis interrupted.",
                    "fix_suggestion": "Not completed.",
                    "save_report": "Not completed.",
                    "final_report": f"Project analysis failed: {error}",
                    "approval_status": "Not reviewed",
                    "code_modified": "Not modified",
                    "backup_path": "Not available",
                    "post_fix_tests": "Not executed",
                    "rollback_result": "Not required"
                }

        # ----------------------------------------------------
        # MODE 2: EXISTING WORKSPACE ANALYSIS
        # ----------------------------------------------------

        print(
            "\n[Agent] No new task provided. "
            "Analyzing existing workspace."
        )

        try:

            return self.analyze_codebase()

        except Exception as error:

            print(
                "[Agent] Critical execution error:",
                error
            )

            return {
                "exploration": "Analysis failed.",
                "bug_report": "Not completed.",
                "test_generation": "Not completed.",
                "test_execution": "Not completed.",
                "impact_analysis": "Not completed.",
                "quality_analysis": "Not completed.",
                "fix_suggestion": "Not completed.",
                "save_report": "Not completed.",
                "final_report": f"Agent execution failed: {error}",
                "approval_status": "Not reviewed",
                "code_modified": "Not modified",
                "backup_path": "Not available",
                "post_fix_tests": "Not executed",
                "rollback_result": "Not required",
            }
