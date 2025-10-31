"""
Unit Test: Gen Flow with CodeGen Executors Only

This test verifies that ExecutorContainerAssembler with gen_flow executor
can execute multiple CodeGen executors in sequence.

Test scenario:
1. Create an ExecutorContainerAssembler
2. Create an instruction with gen_flow executor containing 2 CodeGen executors
3. Execute the instruction
4. Verify both executors were called in sequence
"""

import unittest
import os
import asyncio
from pathlib import Path

from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from assembly.core import Instruction, InstructionDef
from assembly.runner_context import AssemblyContext
from tests.test_base import IntegrationTestCase
from .fixtures import mock_codegen_executor


class MockPrinter:
    """Mock printer that does nothing"""
    def print(self, instruction, message, context):
        pass


class TestGenFlowCodeGenOnly(IntegrationTestCase):
    """Test ExecutorContainerAssembler with gen_flow executor (CodeGen only)"""
    
    def setUp(self):
        """Clean up any existing marker files before test"""
        self.marker_file_1 = mock_codegen_executor.get_marker_file(marker_id='1')
        self.marker_file_2 = mock_codegen_executor.get_marker_file(marker_id='2')
        
        # Clean up any existing marker files
        for marker_file in [self.marker_file_1, self.marker_file_2]:
            if os.path.exists(marker_file):
                os.remove(marker_file)
        
        # Create assembler and context
        self.assembler = ExecutorContainerAssembler()
        self.context = AssemblyContext(executor_kwargs={})
        self.printer = MockPrinter()
    
    def tearDown(self):
        """Clean up marker files after test"""
        for marker_file in [self.marker_file_1, self.marker_file_2]:
            if os.path.exists(marker_file):
                os.remove(marker_file)
    
    def test_gen_flow_with_multiple_codegen_executors(self):
        """
        Test that gen_flow executor can execute multiple CodeGen executors in sequence.
        
        Given: An ExecutorContainerAssembler with registered executors
        And: An instruction with gen_flow executor containing 2 CodeGen executors
        When: The assembler performs the instruction
        Then: Both CodeGen executors should be executed in sequence
        And: Both marker files should be created
        """
        # Given
        base_dir = Path(__file__).parent / "fixtures"
        
        # Create instruction with gen_flow executor
        executor_def = {
            'type': 'gen_flow',
            'executors': [
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_codegen_executor.py'),
                    'marker_id': '1'
                },
                {
                    'type': 'plugin',
                    'plugin_python_path': str(base_dir / 'mock_codegen_executor.py'),
                    'marker_id': '2'
                }
            ]
        }
        
        instruction = Instruction(
            text='執行測試指令, call table:',
            instruction_text='執行測試指令',
            instruction_def=InstructionDef(
                kind='CodeGen Only Test',
                format='^執行測試指令, call table:$',
                executor_def=executor_def
            ),
            executor_def=executor_def
        )
        
        # When
        asyncio.run(self.assembler.perform(instruction, self.context, self.printer))
        
        # Then - Verify both executors were called
        self.assertTrue(
            os.path.exists(self.marker_file_1),
            f"CodeGen executor 1 should have been executed - marker file not found: {self.marker_file_1}"
        )
        
        self.assertTrue(
            os.path.exists(self.marker_file_2),
            f"CodeGen executor 2 should have been executed - marker file not found: {self.marker_file_2}"
        )
        
        # Verify marker file contents
        with open(self.marker_file_1, "r") as f:
            content_1 = f.read()
            self.assertIn("Executed CodeGen Executor 1", content_1)
            self.assertIn("執行測試指令", content_1)
            self.assertIn("Marker ID: 1", content_1)
        
        with open(self.marker_file_2, "r") as f:
            content_2 = f.read()
            self.assertIn("Executed CodeGen Executor 2", content_2)
            self.assertIn("執行測試指令", content_2)
            self.assertIn("Marker ID: 2", content_2)


if __name__ == '__main__':
    unittest.main()
