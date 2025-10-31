"""
Command execution utilities for SDD system

This module provides command execution functionality specifically for the SDD system,
including test verification commands.
"""

import logging
import platform
import os
import shutil
from pathlib import Path
from typing import Protocol


class CLIRunnerProtocol(Protocol):
    """Protocol for command line runners"""
    def __call__(self, command: list[str], cwd: str) -> tuple[str, bool]: ...


def _resolve_bash() -> str | None:
    """Locate a bash executable on Windows for running shell scripts."""
    # Try PATH first
    for candidate in ("bash", "git-bash.exe"):
        found = shutil.which(candidate)
        if found:
            return found

    # Fallback to common Git Bash install locations
    program_files = os.environ.get("ProgramFiles")
    program_files_x86 = os.environ.get("ProgramFiles(x86)")
    possible_roots = [program_files, program_files_x86]

    for root in possible_roots:
        if not root:
            continue
        path = Path(root) / "Git" / "usr" / "bin" / "bash.exe"
        if path.exists():
            return str(path)

    return None

def run_verify_command(command: list[str], cwd: str) -> tuple[str, bool]:
    """
    Run a verification command and return the output and success status.
    
    Args:
        command: List of command arguments to execute
        cwd: Current working directory for command execution
        
    Returns:
        Tuple of (output_message, is_success)
    """
    # Get context-aware logger
    logger = logging.getLogger(__name__)
    logger.debug(f"verify_command_start command={command}")

    try:
        import subprocess

        # Handle shell script execution on Windows
        if platform.system() == "Windows" and command and command[0].endswith('.sh'):
            bash_executable = _resolve_bash()
            if not bash_executable:
                raise FileNotFoundError(
                    "Unable to locate bash executable. Please ensure Git Bash (or any bash) is in PATH."
                )
            command = [bash_executable] + command
            logger.debug(f"Windows detected, using Bash at {bash_executable} to execute script.")

        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )

        # Log command execution details
        logger.debug(f"verify_command_executed returncode={result.returncode} stdout_length={len(result.stdout) if result.stdout else 0} stderr_length={len(result.stderr) if result.stderr else 0}")

        # Log a sample of the output
        if result.stdout:
            logger.debug("stdout_sample=%s" % result.stdout)
        if result.stderr and result.stderr.strip():
            logger.debug("stderr_sample=%s" % result.stderr)

        # Combine stdout and stderr for full output
        full_output = ""
        if result.stdout:
            full_output += result.stdout
        if result.stderr and result.stderr.strip():
            full_output += "\n" + result.stderr
        
        # Check if exit code is 0
        if result.returncode == 0:
            logger.info("✅ Tests passed successfully!")
            return full_output, True
        else:
            logger.warning(f"❌ Tests failed, returncode={result.returncode}")
            # Log a sample of the error for debugging
            if full_output:
                # Show last few lines of output for context
                lines = full_output.split('\n')
                sample_lines = lines[-10:] if len(lines) > 10 else lines
                logger.debug(f"Test output sample: {chr(10).join(sample_lines)}")
            return full_output, False
    except Exception as e:
        error_str = str(e)
        logger.error(f"Error running tests: {error_str}")
        return error_str, False
