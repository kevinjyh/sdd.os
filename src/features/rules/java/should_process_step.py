"""
Rule to check if a test step should be processed.

This rule checks if a Java step class file is incomplete or doesn't exist,
indicating that it should be processed.
"""

from pathlib import Path
from assembly.core import Instruction
from features.executors.commons.codegen.utils import to_template_and_class


def match(
    instruction: Instruction,
    *,
    output_dir: str,
    app_pkg_path: str,
    stepdef_pkg_path: str,
    **kwargs
) -> bool:
    """
    Check if the step class for this instruction should be processed.

    All parameters must be provided from the filter configuration.

    Args:
        instruction: The instruction to check
        output_dir: Target directory for Java files
        app_pkg_path: Application package path
        stepdef_pkg_path: Step definition package path
        **kwargs: Additional parameters (ignored)

    Returns:
        True if the step class needs to be processed (doesn't exist or is incomplete),
        False if the step class is already completed (should be skipped)
    """
    # Get subpkg and step_type from instruction_def
    subpkg = instruction.instruction_def.subpackage
    step_type = instruction.instruction_def.step_type

    # If required parameters are missing, allow processing (return True)
    if not all([subpkg, step_type]):
        return True

    step_statement = instruction.instruction_text.strip()

    _, class_name = to_template_and_class(step_type, step_statement)

    package_name = f"{app_pkg_path}.{stepdef_pkg_path}.{subpkg}"

    package_path = package_name.replace('.', '/')
    full_output_dir = Path(output_dir) / package_path
    java_file_path = full_output_dir / f"{class_name}.java"

    return not is_step_class_completed(java_file_path)



def is_step_class_completed(java_file_path: Path) -> bool:
    """
    Return True if the step class file exists and is not empty.

    Args:
        java_file_path: Path to the Java file to check

    Returns:
        True if file exists and has content, False otherwise
    """
    if not java_file_path.exists() or not java_file_path.is_file():
        return False

    try:
        content = java_file_path.read_text(encoding="utf-8", errors="ignore")
        return len(content.strip()) > 0
    except Exception:
        return False
