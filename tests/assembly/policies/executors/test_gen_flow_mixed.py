"""
Unit Test: Gen Flow with Mixed CodeGen and Prompt Executors

This test verifies that ExecutorContainerAssembler with gen_flow executor
can execute a mix of CodeGen and Prompt & Context Engineering executors in sequence.

Test scenario:
1. Create an ExecutorContainerAssembler
2. Create an instruction with gen_flow executor containing 4 executors:
   - CodeGen executor (positioning)
   - Prompt & Context executor (skeleton)
   - Prompt & Context executor (implementation)
   - CodeGen executor (finalization)
3. Execute the instruction
4. Verify all executors were called in the correct sequence
"""

import unittest
import os
import asyncio
from pathlib import Path

from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from assembly.core import Instruction, InstructionDef
from assembly.runner_context import AssemblyContext
from tests.test_base import IntegrationTestCase
from .fixtures import mock_codegen_executor, mock_prompt_context_executor
from .fixtures.mock_ai_provider import MockAIProvider


class MockPrinter:
    """Mock printer that does nothing"""
    def print(self, instruction, message, context):
        pass


class TestGenFlowMixedExecutors(IntegrationTestCase):
    """Test ExecutorContainerAssembler with gen_flow executor (mixed executors)"""
    
    def setUp(self):
        """Set up test environment"""
        self.marker_file_1 = mock_codegen_executor.get_marker_file(marker_id='1')
        self.marker_file_2 = mock_codegen_executor.get_marker_file(marker_id='2')
        self.skeleton_marker = os.path.join(
            os.path.dirname(mock_prompt_context_executor.marker_file),
            "mock_prompt_context_executor_skeleton.marker"
        )
        self.implementation_marker = os.path.join(
            os.path.dirname(mock_prompt_context_executor.marker_file),
            "mock_prompt_context_executor_implementation.marker"
        )
        
        # Clean up any existing marker files
        for marker_file in [self.marker_file_1, self.marker_file_2, 
                           self.skeleton_marker, self.implementation_marker]:
            if os.path.exists(marker_file):
                os.remove(marker_file)
        
        # Clear prompt calls tracking
        mock_prompt_context_executor.clear_prompt_calls()
        
        # Create assembler and context
        self.assembler = ExecutorContainerAssembler()
        self.context = AssemblyContext(executor_kwargs={})
        self.printer = MockPrinter()
        
        # Create mock AI provider
        self.mock_ai_provider = MockAIProvider()
    
    def tearDown(self):
        """Clean up test environment"""
        for marker_file in [self.marker_file_1, self.marker_file_2, 
                           self.skeleton_marker, self.implementation_marker]:
            if os.path.exists(marker_file):
                os.remove(marker_file)
        
        mock_prompt_context_executor.clear_prompt_calls()
    
    def test_gen_flow_with_mixed_executors(self):
        """
        Test that gen_flow executor can execute mixed CodeGen and Prompt executors in sequence.
        
        Given: An ExecutorContainerAssembler with registered executors
        And: An instruction with gen_flow executor containing 4 mixed executors
        When: The assembler performs the instruction
        Then: All 4 executors should be executed in sequence
        And: All marker files should be created
        """
        # Given
        base_dir = Path(__file__).parent / "fixtures"
        
        # Create instruction with gen_flow executor (4 mixed executors)
        executor_def = {
            'type': 'gen_flow',
            'executors': [
                # Step 1: CodeGen - Positioning
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_codegen_executor.py'),
                    'marker_id': '1'
                },
                # Step 2: Prompt - Skeleton
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_prompt_context_executor.py'),
                    'execution_id': 'skeleton',
                    'prompt_path': str(base_dir / 'test_skeleton_prompt.md'),
                    'context_api_specs_dir': 'api_specs',
                    'context_entity_specs_dir': 'entity_specs'
                },
                # Step 3: Prompt - Implementation
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_prompt_context_executor.py'),
                    'execution_id': 'implementation',
                    'prompt_path': str(base_dir / 'test_implementation_prompt.md'),
                    'context_api_specs_dir': 'api_specs',
                    'context_entity_specs_dir': 'entity_specs'
                },
                # Step 4: CodeGen - Finalization
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_codegen_executor.py'),
                    'marker_id': '2'
                }
            ]
        }
        
        instruction = Instruction(
            text='執行混合測試指令, call table:',
            instruction_text='執行混合測試指令',
            instruction_def=InstructionDef(
                kind='Mixed Flow Test',
                format='^執行混合測試指令, call table:$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When
        asyncio.run(self.assembler.perform(instruction, self.context, self.printer))
        
        # Then - Verify CodeGen executors were called
        self.assertTrue(
            os.path.exists(self.marker_file_1),
            f"CodeGen executor 1 should have been executed - marker file not found: {self.marker_file_1}"
        )
        
        self.assertTrue(
            os.path.exists(self.marker_file_2),
            f"CodeGen executor 2 should have been executed - marker file not found: {self.marker_file_2}"
        )
        
        # Verify Prompt executors were called
        self.assertTrue(
            os.path.exists(self.skeleton_marker),
            f"Prompt executor (skeleton) should have been executed - marker file not found: {self.skeleton_marker}"
        )
        
        self.assertTrue(
            os.path.exists(self.implementation_marker),
            f"Prompt executor (implementation) should have been executed - marker file not found: {self.implementation_marker}"
        )
        
        # Verify CodeGen marker contents
        with open(self.marker_file_1, "r") as f:
            content_1 = f.read()
            self.assertIn("Executed CodeGen Executor 1", content_1)
            self.assertIn("執行混合測試指令", content_1)
        
        with open(self.marker_file_2, "r") as f:
            content_2 = f.read()
            self.assertIn("Executed CodeGen Executor 2", content_2)
            self.assertIn("執行混合測試指令", content_2)
        
        # Verify Prompt executor marker contents
        with open(self.skeleton_marker, "r") as f:
            skeleton_content = f.read()
            self.assertIn("Executed Prompt & Context Engineering skeleton", skeleton_content)
            self.assertIn("執行混合測試指令", skeleton_content)
            self.assertIn("test_skeleton_prompt.md", skeleton_content)
            self.assertIn("api_specs", skeleton_content)
            self.assertIn("entity_specs", skeleton_content)
        
        with open(self.implementation_marker, "r") as f:
            implementation_content = f.read()
            self.assertIn("Executed Prompt & Context Engineering implementation", implementation_content)
            self.assertIn("執行混合測試指令", implementation_content)
            self.assertIn("test_implementation_prompt.md", implementation_content)
   
if __name__ == '__main__':
    unittest.main()
