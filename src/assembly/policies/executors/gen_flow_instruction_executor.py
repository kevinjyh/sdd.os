"""
Gen Flow Instruction Executor

This module provides the GenFlowInstructionExecutor that implements a composite
pattern for executing multiple child executors in sequence.
"""

import logging
from typing import AsyncGenerator

from assembly.core import InstructionExecutor, Instruction, AssemblerMessage, task_start, task_end
from assembly.runner_context import AssemblyContext
from assembly.policies.utils import integrate_executor_parameters

logger = logging.getLogger(__name__)


class GenFlowInstructionExecutor(InstructionExecutor):
    """
    Composite gen_flow instruction executor.
    
    This executor executes multiple child executors in sequence, implementing
    a composite pattern for complex execution flows.
    """
    
    def __init__(self, executor_container):
        """
        Initialize with a reference to the executor container.
        
        Args:
            executor_container: The container holding registered executors
        """
        self.executor_container = executor_container
    
    async def execute(
        self, 
        instruction: Instruction, 
        *, 
        context: AssemblyContext,
        executors: list = None,
        **kwargs
    ) -> AsyncGenerator[AssemblerMessage, None]:
        """
        Execute a gen_flow with multiple child executors.
        
        Args:
            instruction: The instruction to execute
            context: AssemblyContext (required)
            executors: List of child executor definitions (optional, fallback to executor_def)
            **kwargs: Additional parameters
                
        Yields:
            AssemblerMessage: Messages from all child executors
            
        Raises:
            ValueError: If executors list is missing or empty
        """
        # Get executors list - from parameter or instruction.executor_def
        if executors is None:
            executors = instruction.executor_def.get('executors', [])
        
        if not executors:
            raise ValueError("GenFlowInstructionExecutor requires 'executors' list in executor_def")
        
        yield task_start(f"Gen Flow: {len(executors)} steps")
        
        # Execute each child executor in sequence
        for idx, child_executor_def in enumerate(executors, 1):
            executor_type = child_executor_def.get('type', 'plugin')
            
            yield task_start(f"Gen Flow Step {idx}/{len(executors)} ({executor_type})")
            
            # Get the appropriate executor from container
            executor = self.executor_container.get_executor(executor_type)
            if not executor:
                raise ValueError(f"Unknown executor type: {executor_type}")
            
            # Create a temporary instruction with the child executor def
            child_instruction = Instruction(
                text=instruction.text,
                instruction_text=instruction.instruction_text,
                instruction_def=instruction.instruction_def,
                executor_def=child_executor_def
            )
            
            integrated_kwargs = integrate_executor_parameters(child_executor_def, context)
            
            # Execute the child executor with integrated kwargs
            async for message in executor.execute(child_instruction, **integrated_kwargs):
                yield message
            
            yield task_end(f"Gen Flow Step {idx}/{len(executors)} ({executor_type})")
        
        yield task_end(f"Gen Flow: {len(executors)} steps completed")

