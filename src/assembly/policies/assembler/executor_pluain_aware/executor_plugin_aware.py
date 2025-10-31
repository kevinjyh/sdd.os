import importlib.util
import os
import logging
from colorama import Fore, Back, Style, init

from ....core import Assembler, AssemblerMessagePrinter, Instruction, InstructionExecutor
from ....core import AssemblerMessage
from ....runner_context import AssemblyContext

# Initialize colorama for cross-platform colored output
init(autoreset=True)

logger = logging.getLogger(__name__)

class _PluginInstructionExecutorImpl(InstructionExecutor):
    def __init__(self, instruction: Instruction, plugin_python_path: str, context: AssemblyContext,
                 printer: AssemblerMessagePrinter):
        self.instruction = instruction
        self.plugin_python_path = plugin_python_path
        self.context = context
        self.printer = printer

    async def execute(self, instruction: Instruction, **kwargs: dict) -> None:
        # Dynamically load module
        module_name = os.path.splitext(os.path.basename(self.plugin_python_path))[0]
        spec = importlib.util.spec_from_file_location(module_name, self.plugin_python_path)

        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {self.plugin_python_path}")

        # Create and execute module
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Assume that the module has an "execute" function that conforms to "executor" protocol
        #  `async def execute(instruction: Instruction, **kwargs) -> AsyncGenerator[AssemblerMessage, None]:`
        if not hasattr(module, 'execute'):
            raise AttributeError(f"Module {self.plugin_python_path} does not have 'execute' function")

        # Call the module's execute function and iterate through the async generator
        # The 'context' will be passed as part of kwargs, so executors can use it or ignore it
        async for message in module.execute(instruction, context=self.context, **kwargs):
            self.printer.print(instruction, message, self.context)


class InstructionExecutorPluginAwareAssembler(Assembler):
    """
    Dynamically execute the Python code stored at this path that conforms to "executor" protocol to execute instruction,
    and pass the instruction and any additional kwargs to the executor.
    
    Supports multiple executor types:
    - plugin: Traditional plugin executor with plugin_python_path
    - gen_flow: Composite executor that executes multiple executors in sequence
    """

    async def perform(self, instruction: Instruction, context: AssemblyContext,
                      printer: AssemblerMessagePrinter) -> None:
        executor_def = instruction.executor_def
        executor_type = executor_def.get('type', 'plugin')
        
        if executor_type == 'plugin':
            # Traditional plugin executor
            plugin_python_path = executor_def.get('plugin_python_path')
            if not plugin_python_path:
                raise ValueError("Plugin executor must have 'plugin_python_path'")
            if not os.path.exists(plugin_python_path):
                raise FileNotFoundError(f"Plugin file not found: {plugin_python_path}")

            executor = _PluginInstructionExecutorImpl(instruction, plugin_python_path, context, printer)
            await executor.execute(instruction, **context.executor_kwargs)
            
        elif executor_type == 'gen_flow':
            # Gen flow composite executor
            # The gen_flow_executor module handles the composite logic
            gen_flow_executor_path = os.path.join(
                os.path.dirname(__file__),
                '../../executors/gen_flow_executor.py'
            )
            if not os.path.exists(gen_flow_executor_path):
                raise FileNotFoundError(f"Gen flow executor not found: {gen_flow_executor_path}")
            
            executor = _PluginInstructionExecutorImpl(instruction, gen_flow_executor_path, context, printer)
            await executor.execute(instruction, **context.executor_kwargs)
            
        else:
            raise ValueError(f"Unknown executor type: {executor_type}")
