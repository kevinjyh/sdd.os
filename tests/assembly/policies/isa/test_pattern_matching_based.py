"""
Unit tests for PatternMatchingBasedInstructionArchitecture.

This module establishes the test harness used to validate instruction matching
behavior provided by the ISA pattern matching implementation.
"""

import unittest

from assembly.core import InstructionDef, InstructionExecutorDef, Step
from assembly.policies.isa.pattern_matching_based import PatternMatchingBasedInstructionArchitecture


class TestPatternMatchingBasedInstructionArchitecture(unittest.TestCase):
    """Test suite skeleton for PatternMatchingBasedInstructionArchitecture."""

    def setUp(self):
        # Reusable executor metadata to ensure returned Instruction references original objects.
        self.primary_executor = InstructionExecutorDef(plugin_python_path="executor.primary")
        self.secondary_executor = InstructionExecutorDef(plugin_python_path="executor.secondary")
        self.case_variant_executor = InstructionExecutorDef(plugin_python_path="executor.case")

        # Instruction definitions mimicking realistic ISA entries with varied regex specificity.
        self.exact_match_def = InstructionDef(
            kind="Exact Match",
            format=r"^Deploy artifacts$",
            executor_def=self.primary_executor,
        )
        self.partial_match_def = InstructionDef(
            kind="Partial Match",
            format=r"^Deploy artifacts to staging$",
            executor_def=self.secondary_executor,
        )
        self.case_insensitive_def = InstructionDef(
            kind="Case Insensitive",
            format=r"^RESTART SERVICE$",
            executor_def=self.case_variant_executor,
        )

        # Steps emulate scheduler output; instruction_text drives regex matching.
        self.sample_step = Step(
            text="Deploy artifacts to production environment",
            instruction_text="Deploy artifacts",
        )
        self.extended_step = Step(
            text="Deploy artifacts to staging cluster",
            instruction_text="Deploy artifacts to staging",
        )
        self.case_variant_step = Step(
            text="Restart service with blue-green deployment",
            instruction_text="restart service",
        )
        self.unmatched_step = Step(
            text="Run database migrations",
            instruction_text="Run migrations",
        )
        self.padded_step = Step(
            text="Deploy artifacts with extra whitespace markers",
            instruction_text="  Deploy artifacts  ",
        )

    def test_sanity_import(self):
        """Ensure the instruction architecture class can be instantiated with empty definitions."""
        architecture = PatternMatchingBasedInstructionArchitecture(instruction_defs=[])
        self.assertIsNotNone(architecture)

    def test_fill_returns_none_with_empty_instruction_definitions(self):
        architecture = PatternMatchingBasedInstructionArchitecture(instruction_defs=[])

        result = architecture.fill(self.sample_step)

        # Empty definitions mean no regex is evaluated; expect no instruction.
        self.assertIsNone(result, "Expected None when no instruction definitions are defined.")

    def test_fill_returns_instruction_on_first_match(self):
        architecture = PatternMatchingBasedInstructionArchitecture(
            instruction_defs=[self.exact_match_def, self.partial_match_def]
        )

        result = architecture.fill(self.sample_step)

        self.assertIsNotNone(result, "Expected instruction when pattern matches.")
        # Returned instruction should preserve Step values and reuse matched definition.
        self.assertEqual(result.text, self.sample_step.text)
        self.assertEqual(result.instruction_text, self.sample_step.instruction_text)
        self.assertIs(result.instruction_def, self.exact_match_def)
        self.assertIs(result.executor_def, self.primary_executor)

    def test_fill_is_case_insensitive(self):
        architecture = PatternMatchingBasedInstructionArchitecture(
            instruction_defs=[self.case_insensitive_def]
        )

        result = architecture.fill(self.case_variant_step)

        # Flags=IGNORECASE should allow lowercase step to match uppercase pattern.
        self.assertIsNotNone(result, "Expected instruction match despite casing differences.")
        self.assertIs(result.instruction_def, self.case_insensitive_def)
        self.assertIs(result.executor_def, self.case_variant_executor)

    def test_fill_returns_none_when_no_definition_matches(self):
        architecture = PatternMatchingBasedInstructionArchitecture(
            instruction_defs=[self.exact_match_def, self.partial_match_def]
        )

        result = architecture.fill(self.unmatched_step)

        # No pattern aligns with the step, so scheduler should receive None.
        self.assertIsNone(result, "Expected None when no definition matches the step.")

    def test_fill_prioritizes_first_matching_definition(self):
        generic_def = InstructionDef(
            kind="Generic Deploy",
            format=r"^Deploy artifacts.*$",
            executor_def=self.primary_executor,
        )
        specific_def = InstructionDef(
            kind="Specific Deploy",
            format=r"^Deploy artifacts to staging$",
            executor_def=self.secondary_executor,
        )
        architecture = PatternMatchingBasedInstructionArchitecture(
            instruction_defs=[generic_def, specific_def]
        )

        result = architecture.fill(self.extended_step)

        # First matching definition wins even if later ones are more specific.
        self.assertIsNotNone(result, "Expected instruction when pattern matches.")
        self.assertIs(result.instruction_def, generic_def)
        self.assertIs(result.executor_def, self.primary_executor)

    def test_fill_requires_exact_match_for_anchored_patterns(self):
        architecture = PatternMatchingBasedInstructionArchitecture(
            instruction_defs=[self.exact_match_def]
        )

        result = architecture.fill(self.padded_step)

        self.assertIsNone(
            result,
            "Expected anchored pattern to fail when instruction_text contains leading/trailing whitespace.",
        )


if __name__ == "__main__":
    unittest.main()
