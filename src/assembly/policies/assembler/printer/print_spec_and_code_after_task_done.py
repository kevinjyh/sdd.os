import time
import sys
import os
import yaml
from colorama import Fore, Style, init

from ....core import AssemblerMessagePrinter, Instruction
from ....core import AssemblerMessage
from ....runner_context import AssemblyContext

# Initialize colorama for cross-platform color support
init()


class PrintSpecAndCodeAfterTaskDone(AssemblerMessagePrinter):
    def __init__(self, typewriter_delay_ms: float = 0.0, enable_colors: bool = True):
        """
        Initialize the printer with typewriter effect and color support.

        Args:
            typewriter_delay_ms: Delay between characters in milliseconds (default: 0.2ms)
            enable_colors: Whether to enable colored output (default: True)
        """
        self.typewriter_delay_ms = typewriter_delay_ms
        self.enable_colors = enable_colors and self._supports_color()

    def _supports_color(self) -> bool:
        """
        Check if the terminal supports color output.

        Returns:
            True if colors are supported, False otherwise
        """
        # Check if stdout is a terminal and supports colors
        return (
            hasattr(sys.stdout, 'isatty') and
            sys.stdout.isatty() and
            'TERM' in os.environ and
            os.environ['TERM'] != 'dumb'
        )

    def _colorize(self, text: str, color: str) -> str:
        """
        Apply color to text if colors are enabled.

        Args:
            text: The text to colorize
            color: The colorama color code

        Returns:
            Colorized text or plain text if colors are disabled
        """
        if self.enable_colors:
            return f"{color}{text}{Style.RESET_ALL}"
        return text

    def _print_yaml_with_syntax_highlighting(self, yaml_data) -> None:
        """
        Print YAML content with syntax highlighting and proper formatting.

        Args:
            yaml_data: The YAML data (dict, list, or str) to print with highlighting
        """
        # Convert dict/list to YAML string if needed
        if isinstance(yaml_data, (dict, list)):
            try:
                yaml_content = yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, indent=2)
            except Exception:
                # Fallback to string representation if yaml.dump fails
                yaml_content = str(yaml_data)
        else:
            yaml_content = str(yaml_data)

        if not self.enable_colors:
            print(yaml_content)
            return

        lines = yaml_content.split('\n')
        for line in lines:
            if line.strip() == '':
                print()
                continue

            # Color different YAML elements
            if line.strip().startswith('#'):  # Comments
                print(self._colorize(line, Fore.LIGHTBLACK_EX))
            elif ':' in line and not line.strip().startswith('-'):
                # Key-value pairs
                if ':' in line:
                    key_part, value_part = line.split(':', 1)
                    colored_key = self._colorize(key_part + ':', Fore.LIGHTCYAN_EX)
                    if value_part.strip():
                        # Check if value looks like a string, number, or boolean
                        value_stripped = value_part.strip()
                        if value_stripped.lower() in ['true', 'false']:
                            colored_value = self._colorize(value_part, Fore.LIGHTMAGENTA_EX)
                        elif value_stripped.replace('.', '').replace('-', '').isdigit():
                            colored_value = self._colorize(value_part, Fore.LIGHTYELLOW_EX)
                        else:
                            colored_value = self._colorize(value_part, Fore.LIGHTWHITE_EX)
                        print(colored_key + colored_value)
                    else:
                        print(colored_key)
            elif line.strip().startswith('-'):  # List items
                indent = len(line) - len(line.lstrip())
                dash_part = line[:indent] + '-'
                rest_part = line[indent+1:]
                colored_dash = self._colorize(dash_part, Fore.LIGHTYELLOW_EX)
                colored_rest = self._colorize(rest_part, Fore.LIGHTWHITE_EX)
                print(colored_dash + colored_rest)
            else:
                # Default coloring for other content
                print(self._colorize(line, Fore.LIGHTWHITE_EX))

    def _typewriter_print(self, text: str, color: str = None) -> None:
        """
        Print text with a typewriter effect - one character at a time with delay.

        Args:
            text: The text to print with typewriter effect
            color: Optional colorama color to apply to the text
        """
        if color and self.enable_colors:
            # Print color code first, then typewriter effect for text only, then reset
            print(color, end='', flush=True)
            for char in text:
                print(char, end='', flush=True)
                time.sleep(self.typewriter_delay_ms / 1000.0)  # Convert ms to seconds
            print(Style.RESET_ALL, end='', flush=True)  # Reset color
        else:
            for char in text:
                print(char, end='', flush=True)
                time.sleep(self.typewriter_delay_ms / 1000.0)  # Convert ms to seconds
        print()  # Add a final newline

    def print(self, instruction: Instruction, msg: AssemblerMessage, context: AssemblyContext) -> None:
        if msg.message_type == AssemblerMessage.MessageType.TASK_END:
            code = msg.kwargs.get('code')
            # If code is not none -> means the code has been generated -> task has been done
            if code is not None:
                # Print colorized header for specification
                spec_header = "============================ Executable Specification ============================"
                print(self._colorize(spec_header, Style.BRIGHT + Fore.LIGHTGREEN_EX))

                # Print specification text in white color
                self._typewriter_print(instruction.text, Fore.LIGHTWHITE_EX)

                api_spec = msg.kwargs.get('api_spec')
                if api_spec is not None:
                    # Print colorized header for API spec
                    api_spec_header = "================================ SSOT: API Spec ================================"
                    print(self._colorize(api_spec_header, Style.BRIGHT + Fore.LIGHTGREEN_EX))
                    self._print_yaml_with_syntax_highlighting(api_spec)

                entity_spec = msg.kwargs.get('entity_spec')
                if entity_spec is not None:
                    # Print colorized header for entity spec
                    entity_spec_header = "================================ SSOT: Entity Spec ================================"
                    print(self._colorize(entity_spec_header, Style.BRIGHT + Fore.LIGHTGREEN_EX))
                    self._print_yaml_with_syntax_highlighting(entity_spec)


                # Print colorized header for test code
                code_header = "================================ Test Code ================================"
                print(self._colorize(code_header, Style.BRIGHT + Fore.LIGHTYELLOW_EX))

                # Print code in blue color
                self._typewriter_print(code, Fore.LIGHTBLUE_EX)