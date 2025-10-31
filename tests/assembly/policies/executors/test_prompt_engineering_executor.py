"""
Unit Test: Prompt Engineering Executor

This test verifies that PromptEngineeringExecutor correctly:
1. Loads prompt files
2. Calls AI API with correct parameters
3. Handles error conditions appropriately
"""

import unittest
import asyncio
import tempfile
import os
from pathlib import Path

from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from assembly.core import Instruction, InstructionDef
from assembly.runner_context import AssemblyContext
from tests.test_base import IntegrationTestCase
from .fixtures.mock_ai_api_caller import MockAIApiCaller, MockModelKey


class MockPrinter:
    """Mock printer that captures messages"""
    def __init__(self):
        self.messages = []
    
    def print(self, instruction, message, context):
        self.messages.append(str(message))
    
    def get_messages(self):
        return self.messages


class TestPromptEngineeringExecutor(IntegrationTestCase):
    """Test PromptEngineeringExecutor functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.assembler = ExecutorContainerAssembler()
        self.mock_ai_caller = MockAIApiCaller("Generated Python function")
        self.context = AssemblyContext(
            executor_kwargs={}, 
            ai_api_caller=self.mock_ai_caller
        )
        self.printer = MockPrinter()
        
        # Get the test prompt file path
        self.test_prompt_path = Path(__file__).parent / "fixtures" / "test_prompt.md"
    
    def tearDown(self):
        """Clean up test environment"""
        self.mock_ai_caller.clear_calls()
    
    def test_prompt_engineering_executor_success(self):
        """
        Test successful prompt engineering execution.
        
        Given: A PromptEngineeringExecutor with valid prompt file and AI provider
        When: The executor is invoked with proper parameters
        Then: It should load prompt, call AI API, and return responses
        """
        # Given
        executor_def = {
            'type': 'prompt_engineering',
            'prompt_path': str(self.test_prompt_path),
            'system_prompt': 'You are a helpful Python developer',
            'model_key': MockModelKey('test-model')
        }
        
        instruction = Instruction(
            text='Generate hello world function',
            instruction_text='Generate hello world function',
            instruction_def=InstructionDef(
                kind='Prompt Engineering Test',
                format='^Generate hello world function$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When
        asyncio.run(self.assembler.perform(instruction, self.context, self.printer))
        
        # Then - Verify AI API was called
        ai_calls = self.mock_ai_caller.get_calls()
        self.assertEqual(len(ai_calls), 1, "AI API should be called once")
        
        # Verify call parameters
        call = ai_calls[0]
        self.assertIn("Test Prompt for PromptEngineeringExecutor", call['prompt'])
        self.assertEqual("You are a helpful Python developer", call['system_prompt'])
        self.assertEqual("test-model", call['model_key'])
    
    def test_prompt_engineering_executor_missing_prompt_path(self):
        """
        Test error handling when prompt_path is missing.
        """
        # Given
        executor_def = {'type': 'prompt_engineering'}  # Missing prompt_path
        
        instruction = Instruction(
            text='Test missing prompt path',
            instruction_text='Test missing prompt path',
            instruction_def=InstructionDef(
                kind='Error Test',
                format='^Test missing prompt path$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When & Then
        with self.assertRaises(ValueError) as cm:
            asyncio.run(self.assembler.perform(instruction, self.context, self.printer))
        
        self.assertIn("requires 'prompt_path'", str(cm.exception))
    
    def test_prompt_engineering_executor_missing_ai_caller(self):
        """
        Test error handling when ai_api_caller is missing.
        """
        # Given
        executor_def = {
            'type': 'prompt_engineering',
            'prompt_path': str(self.test_prompt_path)
        }
        
        # Context without ai_api_caller
        context_without_ai = AssemblyContext(executor_kwargs={}, ai_api_caller=None)
        
        instruction = Instruction(
            text='Test missing AI caller',
            instruction_text='Test missing AI caller',
            instruction_def=InstructionDef(
                kind='Error Test',
                format='^Test missing AI caller$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When & Then
        with self.assertRaises(ValueError) as cm:
            asyncio.run(self.assembler.perform(instruction, context_without_ai, self.printer))
        
        self.assertIn("requires ai_api_caller", str(cm.exception))
    
    def test_prompt_engineering_executor_nonexistent_file(self):
        """
        Test error handling when prompt file doesn't exist.
        """
        # Given
        executor_def = {
            'type': 'prompt_engineering',
            'prompt_path': '/nonexistent/path/prompt.md'
        }
        
        instruction = Instruction(
            text='Test nonexistent file',
            instruction_text='Test nonexistent file',
            instruction_def=InstructionDef(
                kind='Error Test',
                format='^Test nonexistent file$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When & Then
        with self.assertRaises(FileNotFoundError) as cm:
            asyncio.run(self.assembler.perform(instruction, self.context, self.printer))
        
        self.assertIn("Prompt file not found", str(cm.exception))


if __name__ == '__main__':
    unittest.main()
