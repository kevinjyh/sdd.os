import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Protocol

from colorama import Fore, Style

# Ensure STDOUT/STDERR use UTF-8 so Chinese text does not become mojibake on Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

_DISPLAY_CWD: Optional[Path] = None


def set_display_cwd(path: Optional[str]) -> None:
    global _DISPLAY_CWD
    _DISPLAY_CWD = Path(path).resolve() if path else None


class DisplayCodexMessage(Protocol):
    """Protocol for displaying Codex CLI messages"""
    def __call__(self, message: Dict[str, Any]) -> None: ...


def display_codex_message(message: Dict[str, Any]) -> None:
    """Format and display Codex CLI messages based on event type."""
    
    event_type = message.get("type", "")

    # Primary Codex JSONL event types
    if event_type == "response_item":
        _display_response_item(message)
    elif event_type in ("item.started", "item.completed"):
        _display_item_event(message)
    elif event_type in ("turn.started", "turn.completed"):
        _display_turn_event(message)
    elif event_type in ("thread.started", "thread.completed"):
        _display_thread_event(message)
    elif event_type == "event_msg":
        _display_event_msg(message)
    elif event_type == "session_meta":
        _display_session_meta(message)
    elif event_type == "usage":
        _display_usage(message)
    elif event_type == "turn_context":
        pass
    else:
        pass


def _display_response_item(message: Dict[str, Any]) -> None:
    """Display response_item events"""
    payload = message.get("payload", {})
    payload_type = payload.get("type", "")

    if payload_type == "function_call":
        # Similar to Claude Code's ToolUseBlock
        _display_function_call(payload)
    elif payload_type == "function_call_output":
        # Tool execution result
        _display_function_output(payload)
    elif payload_type == "custom_tool_call":
        # Custom tool (e.g., apply_patch)
        _display_custom_tool_call(payload)
    elif payload_type == "custom_tool_call_output":
        # Custom tool result
        _display_custom_tool_output(payload)
    elif payload_type == "message":
        # Assistant/User message
        _display_assistant_message(payload)
    elif payload_type == "reasoning":
        # Reasoning content (similar to thinking)
        _display_reasoning(payload)
    # Other payload types are ignored for now


def _display_function_call(payload: Dict[str, Any]) -> None:
    """Display function_call events (similar to Claude Code's ToolUseBlock)"""
    name = payload.get("name", "unknown")
    arguments = payload.get("arguments", "")

    # Special-case common tools (mirrors Claude Code's Write/Edit handling)
    if name == "shell":
        try:
            args = json.loads(arguments)
            command = args.get("command", [])
            if isinstance(command, list):
                command_str = " ".join(command)
            else:
                command_str = str(command)

            print(f"\n{Style.BRIGHT}{Fore.YELLOW}🔧 Executing Shell:{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{command_str}{Style.RESET_ALL}")
        except:  # noqa: E722
            print(f"\n{Style.BRIGHT}{Fore.WHITE}Using: {name}{Style.RESET_ALL}")
            print(f"{arguments}")
    else:
        print(f"\n{Style.BRIGHT}{Fore.WHITE}Using: {name}{Style.RESET_ALL}")
        print(f"{arguments}")


def _display_function_output(payload: Dict[str, Any]) -> None:
    """Display function_call_output"""
    output = payload.get("output", "")

    # Parse the output (usually a JSON string)
    try:
        output_data = json.loads(output)
        actual_output = output_data.get("output", "")
        metadata = output_data.get("metadata", {})
        exit_code = metadata.get("exit_code", None)

        if exit_code is not None and exit_code != 0:
            print(f"{Fore.RED}❌ Exit Code: {exit_code}{Style.RESET_ALL}")

        # Show only the first few non-empty lines of output to avoid noise
        if actual_output and actual_output.strip():
            lines = actual_output.strip().split('\n')
            if len(lines) > 10:
                print(f"{Fore.WHITE}{chr(10).join(lines[:10])}...{Style.RESET_ALL}")
            else:
                print(f"{Fore.WHITE}{actual_output}{Style.RESET_ALL}")
    except:  # noqa: E722
        # Fallback to raw output when parsing fails
        if output and output.strip():
            print(f"{Fore.WHITE}{output[:100]}{Style.RESET_ALL}")


