"""
Unit tests for GherkinSpec class.

Tests the parsing of Gherkin features and the correct extraction of
step text and instruction_text from various Gherkin constructs.
"""

import unittest
import asyncio

from gherkin_spec.spec import GherkinSpec
from assembly.core import Step


class TestGherkinSpec(unittest.TestCase):
    """Test cases for GherkinSpec class"""

    def test_basic_scenario_steps(self):
        """Test parsing basic scenario steps with correct text and instruction_text"""
        # Given a simple Gherkin feature with one scenario
        gherkin_content = """
Feature: Test Feature
  Basic feature for testing

  Scenario: Simple test
    Given I have a test condition
    When I perform an action
    Then I should see a result
"""

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have 3 steps with correct text and instruction_text
        self.assertEqual(len(steps), 3)

        # Check first step
        self.assertEqual(steps[0].text, "I have a test condition")
        self.assertEqual(steps[0].instruction_text, "I have a test condition")

        # Check second step
        self.assertEqual(steps[1].text, "I perform an action")
        self.assertEqual(steps[1].instruction_text, "I perform an action")

        # Check third step
        self.assertEqual(steps[2].text, "I should see a result")
        self.assertEqual(steps[2].instruction_text, "I should see a result")

    def test_multiline_step_text(self):
        """Test that instruction_text only contains the first line when step text has multiple lines"""
        # Given a Gherkin feature with docstring (which creates multiline content)
        gherkin_content = '''
Feature: Multiline Test
  Testing multiline step text

  Scenario: Docstring step
    Given I have a step with docstring:
      """
      This is line 1
      This is line 2
      This is line 3
      """
    When I perform an action
'''

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have 2 steps
        self.assertEqual(len(steps), 2)

        # First step should have multiline text but single line instruction_text
        first_step = steps[0]

        # THIS WILL FAIL - we expect text to include the docstring content
        expected_full_text = '''I have a step with docstring:
"""
This is line 1
This is line 2
This is line 3
"""'''
        expected_instruction = "I have a step with docstring:"

        self.assertEqual(first_step.text, expected_full_text)  # Should include docstring
        self.assertEqual(first_step.instruction_text, expected_instruction)  # Should only be first line

    def test_background_steps(self):
        """Test parsing steps from background sections"""
        # Given a Gherkin feature with background
        gherkin_content = """
Feature: Background Test
  Testing background steps

  Background:
    Given I have some initial setup
    And I have some preconditions

  Scenario: First scenario
    When I perform action 1
    Then I see result 1

  Scenario: Second scenario
    When I perform action 2
    Then I see result 2
"""

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have background steps + scenario steps
        self.assertEqual(len(steps), 6)  # 2 background + 2 from first scenario + 2 from second scenario

        # Check background steps come first
        self.assertEqual(steps[0].text, "I have some initial setup")
        self.assertEqual(steps[0].instruction_text, "I have some initial setup")

        self.assertEqual(steps[1].text, "I have some preconditions")
        self.assertEqual(steps[1].instruction_text, "I have some preconditions")

        # Check scenario steps
        self.assertEqual(steps[2].text, "I perform action 1")
        self.assertEqual(steps[3].text, "I see result 1")
        self.assertEqual(steps[4].text, "I perform action 2")
        self.assertEqual(steps[5].text, "I see result 2")

    def test_rule_scenarios(self):
        """Test parsing steps from scenarios within rules"""
        # Given a Gherkin feature with rules containing scenarios
        gherkin_content = """
Feature: Rule Test
  Testing rules with scenarios

  Rule: First business rule
    Background:
      Given I have rule background setup

    Scenario: Rule scenario 1
      When I test rule condition 1
      Then I get rule result 1

    Scenario: Rule scenario 2
      When I test rule condition 2
      Then I get rule result 2

  Rule: Second business rule
    Scenario: Another rule scenario
      When I test another condition
      Then I get another result
"""

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have all steps from rules
        self.assertEqual(len(steps), 7)  # 1 rule background + 2+2 from first rule + 2 from second rule

        # Check rule background step
        self.assertEqual(steps[0].text, "I have rule background setup")
        self.assertEqual(steps[0].instruction_text, "I have rule background setup")

        # Check first rule scenarios
        self.assertEqual(steps[1].text, "I test rule condition 1")
        self.assertEqual(steps[2].text, "I get rule result 1")
        self.assertEqual(steps[3].text, "I test rule condition 2")
        self.assertEqual(steps[4].text, "I get rule result 2")

        # Check second rule scenario
        self.assertEqual(steps[5].text, "I test another condition")
        self.assertEqual(steps[6].text, "I get another result")

    def test_empty_feature(self):
        """Test handling of empty feature"""
        # Given an empty Gherkin feature
        gherkin_content = """
Feature: Empty Feature
  This feature has no scenarios
"""

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have no steps
        self.assertEqual(len(steps), 0)

    def test_empty_step_text(self):
        """Test handling of steps with empty or None text"""
        # Given a Gherkin feature - this test simulates edge case handling
        gherkin_content = """
Feature: Edge Case Test
  Testing edge cases

  Scenario: Normal step
    Given I have a normal step
"""

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should handle normal case correctly
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].text, "I have a normal step")
        self.assertEqual(steps[0].instruction_text, "I have a normal step")

    def test_datatable_step_text(self):
        """Test parsing steps with data tables - table data should be included in text"""
        # Given a Gherkin feature with data tables
        gherkin_content = '''
Feature: DataTable Test
  Testing data table step text

  Scenario: Steps with tables
    Given I create users:
      | name | email | age |
      | John | john@test.com | 25 |
      | Jane | jane@test.com | 30 |
    When I verify results:
      | status | count |
      | success | 2 |
    Then I should see success
'''

        spec = GherkinSpec(gherkin_content)

        # When we get the steps
        steps = []
        async def collect_steps():
            async for step in spec.steps():
                steps.append(step)

        asyncio.run(collect_steps())

        # Then we should have 3 steps
        self.assertEqual(len(steps), 3)

        # First step with data table
        first_step = steps[0]

        # THIS WILL FAIL - we expect text to include the table data
        expected_full_text = '''I create users:
| name | email | age |
| John | john@test.com | 25 |
| Jane | jane@test.com | 30 |'''
        expected_instruction = "I create users:"

        self.assertEqual(first_step.text, expected_full_text)  # Should include table
        self.assertEqual(first_step.instruction_text, expected_instruction)  # Should only be first line
