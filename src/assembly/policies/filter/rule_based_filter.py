"""Rule-based instruction filter implementation"""

from typing import List
from ...core import InstructionFilter, InstructionRule, Instruction


class RuleBasedInstructionFilter(InstructionFilter):
    """
    Filter instructions based on rules.

    An instruction is allowed if it matches all of the specified rules.
    """

    def __init__(self, rules: List[InstructionRule]):
        """
        Initialize the rule-based filter.

        Args:
            rules: List of instruction rules to filter by
        """
        self._rules = rules

    def allow(self, instruction: Instruction) -> bool:
        """
        Determine if an instruction should be allowed based on rule matching.

        Args:
            instruction: The instruction to check

        Returns:
            True if the instruction matches all of the filter's rules,
            False otherwise
        """
        # If no rules specified, allow all instructions
        if not self._rules:
            return True

        # Check if instruction matches all of the specified rules
        return all(rule.match(instruction) for rule in self._rules)
