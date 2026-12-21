
from pathlib import Path

from agent.brain import SoftwareDeveloperAgent
from tools.code_reviewer import (
    apply_approved_fix,
    restore_backup,
    validate_suggested_code
)
from tools.test_generator import run_tests


def main():

    print("====================================")
    print(" AI SOFTWARE DEVELOPER AGENT")
    print(" Codebase Intelligence System")
    print("====================================")

    agent = SoftwareDeveloperAgent()

    task = input("\nEnter your code analysis task: ")

    # STEP 1: Run complete AI analysis
    agent.run(task)

    # STEP 2: Locate original and suggested code
    original_file = Path("workspace") / "sample.py"

    suggested_file = (
        Path("workspace")
        / "review"
        / "suggested_sample.py"
    )

    if not original_file.is_file():
        print("\nOriginal source file not found.")
        return

    if not suggested_file.is_file():
        print("\nNo suggested code file available.")
        print("No approval required.")
        return

    # STEP 3: Read both files
    original_code = original_file.read_text(encoding="utf-8")
    suggested_code = suggested_file.read_text(encoding="utf-8")

    # STEP 4: Validate before asking for approval
    print("\n[Agent] Validating suggested code...")

    is_valid, validation_message = validate_suggested_code(
        original_code,
        suggested_code
    )

    print("\n===== APPROVAL VALIDATION RESULT =====")
    print(validation_message)

    if not is_valid:
        print("\n===== FIX REJECTED =====")
        print("AI suggestion failed validation.")
        print("Approval prompt skipped.")
        print("Original code remains unchanged.")
        return

    # STEP 5: Display validated suggestion
    print("\n===== SUGGESTED CODE FOR REVIEW =====\n")
    print(suggested_code)

    # STEP 6: Ask approval only if validation passes
    confirmation = input(
        "\nHave you reviewed this code? "
        "Type YES to apply the fix: "
    )

    if confirmation.strip().upper() != "YES":
        print("\nFix not applied.")
        print("Original code remains unchanged.")
        return

    # STEP 7: Apply approved fix
    print("\n[Agent] Applying approved code fix...")

    result = apply_approved_fix(
        "workspace",
        "sample.py"
    )

    print("\n===== CODE FIX RESULT =====")
    print(result)

    if not result.startswith(
        "Approved fix applied successfully!"
    ):
        print("\nFix could not be applied.")
        return

    # STEP 8: Extract backup filename
    backup_path = None

    for line in result.splitlines():
        if line.startswith("Backup saved at:"):
            backup_path = line.split(
                "Backup saved at:",
                1
            )[1].strip()
            break

    if not backup_path:
        print("\nBackup path not found.")
        print("Please check your backup folder.")
        return

    backup_name = Path(backup_path).name

    # STEP 9: Run tests after applying fix
    print("\n[Agent] Running tests on updated code...")

    test_result = run_tests("workspace")

    print("\n===== POST-FIX TEST RESULTS =====")
    print(test_result)

    # STEP 10: Check test results
    if "Pytest exit code: 0" in test_result:

        print("\n===== FINAL STATUS =====")
        print("Fix applied successfully.")
        print("All tests passed.")
        print("Updated code has been retained.")

    else:

        print("\n===== TEST FAILURE DETECTED =====")
        print("Some tests failed after the fix.")

        # STEP 11: Automatically restore backup
        print("\n[Agent] Starting automatic rollback...")

        rollback_result = restore_backup(
            "workspace",
            "sample.py",
            backup_name
        )

        print("\n===== ROLLBACK RESULT =====")
        print(rollback_result)

        if rollback_result.startswith(
            "Original code restored successfully."
        ):
            print("\n===== FINAL STATUS =====")
            print("Failed fix was rolled back.")
            print("Original code has been restored.")
        else:
            print("\nRollback failed.")
            print("Please manually check the backup file.")


if __name__ == "__main__":
    main()
