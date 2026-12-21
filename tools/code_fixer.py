
import os
import re
import ast
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors


load_dotenv()


class CodeFixer:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. Check your .env file."
            )

        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-3.5-flash-lite"

    # -----------------------------------------
    # Generate AI Code Fix Suggestion
    # -----------------------------------------
    def suggest_fix(self, source_code, bug_report):

        prompt = f"""
You are an expert Python software developer.

Analyze the following source code and bug report.

SOURCE CODE:
{source_code}

BUG REPORT:
{bug_report}

Tasks:
1. Identify potential bugs and their root causes.
2. Explain why each issue occurs.
3. Suggest corrected Python code.
4. Preserve all original functions and classes.
5. Preserve existing functionality.
6. Include suitable input validation.
7. Add type hints where useful.

IMPORTANT:
- Return the COMPLETE corrected Python source code.
- Do not omit original functions or classes.
- Do not return partial code.
- Return the code inside one Python code block.
- Do not claim that the original file was modified.
"""

        # -----------------------------------------
        # Retry Gemini Request
        # -----------------------------------------
        for attempt in range(3):

            try:

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )

                response_text = response.text

                if not response_text or not response_text.strip():

                    return (
                        "[AI_FIX_FAILED] "
                        "Gemini returned an empty response."
                    )

                # ---------------------------------
                # Extract Python Code
                # ---------------------------------
                match = re.search(
                    r"```(?:python)?\s*(.*?)```",
                    response_text,
                    re.DOTALL | re.IGNORECASE
                )

                if match:

                    suggested_code = match.group(1).strip()

                else:

                    suggested_code = response_text.strip()

                # ---------------------------------
                # Validate Python Syntax
                # ---------------------------------
                try:

                    ast.parse(suggested_code)

                except SyntaxError as syntax_error:

                    return (
                        "[AI_FIX_FAILED] "
                        "Gemini generated invalid Python code: "
                        f"{syntax_error}"
                    )

                return suggested_code

            # -------------------------------------
            # Gemini Server Error
            # -------------------------------------
            except errors.ServerError as error:

                if attempt == 2:

                    return (
                        "[AI_FIX_FAILED] "
                        f"Gemini server unavailable: {error}"
                    )

                time.sleep(3 * (attempt + 1))

            # -------------------------------------
            # Gemini API Error
            # -------------------------------------
            except errors.APIError as error:

                status_code = getattr(error, "code", None)

                if status_code in (429, 500, 502, 503, 504):

                    if attempt == 2:

                        return (
                            "[AI_FIX_FAILED] "
                            f"Gemini API temporarily unavailable: {error}"
                        )

                    time.sleep(3 * (attempt + 1))

                else:

                    return (
                        "[AI_FIX_FAILED] "
                        f"Gemini API Error: {error}"
                    )

            # -------------------------------------
            # Unexpected Error
            # -------------------------------------
            except Exception as error:

                return (
                    "[AI_FIX_FAILED] "
                    f"Unexpected Error: {error}"
                )

        return (
            "[AI_FIX_FAILED] "
            "Unable to generate a code suggestion."
        )

    # -----------------------------------------
    # Generate Alternative Code Fix After Rejection
    # -----------------------------------------
    def suggest_alternative_fix(
        self,
        source_code,
        previous_suggestion,
        bug_report,
        rejection_feedback="Generate a different alternative approach."
    ):

        prompt = f"""
You are a senior Python software engineer.

The user has REJECTED the previous AI code suggestion.

Carefully reconsider the original source code and generate
a genuinely different and improved alternative solution.

ORIGINAL SOURCE CODE:
{source_code}

BUG REPORT:
{bug_report}

PREVIOUS REJECTED SUGGESTION:
{previous_suggestion}

USER REJECTION FEEDBACK:
{rejection_feedback}

IMPORTANT REQUIREMENTS:

1. Generate a genuinely different alternative solution.
2. Do not simply repeat the previous suggestion.
3. Preserve all original functions and classes.
4. Preserve all existing functionality.
5. Do not remove existing features.
6. Fix the identified issues.
7. Maintain the existing file architecture and imports where possible.
8. Include proper input validation.
9. Preserve file persistence and database functionality.
10. Return the COMPLETE corrected Python source code.
11. Do not modify the original source file.
12. Return code inside one Python code block.
"""

        # -----------------------------------------
        # Retry Gemini Request
        # -----------------------------------------
        for attempt in range(3):

            try:

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt
                )

                response_text = response.text

                if not response_text or not response_text.strip():

                    return (
                        "[AI_FIX_FAILED] "
                        "Gemini returned an empty alternative suggestion."
                    )

                # ---------------------------------
                # Extract Python Code
                # ---------------------------------
                match = re.search(
                    r"```(?:python)?\s*(.*?)```",
                    response_text,
                    re.DOTALL | re.IGNORECASE
                )

                if match:

                    suggested_code = match.group(1).strip()

                else:

                    suggested_code = response_text.strip()

                # ---------------------------------
                # Validate Python Syntax
                # ---------------------------------
                try:

                    ast.parse(suggested_code)

                except SyntaxError as syntax_error:

                    return (
                        "[AI_FIX_FAILED] "
                        "Alternative suggestion has invalid syntax: "
                        f"{syntax_error}"
                    )

                return suggested_code

            # -------------------------------------
            # Gemini Server Error
            # -------------------------------------
            except errors.ServerError as error:

                if attempt == 2:

                    return (
                        "[AI_FIX_FAILED] "
                        f"Gemini server error: {error}"
                    )

                time.sleep(3 * (attempt + 1))

            # -------------------------------------
            # Gemini API Error
            # -------------------------------------
            except errors.APIError as error:

                status_code = getattr(error, "code", None)

                if status_code in (429, 500, 502, 503, 504):

                    if attempt == 2:

                        return (
                            "[AI_FIX_FAILED] "
                            f"Gemini API error: {error}"
                        )

                    time.sleep(3 * (attempt + 1))

                else:

                    return (
                        "[AI_FIX_FAILED] "
                        f"Gemini API error: {error}"
                    )

            # -------------------------------------
            # Unexpected Error
            # -------------------------------------
            except Exception as error:

                return (
                    "[AI_FIX_FAILED] "
                    f"Unexpected error: {error}"
                )

        return (
            "[AI_FIX_FAILED] "
            "Unable to generate alternative suggestion."
        )
