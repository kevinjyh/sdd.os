
import unittest
import os
import asyncio
from pathlib import Path

from gherkin_spec import gherkin_runner

from .fixture import mock_api_call_executor, mock_entity_validate_executor
from ...test_base import IntegrationTestCase

class TestGherkinAutomation(IntegrationTestCase):
    def setUp(self):
        """Clean up any existing marker files before test"""
        self.api_marker_file = mock_api_call_executor.marker_file
        self.entity_marker_file = mock_entity_validate_executor.marker_file

        # Clean up any existing marker files
        for marker_file in [self.api_marker_file, self.entity_marker_file]:
            if os.path.exists(marker_file):
                os.remove(marker_file)

    def tearDown(self):
        """Clean up marker files after test"""
        for marker_file in [self.api_marker_file, self.entity_marker_file]:
            if os.path.exists(marker_file):
                os.remove(marker_file)

    def test_gherkin_runner(self):
        # Given
        base_dir = Path(__file__).parent / "fixture"
        feature_file_path = str(base_dir / "features")
        isa_file_path = str(base_dir / "GWT-ISA.yml")

        # When
        asyncio.run(gherkin_runner.run_automation(feature_file_path, isa_file_path,
                arg1="value1", arg2="value2", arg3="value3"))

        # Then
        # Verify that the mock executors were dynamically loaded and executed
        self.assertTrue(
            os.path.exists(self.api_marker_file),
            f"API call executor should have been executed - marker file not found: {self.api_marker_file}"
        )

        self.assertTrue(
            os.path.exists(self.entity_marker_file),
            f"Entity validate executor should have been executed - marker file not found: {self.entity_marker_file}"
        )

        # Verify marker file contents
        with open(self.api_marker_file, "r",encoding='utf-8') as f:
            api_content = f.read()
            self.assertIn("Executed at instruction", api_content)
            self.assertIn("with the arguments: value1", api_content)

        with open(self.entity_marker_file, "r",encoding='utf-8') as f:
            entity_content = f.read()
            self.assertIn("Executed at instruction", entity_content)
            self.assertIn("with the arguments: value2", entity_content)

if __name__ == '__main__':
    unittest.main()