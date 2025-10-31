"""
Unit Test: Plugin Instruction Rule

Tests the PluginInstructionRule implementation.
"""

import unittest
import tempfile
from pathlib import Path
from assembly.core import Instruction, InstructionDef
from assembly.policies.rule.plugin_rule import PluginInstructionRule


class TestPluginInstructionRule(unittest.TestCase):
    """Test PluginInstructionRule functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.instruction = Instruction(
            text="Test instruction",
            instruction_text="Test instruction",
            instruction_def=InstructionDef(
                kind="Test",
                format="^Test$",
                executor_def={}
            ),
            executor_def={"test_param": "value"}
        )

    def test_load_plugin_with_match_function(self):
        """
        Test loading a plugin file with a valid match function.

        Given: A plugin file with a match function
        When: Creating a PluginInstructionRule
        Then: Should successfully load the plugin
        """
        # Given
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def match(instruction, **kwargs):
    return True
""")
            plugin_path = f.name

        try:
            # When
            rule = PluginInstructionRule(plugin_python_path=plugin_path)

            # Then
            self.assertTrue(rule.match(self.instruction))
        finally:
            Path(plugin_path).unlink()

    def test_plugin_receives_kwargs(self):
        """
        Test that plugin receives kwargs passed during initialization.

        Given: A plugin that uses kwargs
        When: Creating a PluginInstructionRule with kwargs
        Then: Plugin should receive and use the kwargs
        """
        # Given
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def match(instruction, test_value=None, **kwargs):
    return test_value == "expected"
""")
            plugin_path = f.name

        try:
            # When
            rule = PluginInstructionRule(
                plugin_python_path=plugin_path,
                test_value="expected"
            )

            # Then
            self.assertTrue(rule.match(self.instruction))
        finally:
            Path(plugin_path).unlink()

    def test_plugin_missing_match_function_raises_error(self):
        """
        Test that error is raised when plugin doesn't have match function.

        Given: A plugin file without a match function
        When: Creating a PluginInstructionRule
        Then: Should raise AttributeError
        """
        # Given
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
def some_other_function():
    pass
""")
            plugin_path = f.name

        try:
            # When & Then
            with self.assertRaises(AttributeError) as cm:
                PluginInstructionRule(plugin_python_path=plugin_path)

            self.assertIn("must define a 'match' function", str(cm.exception))
        finally:
            Path(plugin_path).unlink()

    def test_plugin_file_not_found_raises_error(self):
        """
        Test that error is raised when plugin file doesn't exist.

        Given: A non-existent plugin file path
        When: Creating a PluginInstructionRule
        Then: Should raise FileNotFoundError
        """
        # Given
        plugin_path = "/nonexistent/path/plugin.py"

        # When & Then
        with self.assertRaises(FileNotFoundError) as cm:
            PluginInstructionRule(plugin_python_path=plugin_path)

        self.assertIn("Plugin file not found", str(cm.exception))

    def test_plugin_match_not_callable_raises_error(self):
        """
        Test that error is raised when match is not callable.

        Given: A plugin file where match is not a function
        When: Creating a PluginInstructionRule
        Then: Should raise TypeError
        """
        # Given
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("""
match = "not a function"
""")
            plugin_path = f.name

        try:
            # When & Then
            with self.assertRaises(TypeError) as cm:
                PluginInstructionRule(plugin_python_path=plugin_path)

            self.assertIn("must be callable", str(cm.exception))
        finally:
            Path(plugin_path).unlink()


if __name__ == '__main__':
    unittest.main()
