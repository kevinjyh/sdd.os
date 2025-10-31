"""
Test Runner Module for SDD System

This module provides test execution and result parsing capabilities
for the Specification-Driven Development (SDD) system.
"""

import re
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .command import CLIRunnerProtocol


@dataclass(frozen=True, kw_only=True, slots=True)
class TestReport:
    """Test execution report containing detailed results and statistics"""
    all_passed: bool
    num_of_tests_run: int
    num_of_tests_passed: int
    num_of_tests_failed: int
    num_of_tests_error: int
    raw_report_message: str = ""


class TestRunner(ABC):
    """Abstract base class for test runners"""

    @abstractmethod
    async def run_tests(self) -> TestReport:
        """Execute tests and return detailed report"""
        pass


class ScriptTestRunner(TestRunner):
    """Script-based test runner that parses standardized test scripts output formats

    This runner executes test scripts that follow the standardized output format:
    - Success: [PASS] X tests passed
    - Failure: [FAIL] mvn_exit=X total=X fail=X err=X

    It does not parse framework-specific output (e.g., Maven, JUnit) directly,
    but relies on wrapper scripts like verify_mvn.sh to provide standardized output.
    """

    def __init__(self, cwd: str, command_runner: CLIRunnerProtocol, script_path: str, extra_args: list[str] | None = None):
        self.cwd = cwd
        self.command_runner = command_runner
        self.script_path = script_path
        self.extra_args = extra_args or []
        self.logger = logging.getLogger(__name__)

    def parse_test_output(self, raw_report_message: str) -> TestReport:
        """Parse standardized test scripts output and extract test statistics

        This method handles exactly two standardized output formats from verify_mvn.sh:
        1. Success format: "[PASS] $TOTAL tests passed"
        2. Failure format: "[FAIL] mvn_exit=$MVN_EXIT total=$TOTAL fail=$FAILURES err=$ERRORS"

        Args:
            raw_report_message: Raw test output message from the scripts

        Returns:
            TestReport with parsed statistics
        """
        if not raw_report_message:
            self.logger.error("Empty or None scripts output")
            raise ValueError("Script output does not match expected standardized format: [PASS] or [FAIL]")

        # Parse success format: "[PASS] $TOTAL tests passed"
        pass_match = re.search(r'\[PASS\]\s+(\d+)\s+tests\s+passed', raw_report_message)
        if pass_match:
            total = int(pass_match.group(1))
            self.logger.debug(f"Parsed success format: {total} tests passed")
            return TestReport(
                all_passed=True,
                num_of_tests_run=total,
                num_of_tests_passed=total,
                num_of_tests_failed=0,
                num_of_tests_error=0,
                raw_report_message=raw_report_message
            )

        # Parse failure format: "[FAIL] mvn_exit=$MVN_EXIT total=$TOTAL fail=$FAILURES err=$ERRORS"
        fail_match = re.search(r'\[FAIL\].*total=(\d+).*fail=(\d+).*err=(\d+)', raw_report_message)
        if fail_match:
            total = int(fail_match.group(1))
            failures = int(fail_match.group(2))
            errors = int(fail_match.group(3))
            passed = total - failures - errors
            self.logger.debug(f"Parsed failure format: total={total}, fail={failures}, err={errors}")
            return TestReport(
                all_passed=False,
                num_of_tests_run=total,
                num_of_tests_passed=max(0, passed),
                num_of_tests_failed=failures,
                num_of_tests_error=errors,
                raw_report_message=raw_report_message
            )

        # This should never happen with properly configured scripts
        self.logger.error(f"Invalid scripts output format - expected [PASS] or [FAIL] format: {raw_report_message[:100]}...")
        raise ValueError(f"Script output does not match expected standardized format: [PASS] or [FAIL]")

    async def run_tests(self) -> TestReport:
        """Execute standardized test scripts and parse results"""
        self.logger.info(f"Running tests with scripts: {self.script_path}")
        self.logger.info(f"Working directory: {self.cwd}")

        command = ["bash", self.script_path]
        if self.extra_args:
            command.extend(self.extra_args)

        message, is_passed = self.command_runner(command, cwd=self.cwd)

        self.logger.debug(f"Test execution completed: passed={is_passed}, message_length={len(message) if message else 0}")

        return self.parse_test_output(message)
