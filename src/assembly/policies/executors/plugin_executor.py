"""
Plugin Instruction Executor

This module provides the PluginInstructionExecutor that dynamically loads
and executes Python plugin modules.
"""

import importlib.util
import os
import logging
from typing import AsyncGenerator

from assembly.core import InstructionExecutor, Instruction, AssemblerMessage
from assembly.runner_context import AssemblyContext

logger = logging.getLogger(__name__)


async def _load_and_execute_plugin(
    plugin_path: str,
    instruction: Instruction,
    **kwargs
) -> AsyncGenerator[AssemblerMessage, None]:
    """
    Dynamically load and execute a plugin executor.
    
    Args:
        plugin_path: Path to the Python plugin module
        instruction: The instruction to execute
        **kwargs: Additional arguments to pass to the executor
        
    Yields:
        AssemblerMessage: Messages from the executor
    """
    # Dynamically load module
    module_name = os.path.splitext(os.path.basename(plugin_path))[0]
    spec = importlib.util.spec_from_file_location(module_name, plugin_path)
    
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {plugin_path}")
    
    # Create and execute module
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    # Check if module has execute function
    if not hasattr(module, 'execute'):
        raise AttributeError(f"Module {plugin_path} does not have 'execute' function")
    
    # Execute the module's execute function
    async for message in module.execute(instruction, **kwargs):
        yield message


class PluginInstructionExecutor(InstructionExecutor):
    """
    Plugin-based instruction executor.
    
    This executor loads and executes Python modules that conform to the executor protocol:
    `async def execute(instruction: Instruction, **kwargs) -> AsyncGenerator[AssemblerMessage, None]:`
    """
    
    async def execute(
        self, 
        instruction: Instruction, 
        *, 
        plugin_python_path: str,
        **kwargs
    ) -> AsyncGenerator[AssemblerMessage, None]:
        """
        Execute a plugin-based executor.
        
        Args:
            instruction: The instruction to execute
            plugin_python_path: Path to plugin file (required)
            **kwargs: Parameters passed to plugin (including context and other executor_def params)
            
        Yields:
            AssemblerMessage: Messages from the plugin executor
            
        Raises:
            ValueError: If plugin_python_path is not provided
            FileNotFoundError: If plugin file doesn't exist
        """
        # Validate plugin path exists
        if not os.path.exists(plugin_python_path):
            raise FileNotFoundError(f"Plugin file not found: {plugin_python_path}")
        
        # Execute the plugin with all kwargs
        async for message in _load_and_execute_plugin(plugin_python_path, instruction, **kwargs):
            yield message

