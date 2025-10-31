"""
Unit Test: Rule-Based Instruction Filter

Tests the RuleBasedInstructionFilter implementation.
"""

import unittest
from assembly.core import Instruction, InstructionDef, InstructionRule
from assembly.policies.filter.rule_based_filter import RuleBasedInstructionFilter


class MockInstructionRule(InstructionRule):
    """Mock rule for testing"""

    def __init__(self, should_match: bool):
        self.should_match = should_match

    def match(self, instruction: Instruction) -> bool:
        return self.should_match


class TestRuleBasedInstructionFilter(unittest.TestCase):
    """Test RuleBasedInstructionFilter functionality"""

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
            executor_def={}
        )

    def test_empty_rules_allows_all(self):
        """
        Test that filter with no rules allows all instructions.

        Given: A filter with empty rules list
        When: Checking if an instruction is allowed
        Then: Should return True
        """
        # Given
        filter = RuleBasedInstructionFilter([])

        # When
        result = filter.allow(self.instruction)

        # Then
        self.assertTrue(result)

    def test_single_matching_rule_allows(self):
        """
        Test that instruction matching the rule is allowed.

        Given: A filter with one rule that matches
        When: Checking if an instruction is allowed
        Then: Should return True
        """
        # Given
        matching_rule = MockInstructionRule(should_match=True)
        filter = RuleBasedInstructionFilter([matching_rule])

        # When
        result = filter.allow(self.instruction)

        # Then
        self.assertTrue(result)

    def test_single_non_matching_rule_blocks(self):
        """
        Test that instruction not matching the rule is blocked.

        Given: A filter with one rule that doesn't match
        When: Checking if an instruction is allowed
        Then: Should return False
        """
        # Given
        non_matching_rule = MockInstructionRule(should_match=False)
        filter = RuleBasedInstructionFilter([non_matching_rule])

        # When
        result = filter.allow(self.instruction)

        # Then
        self.assertFalse(result)

    def test_all_rules_must_match(self):
        """
        Test that ALL rules must match for instruction to be allowed.

        Given: A filter with multiple rules where not all match
        When: Checking if an instruction is allowed
        Then: Should return False
        """
        # Given
        rule1 = MockInstructionRule(should_match=True)
        rule2 = MockInstructionRule(should_match=False)
        rule3 = MockInstructionRule(should_match=True)
        filter = RuleBasedInstructionFilter([rule1, rule2, rule3])

        # When
        result = filter.allow(self.instruction)

        # Then
        self.assertFalse(result)

    def test_all_rules_matching_allows(self):
        """
        Test that instruction is allowed when all rules match.

        Given: A filter with multiple rules that all match
        When: Checking if an instruction is allowed
        Then: Should return True
        """
        # Given
        rule1 = MockInstructionRule(should_match=True)
        rule2 = MockInstructionRule(should_match=True)
        rule3 = MockInstructionRule(should_match=True)
        filter = RuleBasedInstructionFilter([rule1, rule2, rule3])

        # When
        result = filter.allow(self.instruction)

        # Then
        self.assertTrue(result)


if __name__ == '__main__':
    unittest.main()
