"""Plugin-based instruction rule implementation"""

import importlib.util
import sys
from pathlib import Path
from typing import Callable
from ...core import InstructionRule, Instruction


class PluginInstructionRule(InstructionRule):
    """
    Instruction rule that loads matching logic from an external Python plugin file.

    The plugin file should define a function with signature:
        def match(instruction: Instruction, **kwargs) -> bool
    """

    def __init__(self, plugin_python_path: str, **kwargs):
        """
        Initialize the plugin-based rule.

        Args:
            plugin_python_path: File path to the plugin Python file
                                (e.g., '../../../src/features/rules/ignore_completed_step.py')
            **kwargs: Additional parameters to pass to the plugin's match function
        """
        self.plugin_python_path = plugin_python_path
        self.plugin_kwargs = kwargs
        self._match_func: Callable = self._load_plugin()

    def _load_plugin(self) -> Callable[[Instruction], bool]:
        """
        Load the plugin file and extract the match function.

        Returns:
            The match function from the plugin file

        Raises:
            FileNotFoundError: If the plugin file doesn't exist
            ImportError: If the plugin file cannot be loaded
            AttributeError: If the plugin doesn't have a 'match' function
        """
        plugin_path = Path(self.plugin_python_path)

        # Check if file exists
        if not plugin_path.exists():
            raise FileNotFoundError(f"Plugin file not found: {self.plugin_python_path}")

        # Generate a unique module name based on the file path
        module_name = f"_plugin_role_{plugin_path.stem}_{id(self)}"

        try:
            # Load the module from file
            spec = importlib.util.spec_from_file_location(module_name, plugin_path)
            if spec is None or spec.loader is None:
                raise ImportError(f"Failed to load spec from '{self.plugin_python_path}'")

            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
        except Exception as e:
            raise ImportError(
                f"Failed to import plugin file '{self.plugin_python_path}': {e}"
            ) from e

        if not hasattr(module, 'match'):
            raise AttributeError(
                f"Plugin file '{self.plugin_python_path}' must define a 'match' function"
            )

        match_func = getattr(module, 'match')
        if not callable(match_func):
            raise TypeError(
                f"'match' in plugin file '{self.plugin_python_path}' must be callable"
            )

        return match_func

    def match(self, instruction: Instruction) -> bool:
        """
        Determine if an instruction matches this rule using the loaded plugin.

        Args:
            instruction: The instruction to check

        Returns:
            True if the instruction matches this role, False otherwise
        """
        return self._match_func(instruction, **self.plugin_kwargs)
