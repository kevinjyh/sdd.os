import logging
from colorama import Fore, Style

from ai_apis.protocols import AIApiCaller, AIModelKey
from ai_providers.claude_code.model_name import ClaudeModel
from sdd.test_runner import TestRunner


logger = logging.getLogger(__name__)


import re
import os
from pathlib import Path

def _apply_ai_code_changes(ai_response_message: str, cwd: str):
    logger.info(f"{Fore.YELLOW}Applying AI code changes...{Style.RESET_ALL}")
    
    all_code_blocks = re.findall(r"```(.*?)\n(.*?)\n```", ai_response_message, re.DOTALL)

    if not all_code_blocks:
        logger.warning(f"{Fore.YELLOW}No code blocks found in AI response to apply.{Style.RESET_ALL}\nAI Response (first 500 chars): {ai_response_message[:500]}{Style.RESET_ALL}")
        return

    for lang_spec, code_content_raw in all_code_blocks:
        file_path_relative = None
        code_content = code_content_raw # Initialize with raw content

        # Find the first non-empty line that might contain the file path comment
        first_code_line = None
        lines = code_content_raw.split('\n')
        for line in lines:
            if line.strip():
                first_code_line = line.strip()
                break
        
        if first_code_line:
            logger.debug(f"Found first_code_line: '{first_code_line}'") # ADDED LOGGING
            file_path_match_jinja = re.match(r"{#\s*(.*?)\s*#}", first_code_line)
            file_path_match_python = re.match(r"#\s*(.*?)\s*", first_code_line)

            if file_path_match_jinja:
                file_path_relative = file_path_match_jinja.group(1).strip()
                logger.debug(f"Matched Jinja path: '{file_path_relative}'") # ADDED LOGGING
                # Remove the comment line from the code content
                code_content = "\n".join(lines[1:]) # Remove the first line
            elif file_path_match_python:
                file_path_relative = file_path_match_python.group(1).strip()
                logger.debug(f"Matched Python path: '{file_path_relative}'") # ADDED LOGGING
                # Remove the comment line from the code content
                code_content = "\n".join(lines[1:]) # Remove the first line
            else:
                logger.debug(f"No file path comment matched in '{first_code_line}'") # ADDED LOGGING
        else:
            logger.debug("No first_code_line found in code block.") # ADDED LOGGING
        
        logger.debug(f"Final file_path_relative before check: '{file_path_relative}'") # ADDED LOGGING
        if file_path_relative and file_path_relative.startswith("src/"): # Ensure it's a project file
            full_file_path = Path(cwd) / file_path_relative
            try:
                full_file_path.parent.mkdir(parents=True, exist_ok=True)
                with open(full_file_path, 'w', encoding='utf-8') as f:
                    f.write(code_content.strip())
                logger.info(f"{Fore.GREEN}Successfully updated: {full_file_path.relative_to(cwd)}{Style.RESET_ALL}")
            except Exception as e:
                logger.error(f"{Fore.RED}Error applying AI change to {full_file_path.relative_to(cwd)}: {e}{Style.RESET_ALL}")
        else:
            logger.warning(f"{Fore.YELLOW}Skipping code block with unrecognized file path: '{file_path_relative}'{Style.RESET_ALL}")

async def run(api_caller: AIApiCaller, test_runner: TestRunner,
              main_dev_prompt_path: str,
              system_prompt_path: str,
              cwd: str,
              model_key: AIModelKey,
              max_implementation_attempts: int = 20) -> None:
    """Run full SDD self-review + auto-development process with current working directory

    Args:
        api_caller: The API caller to use
        main_dev_prompt_path: The path to the main dev prompt file (used in SDD workflow)
        system_prompt_path: The path to the system prompt file (used in SDD workflow)
        test_runner: The test runner to run the test that verifies the AI's implementation
        cwd: Current working directory for the project
        max_implementation_attempts: The maximum number of implementation attempts until all testcases pass
        model_key: The model key to use for the API call (default: Claude SONNET 4)
    """

    logger.info(
        f"{Fore.GREEN}Starting SDD self-review + auto-development process with current working directory{Style.RESET_ALL}")

    # Step 7: Implement functionality
    logger.info(f"\n{Fore.CYAN + Style.BRIGHT}--- Auto-Development Begin ---{Style.RESET_ALL}")

    max_implementation_attempts = max_implementation_attempts
    implementation_attempts_count = 0
    previous_result = None

    while True:
        # Log verification attempt
        logger.info(
            f"\n{Fore.CYAN}--- Running verification command... (attempt {implementation_attempts_count}/{max_implementation_attempts}) ---{Style.RESET_ALL}")

        report = await test_runner.run_tests()
        is_passed = report.all_passed
        message = report.raw_report_message

        # Log verification result
        logger.debug(f"Test report: \n{report}")
        logger.info(f"verification_result={is_passed} message_length={len(message) if message else 0}")

        if is_passed:
            logger.info("✅ All Test Passed")
            break

        if implementation_attempts_count >= max_implementation_attempts:
            logger.info(
                f"⚠️ Reaching maximum implementation attempts ({max_implementation_attempts})，but tests still failed. Breaking the step.")
            break

        implementation_attempts_count += 1

        logger.info(
            f"\n{Fore.CYAN}--- Do Implementing... (attempt {implementation_attempts_count}/{max_implementation_attempts}) ---{Style.RESET_ALL}")

        # Read prompts from provided paths
        with open(main_dev_prompt_path, 'r', encoding='utf-8') as f:
            main_prompt = f.read()
        with open(system_prompt_path, 'r', encoding='utf-8') as f:
            system_prompt = f.read()

        logger.info(f"{Fore.MAGENTA}AI is implementing...{Style.RESET_ALL}")
        full_ai_response = ""
        async for message in api_caller.call(
            main_prompt,
            system_prompt=system_prompt,
            cwd=cwd,
            model_key=model_key
        ):
            logger.debug(f"{Fore.BLUE}AI Message: {str(message)}{Style.RESET_ALL}")
            full_ai_response += str(message)
        
        _apply_ai_code_changes(full_ai_response, cwd)

    # Log completion
    logger.info(
        f"\n{Fore.GREEN + Style.BRIGHT}{'=' * 80}\n✓ SDD auto-development completed\n{'=' * 80}{Style.RESET_ALL}")
