import json
from typing import Union, Protocol

from colorama import Fore, Style
from claude_code_sdk import UserMessage, AssistantMessage, SystemMessage, ResultMessage, ToolResultBlock, TextBlock, ToolUseBlock

class DisplayClaudeCodeMessage(Protocol):
    def __call__(self, message: Union[UserMessage, AssistantMessage, SystemMessage, ResultMessage]) -> None: ...


def display_claude_code_message(message: Union[UserMessage, AssistantMessage, SystemMessage, ResultMessage]) -> None:
    """Pretty print a Claude SDK message based on its type."""

    if isinstance(message, AssistantMessage):
        print(f"\n{Style.BRIGHT}{Fore.WHITE}🤖 ASSISTANT MESSAGE{Style.RESET_ALL}")
        for i, block in enumerate(message.content):
            if isinstance(block, TextBlock):
                print(f"{block.text}")

            elif isinstance(block, ToolUseBlock):
                if block.name == "Write":
                    file_path = block.input["file_path"]
                    file_content = block.input["content"]
                    print(f"\n{Style.BRIGHT}{Fore.LIGHTGREEN_EX}Writing: {file_path}{Style.RESET_ALL}")
                    print(f"\n{Style.BRIGHT}{Fore.LIGHTCYAN_EX}{file_content}{Style.RESET_ALL}")
                elif block.name == "Edit":
                    file_path = block.input["file_path"]
                    old_string = block.input["old_string"]
                    new_string = block.input["new_string"]
                    
                    print(f"\n{Style.BRIGHT}{Fore.LIGHTYELLOW_EX}✏️ Editing: {file_path}{Style.RESET_ALL}")
                    
                    # Show the change in diff-like format
                    for line in old_string.split('\n'):
                        print(f"{Fore.RED}- {line}{Style.RESET_ALL}")
                    
                    print(f"\n{Style.BRIGHT}{Fore.GREEN}+ diff:{Style.RESET_ALL}")
                    for line in new_string.split('\n'):
                        print(f"{Fore.GREEN}+ {line}{Style.RESET_ALL}")
                    
                else:
                    print(f"\n{Style.BRIGHT}{Fore.WHITE}Using: {block.name}{Style.RESET_ALL}")
                    print(f"{json.dumps(block.input, indent=4, ensure_ascii=False)}")
            else:
                print(f"    Unknown block type: {type(block).__name__}")