def _display_custom_tool_call(payload: Dict[str, Any]) -> None:
    """Display custom_tool_call"""
    name = payload.get("name", "unknown")
    input_data = payload.get("input", "")

    if name == "apply_patch":
        # Similar to Claude Code's Edit handling
        print(f"\n{Style.BRIGHT}{Fore.LIGHTYELLOW_EX}✏️ Applying Patch{Style.RESET_ALL}")

        # Try to parse the patch payload
        if "*** Add File:" in input_data:
            # New file
            lines = input_data.split('\n')
            for line in lines:
                if line.startswith("*** Add File:"):
                    filename = line.replace("*** Add File:", "").strip()
                    print(f"{Style.BRIGHT}{Fore.LIGHTGREEN_EX}Adding: {filename}{Style.RESET_ALL}")
                    break
        elif "*** Update File:" in input_data:
            # Updated file
            lines = input_data.split('\n')
            for line in lines:
                if line.startswith("*** Update File:"):
                    filename = line.replace("*** Update File:", "").strip()
                    print(f"{Style.BRIGHT}{Fore.LIGHTYELLOW_EX}Editing: {filename}{Style.RESET_ALL}")
                    break

            # Render the diff (matches Claude Code's Edit format)
            for line in input_data.split('\n'):
                if line.startswith('-') and not line.startswith('---'):
                    print(f"{Fore.RED}{line}{Style.RESET_ALL}")
                elif line.startswith('+') and not line.startswith('+++'):
                    print(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
    else:
        print(f"\n{Style.BRIGHT}{Fore.WHITE}Custom Tool: {name}{Style.RESET_ALL}")


def _display_custom_tool_output(payload: Dict[str, Any]) -> None:
    """Display custom_tool_call_output"""
    output = payload.get("output", "")

    try:
        output_data = json.loads(output)
        actual_output = output_data.get("output", "")
        if actual_output and actual_output.strip():
            print(f"{Fore.GREEN}✓ {actual_output}{Style.RESET_ALL}")
    except:  # noqa: E722
        if output and output.strip():
            print(f"{Fore.GREEN}✓ {output}{Style.RESET_ALL}")


def _display_assistant_message(payload: Dict[str, Any]) -> None:
    """Display assistant messages (similar to Claude Code's AssistantMessage TextBlock)"""
    role = payload.get("role", "")
    content = payload.get("content", [])

    if role == "assistant":
        print(f"\n{Style.BRIGHT}{Fore.WHITE}🤖 ASSISTANT MESSAGE{Style.RESET_ALL}")

        # content is an array of blocks
        for block in content:
            block_type = block.get("type", "")
            if block_type == "output_text":
                text = block.get("text", "")
                if text:
                    print(f"{text}")
            elif block_type == "tool_response":
                name = block.get("name", "")
                text = block.get("text", "")
                print(f"{Fore.GREEN}✓ {name}: {text}{Style.RESET_ALL}")


def _display_reasoning(payload: Dict[str, Any]) -> None:
    """Display reasoning content"""
    summary = payload.get("summary", [])
    # Show summary only; skip encrypted_content
    for item in summary:
        if item.get("type") == "summary_text":
            text = item.get("text", "")
            if text:
                print(f"{Fore.YELLOW}💭 {text}{Style.RESET_ALL}")


def _display_event_msg(message: Dict[str, Any]) -> None:
    """Display event_msg events"""
    payload = message.get("payload", {})
    payload_type = payload.get("type", "")

    if payload_type == "agent_message":
        # Agent message
        msg = payload.get("message", "")
        if msg:
            print(f"\n{Fore.GREEN}🤖 {msg}{Style.RESET_ALL}")
    elif payload_type == "agent_reasoning":
        # Agent reasoning
        text = payload.get("text", "")
        if text:
            print(f"{Fore.YELLOW}💭 {text}{Style.RESET_ALL}")
    elif payload_type == "token_count":
        # Token usage
        info = payload.get("info", {})
        if info:
            _display_token_info(info)
    elif payload_type == "user_message":
        # User message
        msg = payload.get("message", "")
        if msg:
            print(f"\n{Fore.CYAN}👤 USER: {msg}{Style.RESET_ALL}")


def _display_token_info(info: Dict[str, Any]) -> None:
    """Display token count info"""
    total_usage = info.get("total_token_usage", {})
    if total_usage:
        total = total_usage.get("total_tokens", 0)
        input_tokens = total_usage.get("input_tokens", 0)
        output_tokens = total_usage.get("output_tokens", 0)

        # Only show the totals to reduce noise
        print(f"{Fore.MAGENTA}📊 Tokens: {input_tokens}+{output_tokens}={total}{Style.RESET_ALL}")


def _display_session_meta(message: Dict[str, Any]) -> None:
    """Display session_meta event"""
    payload = message.get("payload", {})
    session_id = payload.get("id", "")
    cwd = payload.get("cwd", "")

    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}📋 Session Started{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    if session_id:
        print(f"Session ID: {session_id[:20]}...")
    if cwd:
        print(f"Working Dir: {cwd}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")


def _display_item_event(message: Dict[str, Any]) -> None:
    payload = message.get("item", {})
    item_type = payload.get("type", "")
    status = payload.get("status", "")
    command = payload.get("command", "")
    reasoning = payload.get("text", "") or payload.get("reasoning", "")
    # aggregated_output = payload.get("aggregated_output", "")
    exit_code = payload.get("exit_code", None)

    if item_type == "command_execution":
        if status == "in_progress":
            print(f"\n{Style.BRIGHT}{Fore.YELLOW}⚙️ Running:{Style.RESET_ALL} {command}")
        else:
            print(f"\n{Style.BRIGHT}{Fore.YELLOW}⚙️ Complete:{Style.RESET_ALL} {command}")
            if exit_code is not None:
                color = Fore.GREEN if exit_code == 0 else Fore.RED
                print(f"{color}Exit Code: {exit_code}{Style.RESET_ALL}")
            #if aggregated_output:
            #    _print_with_indent(aggregated_output)
            #    supplement = _maybe_reread_utf8(command, aggregated_output)
            #    if supplement:
            #        print(f"{Fore.CYAN}📄 UTF-8 content:{Style.RESET_ALL}")
            #        _print_with_indent(supplement, color=Fore.CYAN)
    elif item_type == "reasoning":
        if reasoning:
            print(f"\n{Fore.YELLOW}💭Thinking - {reasoning}{Style.RESET_ALL}")
    elif item_type == "agent_message":
        text = payload.get("text", "")
        if text:
            print(f"\n{Style.BRIGHT}{Fore.GREEN}🤖 Message{Style.RESET_ALL}")
            print(f"{Fore.GREEN}{text}")


def _display_turn_event(message: Dict[str, Any]) -> None:
    event_type = message.get("type")
    if event_type == "turn.started":
        print(f"{Fore.CYAN}{'─'*40}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🔁 Turn Started{Style.RESET_ALL}")
    elif event_type == "turn.completed":
        usage = message.get("usage", {})
        _display_usage({"payload": usage})
        print(f"{Fore.CYAN}🔁 Turn Completed{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'─'*40}{Style.RESET_ALL}")


def _display_thread_event(message: Dict[str, Any]) -> None:
    event_type = message.get("type")
    if event_type == "thread.started":
        thread_id = message.get("thread_id", "")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🧵 Thread Started{Style.RESET_ALL} {thread_id}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    elif event_type == "thread.completed":
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🧵 Thread Completed{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")


def _display_usage(message: Dict[str, Any]) -> None:
    payload = message.get("payload", message.get("usage", {}))
    if not payload:
        return

    total = payload.get("total_tokens")
    input_tokens = payload.get("input_tokens")
    output_tokens = payload.get("output_tokens")
    if total is not None:
        print(f"{Fore.MAGENTA}📊 Tokens: {input_tokens or 0} + {output_tokens or 0} = {total}{Style.RESET_ALL}")


def _print_with_indent(text: str, indent: int = 2, color: Optional[str] = Fore.WHITE) -> None:
    indentation = " " * indent
    for line in text.rstrip().splitlines():
        print(f"{color}{indentation}{line}{Style.RESET_ALL}")


def _maybe_reread_utf8(command: str, aggregated_output: str) -> Optional[str]:
    if "?" not in aggregated_output and "Get-Content" not in command:
        return None
    path = _extract_path_from_get_content(command)
    if not path:
        return None
    candidates = []
    if _DISPLAY_CWD:
        candidates.append((_DISPLAY_CWD / path).resolve())
    candidates.append(Path(path).resolve())
    for candidate in candidates:
        try:
            return candidate.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        except UnicodeDecodeError:
            try:
                return candidate.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
    return None


def _extract_path_from_get_content(command: str) -> Optional[str]:
    if "Get-Content" not in command:
        return None
    pattern = re.compile(
        r"Get-Content\s+(?:-Encoding\s+\S+\s+)?(?:(?:['\"])(.+?)(?:['\"])|([^\s\"']+))",
        re.IGNORECASE
    )
    match = pattern.search(command)
    if not match:
        return None
    path = match.group(1) or match.group(2)
    if not path:
        return None
    return path.strip().strip("'\"")
