
import os
import time
import inspect
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from tools.codebase_explorer import (
    list_python_files,
    read_python_file
)

from tools.bug_detector import detect_bugs

from tools.test_generator import (
    generate_tests,
    run_tests
)

from tools.code_fixer import CodeFixer

from tools.code_reviewer import save_suggested_code

from tools.code_impact_analyzer import analyze_change_impact

from tools.code_quality_analyzer import analyze_code_quality


# ============================================================
# 1. ENVIRONMENT CONFIGURATION
# ============================================================

load_dotenv()


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def safe_text(value):
    """Convert tool output into readable text."""
    if value is None:
        return "No information available."

    if isinstance(value, str):
        return value

    if isinstance(value, (list, tuple)):
        return "\n".join(str(item) for item in value)

    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            lines.append(f"{key}: {item}")
        return "\n".join(lines)

    return str(value)


def call_compatible(function, candidates):
    """
    Call a function using the first argument combination
    supported by its signature.
    """

    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        signature = None

    last_error = None

    for args, kwargs in candidates:

        if signature is not None:
            try:
                signature.bind(*args, **kwargs)
            except TypeError:
                continue

        try:
            return function(*args, **kwargs)

        except TypeError as error:
            last_error = error

            if signature is not None:
                raise

    if last_error:
        raise last_error

    raise RuntimeError(
        f"No compatible arguments found for {function.__name__}"
    )


def get_method(instance, possible_names):
    """Find an available method from an object."""

    for name in possible_names:
        method = getattr(instance, name, None)

        if callable(method):
            return method

    return None


# ============================================================
# 3. FINAL REPORT GENERATOR
# ============================================================

