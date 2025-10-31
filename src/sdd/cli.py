#!/usr/bin/env python3
"""
SDD (Specification-Driven Development) Main Entry Point

This scripts provides an automated development system that:
1. Takes a BDD project with automated tests but no business logic implementation
2. Automatically connects to Claude Code SDK to implement the missing business logic
3. Continuously develops until all tests pass
4. Provides detailed logging and progress tracking
5. Commits changes after each development iteration
"""

import anyio
import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

from ai_providers import add_ai_provider_arguments, initialize_ai_provider

# Add src to Python path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from sdd.runners.naive_tdd_runner import run
from sdd.test_runner import ScriptTestRunner
from sdd.command import run_verify_command
from colorama import init, Fore, Style


def setup_environment(script_path: str):
    """Initialize the environment for SDD execution"""
    # Initialize colorama for cross-platform colored output
    init(autoreset=True)

    # Ensure a verify script exists (resolve relative to this file, not CWD)
    if not os.path.exists(script_path):
        print(f"{Fore.RED}Error: verify_mvn.sh not found at {script_path}.{Style.RESET_ALL}")
        sys.exit(1)


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="SDD Auto-Development System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main_sdd.py --cwd ./benchmark/特務人資系統/skeleton
  python main_sdd.py --cwd ./my-project --verbose
  python main_sdd.py --help
        """
    )

    parser.add_argument(
        "--cwd",
        type=str,
        help="The AI's working directory for the project you want AI to develop"
    )

    parser.add_argument(
        "--test-runner-path", "-tr",
        dest="test_runner_path",
        type=str,
        default=None,
        help="Path to the Maven executable to use (defaults to 'mvn' on PATH)"
    )

    parser.add_argument(
        "--main-dev-prompt-path",
        dest="main_dev_prompt_path",
        type=str,
        default="src/sdd/prompts/do-implement.md",
        help="Path to the main implementation prompt file"
    )

    parser.add_argument(
        "--system-prompt-path",
        dest="system_prompt_path",
        type=str,
        default="src/sdd/prompts/now-implement-system.md",
        help="Path to the system implementation prompt file"
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Set logging level (default: INFO)"
    )

    # Add AI Provider arguments using shared utility
    add_ai_provider_arguments(parser)

    return parser.parse_args()


async def main():
    """Main entry point for SDD auto-development system"""
    try:
        args = parse_arguments()

        # Setup logging configuration for root logger
        # This ensures all module loggers inherit the same configuration
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, args.log_level.upper()))

        # Create console handler with formatter
        console_handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)

        # Clear any existing handlers and add our custom one
        root_logger.handlers.clear()
        root_logger.addHandler(console_handler)

        # Compute verify script absolute path relative to this file (project/src/script/verify_mvn.sh)
        script_path = args.test_runner_path
        setup_environment(script_path)

        # Resolve working directory to absolute path
        cwd = os.path.abspath(args.cwd)

        # Validate working directory exists
        if not os.path.exists(cwd):
            print(f"{Fore.RED}Error: Working directory does not exist: {cwd}{Style.RESET_ALL}")
            sys.exit(1)

        # Print ASCII logo and startup information
        logo = """
   _____ _____  _____ _________          __
  / ____|  __ \\|  __ \\__   __\\ \\        / /
 | (___ | |  | | |  | | | |   \\ \\  /\\  / /
  \\___ \\| |  | | |  | | | |    \\ \\/  \\/ /
  ____) | |__| | |__| | | |     \\  /\\  /
 |_____/|_____/|_____(_)|_|      \\/  \\/

「當全世界的工程師只會寫 Doc，全臺灣的工程師已經都在寫 Spec。」
"""
        await anyio.sleep(2)
        print(f"{Fore.CYAN + Style.BRIGHT}{logo}{Style.RESET_ALL}")
        print(f"{Fore.GREEN + Style.BRIGHT}{'=' * 80}")
        print(f"=== SDD Auto-Development System Starting ===")
        print(f"{'=' * 80}{Style.RESET_ALL}")
        print(f"Working Directory: {cwd}")
        print(f"{Fore.GREEN + Style.BRIGHT}{'=' * 80}{Style.RESET_ALL}\n")

        # Create test runner with absolute path to verify script and optional Maven path
        test_runner = ScriptTestRunner(cwd=cwd, command_runner=run_verify_command, script_path=script_path)
        
        # Initialize AI provider using shared utility
        api_caller, model_key = initialize_ai_provider(
            ai_provider=args.ai_provider,
            model_key=args.model_key, 
            reasoning_effort=args.reasoning_effort
        )
        
        # Default to Claude Code SDK if no provider specified
        if api_caller is None:
            from ai_providers import get_default_ai_provider
            api_caller, model_key = get_default_ai_provider()

        # Run the SDD auto-development process  
        await run(
            api_caller=api_caller,
            test_runner=test_runner,
            cwd=cwd,
            main_dev_prompt_path=args.main_dev_prompt_path,
            system_prompt_path=args.system_prompt_path,
            model_key=model_key,
        )

        print(f"\n{Fore.GREEN + Style.BRIGHT}✅ SDD Auto-Development System completed successfully!{Style.RESET_ALL}")

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠️ Process interrupted by user{Style.RESET_ALL}")
        sys.exit(1)

    except Exception as e:
        print(f"\n{Fore.RED}❌ Error: {str(e)}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
