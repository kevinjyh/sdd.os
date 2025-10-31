

import asyncio
import unittest
from unittest.mock import Mock

from sdd.test_runner import ScriptTestRunner


class TestScriptTestRunner(unittest.TestCase):
    """Test ScriptTestRunner functionality with standardized output formats using unittest"""

    def setUp(self):
        """Setup test fixtures"""
        self.mock_command_runner = Mock()
        self.test_cwd = "/test/project"
        self.test_shell_name = "bash"
        self.test_script = "/path/to/verify_mvn.sh"

        self.runner = ScriptTestRunner(
            cwd=self.test_cwd,
            command_runner=self.mock_command_runner,
            script_path=self.test_script
        )

    def test_run_tests_success(self):
        """successful test execution with standardized [PASS] format"""
        expected_message = "[PASS] 24 tests passed"
        self.mock_command_runner.return_value = (expected_message, True)

        # Run async test
        async def run_test():
            report = await self.runner.run_tests()

            # Verify command runner was called correctly
            self.mock_command_runner.assert_called_once_with([self.test_shell_name, self.test_script], cwd=self.test_cwd)

            # Verify report
            self.assertTrue(report.all_passed)
            self.assertEqual(report.num_of_tests_run, 24)
            self.assertEqual(report.num_of_tests_passed, 24)
            self.assertEqual(report.num_of_tests_failed, 0)
            self.assertEqual(report.num_of_tests_error, 0)
            self.assertEqual(report.raw_report_message, expected_message)

        asyncio.run(run_test())

    def test_run_tests_failure(self):
        """Test failed test execution with standardized [FAIL] format"""
        expected_message = "[FAIL] mvn_exit=1 total=10 fail=2 err=1"
        self.mock_command_runner.return_value = (expected_message, False)

        # Run async test
        async def run_test():
            report = await self.runner.run_tests()

            # Verify command runner was called correctly
            self.mock_command_runner.assert_called_once_with([self.test_shell_name, self.test_script], cwd=self.test_cwd)

            # Verify report
            self.assertFalse(report.all_passed)
            self.assertEqual(report.num_of_tests_run, 10)
            self.assertEqual(report.num_of_tests_passed, 7)  # 10 - 2 - 1
            self.assertEqual(report.num_of_tests_failed, 2)
            self.assertEqual(report.num_of_tests_error, 1)
            self.assertEqual(report.raw_report_message, expected_message)

        asyncio.run(run_test())

    def test_empty_message_raises_error(self):
        """Test that empty message raises ValueError"""
        with self.assertRaises(ValueError) as context:
            self.runner.parse_test_output("")

        self.assertIn("Script output does not match expected standardized format", str(context.exception))

    def test_invalid_format_raises_error(self):
        """Test that invalid format raises ValueError"""
        invalid_message = "Some random output that doesn't match [PASS] or [FAIL] format"

        with self.assertRaises(ValueError) as context:
            self.runner.parse_test_output(invalid_message)

        self.assertIn("Script output does not match expected standardized format", str(context.exception))