def build_final_report(results):
    """
    Build a complete final report using the results
    returned by SoftwareDeveloperAgent and app.py.
    """

    results = results or {}

    sections = [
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

    report = []

    report.append("=" * 70)
    report.append("             AI SOFTWARE DEVELOPER AGENT")
    report.append("                    FINAL REPORT")
    report.append("=" * 70)

    for heading, key in sections:

        if key == "final_report" and not results.get(key):
            continue

        report.append("")
        report.append("-" * 70)
        report.append(heading)
        report.append("-" * 70)
        report.append(safe_text(results.get(key)))

    report.append("")
    report.append("-" * 70)
    report.append("CODE REVIEW AND APPROVAL")
    report.append("-" * 70)
    report.append(
        safe_text(results.get("approval_status", "Not reviewed"))
    )

    report.append("")
    report.append("CODE MODIFICATION STATUS")
    report.append(
        safe_text(results.get("code_modified", "Not modified"))
    )

    report.append("")
    report.append("BACKUP INFORMATION")
    report.append(
        safe_text(results.get("backup_path", "Not available"))
    )

    report.append("")
    report.append("-" * 70)
    report.append("POST-FIX TEST RESULTS")
    report.append("-" * 70)
    report.append(
        safe_text(results.get("post_fix_tests", "Not executed"))
    )

    report.append("")
    report.append("ROLLBACK STATUS")
    report.append(
        safe_text(results.get("rollback_result", "Not required"))
    )

    report.append("")
    report.append("=" * 70)
    report.append("                    END OF REPORT")
    report.append("=" * 70)

    return "\n".join(report)


# ============================================================
# 4. SOFTWARE DEVELOPER AGENT
# ============================================================

class SoftwareDeveloperAgent:

    def __init__(self):

        self.project_path = "workspace"

        self.code_fixer = CodeFixer()

        self.api_key = os.getenv("GEMINI_API_KEY")

        self.client = None

        self.model = "gemini-3.5-flash-lite"

        if self.api_key:
            try:
                self.client = genai.Client(
                    api_key=self.api_key
                )
            except Exception as error:
                print(
                    "[Agent] Gemini initialization failed:",
                    error
                )
        else:
            print(
                "[Agent] GEMINI_API_KEY not found. "
                "Local analysis will still be available."
            )

    # ========================================================
    # 5. PROJECT EXPLORATION
    # ========================================================

    def explore_project(self):

        print("\n[Agent] Exploring project files...")

        try:

            files = list_python_files(self.project_path)

            if not files:
                return "No Python files found in workspace."

            report = []

            report.append("PROJECT EXPLORATION REPORT")
            report.append("=" * 50)

            for file in files:

                report.append(f"\nFile: {file}")

                try:
                    content = read_python_file(file)

                    report.append(
                        safe_text(content)[:3000]
                    )

                except Exception as error:
                    report.append(
                        f"Unable to read file: {error}"
                    )

            return "\n".join(report)

        except Exception as error:

            return (
                "Project exploration failed:\n"
                + str(error)
            )

    # ========================================================
    # 6. BUG DETECTION
    # ========================================================

    def run_bug_detection(self):

        print("\n[Agent] Running Smart Bug Detector...")

        try:

            files = list_python_files(self.project_path)

            if not files:
                return "No Python files available for bug detection."

            reports = []

            for file in files:

                print(f"[Agent] Checking: {file}")

                try:

                    result = call_compatible(
                        detect_bugs,
                        [
                            ((file,), {}),
                            ((file, self.project_path), {}),
                            ((self.project_path, file), {}),
                        ]
                    )

                    reports.append(
                        f"\nFile: {file}\n{safe_text(result)}"
                    )

                except Exception as error:

                    reports.append(
                        f"\nFile: {file}\n"
                        f"Bug detection error: {error}"
                    )

            return (
                "===== SMART BUG DETECTION REPORT =====\n"
                + "\n".join(reports)
            )

        except Exception as error:

            return "Bug detection failed:\n" + str(error)

    # ========================================================
    # 7. TEST GENERATION
    # ========================================================

    def run_test_generation(self):

        print("\n[Agent] Generating test cases...")

        try:

            sample_file = str(
                Path(self.project_path) / "sample.py"
            )

            result = call_compatible(
                generate_tests,
                [
                    ((sample_file,), {}),
                    (("sample.py",), {}),
                    ((self.project_path,), {}),
                    ((), {}),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "Test generation failed:\n"
                + str(error)
            )

    # ========================================================
    # 8. TEST EXECUTION
    # ========================================================

    def run_test_execution(self):

        print("\n[Agent] Executing generated tests...")

        try:

            result = call_compatible(
                run_tests,
                [
                    ((), {}),
                    ((self.project_path,), {}),
                    (("workspace/tests",), {}),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "Test execution failed:\n"
                + str(error)
            )

    # ========================================================
    # 9. CHANGE IMPACT ANALYSIS
    # ========================================================

    def run_impact_analysis(self):

        print("\n[Agent] Running change impact analysis...")

        try:

            result = call_compatible(
                analyze_change_impact,
                [
                    (
                        (
                            self.project_path,
                            ["divide", "calculate_average"]
                        ),
                        {}
                    ),
                    (
                        (
                            "sample.py",
                            ["divide", "calculate_average"]
                        ),
                        {}
                    ),
                    (
                        ("sample.py",),
                        {}
                    ),
                    (
                        (self.project_path,),
                        {}
                    ),
                    (
                        (),
                        {}
                    ),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "Change impact analysis failed:\n"
                + str(error)
            )

    # ========================================================
    # 10. CODE QUALITY ANALYSIS
    # ========================================================

    def run_quality_analysis(self):

        print("\n[Agent] Running code quality analysis...")

        try:

            sample_file = str(
                Path(self.project_path) / "sample.py"
            )

            result = call_compatible(
                analyze_code_quality,
                [
                    ((sample_file,), {}),
                    (("sample.py",), {}),
                    ((self.project_path,), {}),
                    ((), {}),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "Code quality analysis failed:\n"
                + str(error)
            )

    # ========================================================
    # 11. GENERATE AI CODE FIX
    # ========================================================

    def generate_code_fix(self):

        print("\n[Agent] Generating AI code fix suggestion...")

        try:

            method = get_method(
                self.code_fixer,
                [
                    "generate_fix",
                    "generate_code_fix",
                    "suggest_fix",
                    "generate_suggestion",
                    "fix_code",
                    "review_code",
                ]
            )

            if method is None:

                return (
                    "Code fixer method was not found. "
                    "Check tools/code_fixer.py."
                )

            sample_file = str(
                Path(self.project_path) / "sample.py"
            )

            result = call_compatible(
                method,
                [
                    ((sample_file,), {}),
                    (("sample.py",), {}),
                    ((sample_file, self.project_path), {}),
                    ((self.project_path, sample_file), {}),
                    ((), {}),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "AI code fix generation failed:\n"
                + str(error)
            )

    # ========================================================
    # 12. SAVE CODE SUGGESTION
    # ========================================================

    def save_code_suggestion(self, suggestion):

        print("\n[Agent] Saving suggested code for review...")

        try:

            sample_file = str(
                Path(self.project_path) / "sample.py"
            )

            result = call_compatible(
                save_suggested_code,
                [
                    ((suggestion,), {}),
                    ((sample_file, suggestion), {}),
                    ((suggestion, sample_file), {}),
                    (
                        (
                            sample_file,
                            suggestion,
                            "workspace/review"
                        ),
                        {}
                    ),
                ]
            )

            return safe_text(result)

        except Exception as error:

            return (
                "Unable to save code suggestion:\n"
                + str(error)
            )

    # ========================================================
    # 13. LOCAL REPORT
    # ========================================================

    def generate_local_report(self, results):

        print("\n[Agent] Generating local project report...")

        report = []

        report.append(
            "AI SOFTWARE DEVELOPER AGENT - ANALYSIS REPORT"
        )

        report.append("=" * 60)

        report.append(
            build_final_report(results)
        )

        report.append("")
        report.append(
            "Report generated using local analysis."
        )

        return "\n".join(report)

    # ========================================================
    # 14. GEMINI PROFESSIONAL REPORT
    # ========================================================

    def generate_professional_report(self, results):

        print("\n[Agent] Generating professional Gemini report...")

        local_report = self.generate_local_report(results)

        if not self.client:

            return (
                local_report
                + "\n\nGemini unavailable. "
                "Local report generated instead."
            )

        prompt = f"""
You are a senior software development engineer.

Analyze the following AI Software Developer Agent report.

Create a professional technical report containing:

1. Project overview
2. Files explored
3. Bugs detected
4. Test generation results
5. Test execution results
6. Change impact analysis
7. Code quality analysis
8. AI suggested fixes
9. Important observations
10. Recommendations for improvement
11. Final conclusion

Use clear professional language.
Do not invent test results or claim that a code fix was applied
unless the report explicitly confirms it.

PROJECT ANALYSIS DATA:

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
                    f"[Agent] Gemini attempt "
                    f"{attempt + 1} failed: {error}"
                )

                time.sleep(2)

        return (
            local_report
            + "\n\nGemini professional report generation "
            "was unavailable. Local report is shown above."
        )

    # ========================================================
    # 15. COMPLETE CODEBASE ANALYSIS
    # ========================================================

    def analyze_codebase(self):

        print("\n")
        print("=" * 65)
        print("          AI SOFTWARE DEVELOPER AGENT")
        print("=" * 65)

        results = {}

        # Step 1: Explore project

        print("\n[1/8] PROJECT EXPLORATION")

        results["exploration"] = self.explore_project()

        # Step 2: Detect bugs

        print("\n[2/8] BUG DETECTION")

        results["bug_report"] = self.run_bug_detection()

        # Step 3: Generate tests

        print("\n[3/8] TEST GENERATION")

        results["test_generation"] = self.run_test_generation()

        # Step 4: Execute tests

        print("\n[4/8] TEST EXECUTION")

        results["test_execution"] = self.run_test_execution()

        # Step 5: Impact analysis

        print("\n[5/8] CHANGE IMPACT ANALYSIS")

        results["impact_analysis"] = self.run_impact_analysis()

        # Step 6: Quality analysis

        print("\n[6/8] CODE QUALITY ANALYSIS")

        results["quality_analysis"] = self.run_quality_analysis()

        # Step 7: Generate code suggestion

        print("\n[7/8] AI CODE FIX SUGGESTION")

        results["fix_suggestion"] = self.generate_code_fix()

        # Step 8: Save suggestion for review

        print("\n[8/8] SAVE CODE SUGGESTION")

        results["save_report"] = self.save_code_suggestion(
            results["fix_suggestion"]
        )

        # Generate final report

        results["final_report"] = (
            self.generate_professional_report(results)
        )

        # Initial approval state

        results["approval_status"] = "Pending review"

        results["code_modified"] = "Not modified"

        results["backup_path"] = "Not available"

        results["post_fix_tests"] = "Not executed"

        results["rollback_result"] = "Not required"

        print("\n")
        print("=" * 65)
        print("          PROJECT ANALYSIS COMPLETED")
        print("=" * 65)

        return results

    # ========================================================
    # 16. MAIN AGENT ENTRY POINT
    # ========================================================

    def run(self, task=None):

        try:

            print("\n[Agent] Starting AI Software Developer Agent...")

            if task:
                print(f"[Agent] Task: {task}")

            results = self.analyze_codebase()

            return results

        except Exception as error:

            print(
                "\n[Agent] Critical execution error:",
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
                "final_report": (
                    "Agent execution failed:\n" + str(error)
                ),
                "approval_status": "Not reviewed",
                "code_modified": "Not modified",
                "backup_path": "Not available",
                "post_fix_tests": "Not executed",
                "rollback_result": "Not required",
            }
