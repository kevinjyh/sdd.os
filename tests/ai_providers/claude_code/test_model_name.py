"""Tests for ClaudeModel enum and related functionality."""

import unittest

from ai_providers.claude_code.model_name import ClaudeModel

class TestClaudeModel(unittest.TestCase):
    """Test cases for ClaudeModel enum."""

    def test_all_enum_values_are_valid(self):
        """Test that all enum values pass validation."""
        for model in ClaudeModel:
            with self.subTest(model=model):
                self.assertTrue(ClaudeModel.validate_model(model.value))

    def test_validate_model_invalid_models(self):
        """Test validate_model with invalid model names."""
        invalid_models = [
            "invalid-model",
            "claude-3-haiku",  # Missing date
            "claude-4-sonnet-20240101",  # Wrong format
            "",  # Empty string
            "claude-3-haiku-20240307-extra",  # Extra suffix
            "CLAUDE-3-HAIKU-20240307",  # Wrong case
            None  # None type would cause TypeError, but we should handle gracefully
        ]

        for model in invalid_models[:-1]:  # Exclude None for now
            with self.subTest(model=model):
                self.assertFalse(ClaudeModel.validate_model(model))

    def test_validate_model_with_none(self):
        """Test validate_model with None input."""
        # This should handle TypeError gracefully
        try:
            result = ClaudeModel.validate_model(None)
            self.assertFalse(result)
        except TypeError:
            # If it raises TypeError, that's also acceptable behavior
            pass

    def test_consistency_between_validate_and_from_string(self):
        """Test that validate_model and from_string are consistent."""
        # All valid models for validate_model should work with from_string
        for model in ClaudeModel:
            model_str = model.value
            with self.subTest(model_str=model_str):
                self.assertTrue(ClaudeModel.validate_model(model_str))
                self.assertEqual(ClaudeModel.from_string(model_str), model)

    def test_from_string_invalid_models(self):
        """Test from_string with invalid model names."""
        invalid_models = [
            "invalid-model",
            "claude-3-haiku",  # Missing date
            "claude-4-sonnet-20240101",  # Wrong format
            "",  # Empty string
            "claude-3-haiku-20240307-extra",  # Extra suffix
            "CLAUDE-3-HAIKU-20240307"  # Wrong case
        ]

        for model in invalid_models:
            with self.subTest(model=model):
                with self.assertRaises(ValueError) as context:
                    ClaudeModel.from_string(model)
                self.assertIn(f"invalid model name: {model}", str(context.exception))

    def test_from_string_with_none(self):
        """Test from_string with None input."""
        with self.assertRaises(ValueError) as context:
            ClaudeModel.from_string(None)
        self.assertIn("invalid model name: None", str(context.exception))

    def test_validate_model_type_safety(self):
        """Test validate_model with different types."""
        # Test with non-string types
        non_string_inputs = [123, [], {}, True, False]

        for input_val in non_string_inputs:
            with self.subTest(input_val=input_val):
                # Should either return False or raise TypeError
                try:
                    result = ClaudeModel.validate_model(input_val)
                    self.assertFalse(result)
                except TypeError:
                    # TypeError is also acceptable
                    pass


if __name__ == '__main__':
    unittest.main()