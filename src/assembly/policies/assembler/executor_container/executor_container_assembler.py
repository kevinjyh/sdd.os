"""
Executor Container Assembler

This assembler uses a container pattern to manage and execute different types of
instruction executors. Instead of hardcoding executor logic, executors are registered
in a container and dynamically resolved based on their 'type' (defined in instruction.executor_def).

Default executors:
- plugin: assembly.policies.executors.PluginInstructionExecutor
- gen_flow: assembly.policies.executors.GenFlowInstructionExecutor
- prompt_engineering: assembly.policies.executors.PromptEngineeringExecutor
"""

import logging
from typing import Dict, Optional

from assembly.core import Assembler, AssemblerMessagePrinter, Instruction, InstructionExecutor
from assembly.runner_context import AssemblyContext
from assembly.policies.executors import PluginInstructionExecutor, GenFlowInstructionExecutor, PromptEngineeringExecutor
from assembly.policies.utils import integrate_executor_parameters

logger = logging.getLogger(__name__)


class ExecutorContainerAssembler(Assembler):
    """
    Container-based assembler that manages executor registration and execution.
    
    This assembler maintains a registry of executor types to executor implementations.
    When performing an instruction, it looks up the appropriate executor from the
    registry based on the executor type specified in the instruction's executor_def.
    """
    
    def __init__(self):
        """
        Initialize the assembler with an empty executor registry.
        
        Default executors (plugin, gen_flow) are registered automatically.
        """
        self._executor_registry: Dict[str, InstructionExecutor] = {}
        self._register_default_executors()
    
    def _register_default_executors(self):
        """Register default executor types."""

        # Register gen_flow executor (needs reference to this container)
        self.register_executor('gen_flow', GenFlowInstructionExecutor(self))

        # Register plugin executor
        self.register_executor('plugin', PluginInstructionExecutor())
        
        # Register prompt engineering executor
        self.register_executor('prompt_engineering', PromptEngineeringExecutor())
    
    def register_executor(self, executor_type: str, executor: InstructionExecutor):
        """
        Register an executor for a specific type.
        
        Args:
            executor_type: The type identifier for the executor
            executor: The executor implementation
        """
        logger.debug(f"Registering executor type: {executor_type}")
        self._executor_registry[executor_type] = executor
    
    def get_executor(self, executor_type: str) -> Optional[InstructionExecutor]:
        """
        Get an executor by type.
        
        Args:
            executor_type: The type identifier for the executor
            
        Returns:
            The executor implementation, or None if not found
        """
        return self._executor_registry.get(executor_type)
    
    async def perform(self, instruction: Instruction, context: AssemblyContext,
                      printer: AssemblerMessagePrinter) -> None:
        """
        Perform an instruction by delegating to the appropriate executor.
        
        This method:
        1. Extracts the executor type from the instruction's executor_def
        2. Looks up the appropriate executor from the registry
        3. Executes the instruction using the executor
        4. Prints messages from the executor using the provided printer
        
        Args:
            instruction: The instruction to execute
            context: The assembly context
            printer: The message printer
            
        Raises:
            ValueError: If the executor type is unknown or not registered
        """
        executor_def = instruction.executor_def
        executor_type = executor_def.get('type', 'plugin')
        
        logger.debug(f"Performing instruction with executor type: {executor_type}")
        
        # Get executor from registry
        executor = self.get_executor(executor_type)
        if not executor:
            available_types = ', '.join(self._executor_registry.keys())
            raise ValueError(
                f"Unknown executor type: {executor_type}. "
                f"Available types: {available_types}"
            )
        
        integrated_kwargs = integrate_executor_parameters(executor_def, context)
        
        # Execute with integrated kwargs and print messages
        try:
            async for message in executor.execute(instruction, **integrated_kwargs):
                printer.print(instruction, message, context)
        except TypeError as e:
            # Convert TypeError from missing required arguments to more descriptive ValueError
            error_msg = str(e)
            if "missing" in error_msg and "required keyword-only argument" in error_msg:
                # Extract parameter name from error message
                import re
                match = re.search(r"'([^']+)'", error_msg)
                param_name = match.group(1) if match else "parameter"
                raise ValueError(f"{executor_type.title()}Executor requires '{param_name}' parameter")
            else:
                raise

