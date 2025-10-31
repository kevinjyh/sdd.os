import anyio
import argparse
import logging
import os
import yaml
from typing import List, Optional

from colorama import Fore, Style

from ai_providers import add_ai_provider_arguments, initialize_ai_provider

from assembly.core import InstructionDef, InstructionFilter
from assembly.policies.assembler.executor_container import ExecutorContainerAssembler
from assembly.policies.assembler.printer.print_chain import AssemblerMessagePrinterFilter
from assembly.policies.assembler.printer.print_spec_and_code_after_task_done import PrintSpecAndCodeAfterTaskDone
from assembly.policies.filter.rule_based_filter import RuleBasedInstructionFilter
from assembly.policies.isa.pattern_matching_based import PatternMatchingBasedInstructionArchitecture
from assembly.policies.rule.plugin_rule import PluginInstructionRule
from assembly.policies.scheduler.isa_driven import NaiveIsaDrivenSddScheduler
from assembly.runner import AssemblyContext, AssemblyRunner

from .spec_reader import GherkinSpecReader


class CompactNameFormatter(logging.Formatter):
    """Custom formatter that abbreviates logger names for more compact output"""

    def format(self, record):
        # Create abbreviated logger name
        original_name = record.name
        if '.' in original_name:
            parts = original_name.split('.')
            # Keep the last part full, abbreviate others to first letter
            abbreviated_parts = [part[0] if i < len(parts) - 1 else part
                               for i, part in enumerate(parts)]
            record.name = '.'.join(abbreviated_parts)

        # Format the record with abbreviated name
        formatted = super().format(record)

        # Restore original name to avoid side effects
        record.name = original_name

        return formatted


async def _load_instruction_defs(isa_file: str) -> List[InstructionDef]:
    logger = logging.getLogger(__name__)

    if not os.path.exists(isa_file):
        logger.error(f"ISA file not found: {isa_file}")
        raise FileNotFoundError(f"ISA file not found: {isa_file}")

    with open(isa_file, "r", encoding='utf-8') as f:
        content = f.read()
        instruction_defs = yaml.safe_load(content) or {}

    instructions_list = instruction_defs.get("instructions", [])
    logger.info(f"Found {len(instructions_list)} instruction definitions in ISA file")

    result = []
    for i, definition in enumerate(instructions_list, 1):
        # 將 name 映射到 kind
        kind = definition.get("name", "")
        format_str = definition.get("format", "")
        # 創建 executor_def 並設置 plugin_python_path
        executor_def = definition.get("executor", {})
        step_type = definition.get("step_type")
        subpackage = definition.get("subpackage")

        logger.debug(f"  {i}. {kind}: {format_str}")
        logger.debug(f"     Executor: {executor_def.get('plugin_python_path', 'N/A')}")

        instruction_def = InstructionDef(
            kind=kind,
            format=format_str,
            executor_def=executor_def,
            step_type=step_type,
            subpackage=subpackage
        )
        result.append(instruction_def)

    logger.info(f"Successfully loaded {len(result)} instruction definitions")
    return result


async def _load_instruction_filter(isa_file: str) -> Optional[InstructionFilter]:
    """Load instruction filter from ISA file policies section"""
    logger = logging.getLogger(__name__)

    if not os.path.exists(isa_file):
        return None

    with open(isa_file, "r", encoding='utf-8') as f:
        content = f.read()
        isa_config = yaml.safe_load(content) or {}

    policies = isa_config.get("policies", {})
    filter_config = policies.get("filter", {})
    rules_config = filter_config.get("rules", [])

    if not rules_config:
        logger.info("No filter rules found in ISA file")
        return None

    logger.info(f"Found {len(rules_config)} filter rule(s) in ISA file")

    # Build rules from configuration
    rules = []
    for rule_config in rules_config:
        rule_name = rule_config.get("name", "Unnamed rule")
        rule_type = rule_config.get("type")
        rule_params = rule_config.get("rule", {})

        if rule_type == "plugin":
            plugin_path = rule_params.get("plugin_python_path")
            if not plugin_path:
                logger.warning(f"Rule '{rule_name}': missing plugin_python_path, skipping")
                continue

            # Extract other parameters (excluding plugin_python_path)
            plugin_kwargs = {k: v for k, v in rule_params.items() if k != "plugin_python_path"}

            logger.info(f"Loading plugin rule: {rule_name} ({plugin_path})")
            try:
                rule = PluginInstructionRule(plugin_python_path=plugin_path, **plugin_kwargs)
                rules.append(rule)
            except Exception as e:
                logger.error(f"Failed to load plugin rule '{rule_name}': {e}")
                raise
        else:
            logger.warning(f"Rule '{rule_name}': unsupported type '{rule_type}', skipping")

    if not rules:
        logger.info("No valid rules created from filter configuration")
        return None

    # Create filter with all rules
    instruction_filter = RuleBasedInstructionFilter(rules)
    logger.info(f"Created instruction filter with {len(rules)} rule(s)")
    return instruction_filter

async def run_automation(
    feature_path: str,
    isa_file: str,
    ai_provider: Optional[str] = None,
    model_key: Optional[str] = None,
    reasoning_effort: Optional[str] = "medium",
    **executor_kwargs: dict
) -> None:
    """Run SDD automation on feature file(s)

    Args:
        feature_path: Path to a directory containing feature files OR a single feature file
        isa_file: Path to the ISA definition file
        ai_provider: AI provider to use ("Claude Code SDK", "Google Gemini", "Codex CLI")
        model_key: Model name to use with the AI provider
        reasoning_effort: Reasoning effort for Codex CLI ("low", "medium", "high")
        executor_kwargs: Additional kwargs to pass to the executor's implementation
    """
    logger = logging.getLogger(__name__)

    logger.info(f"Starting Gherkin Runner automation")
    logger.info(f"Feature path: {feature_path}")
    logger.info(f"ISA file: {isa_file}")
    if ai_provider:
        logger.info(f"AI Provider: {ai_provider}")
        if model_key:
            logger.info(f"Model Key: {model_key}")

    if feature_path is None:
        logger.error("Feature path is required")
        return
    if not os.path.exists(feature_path):
        logger.error(f"Feature path '{feature_path}' does not exist")
        return

    # Determine if feature_path is a directory or a single file
    if os.path.isfile(feature_path):
        # Single feature file mode
        if not feature_path.endswith('.feature'):
            logger.error(f"File '{feature_path}' is not a .feature file")
            return
        directory_path = os.path.dirname(feature_path)
        feature_files = [os.path.basename(feature_path)]
        logger.info(f"Single file mode: {feature_path}")
    elif os.path.isdir(feature_path):
        # Directory mode - process all .feature files
        directory_path = feature_path
        feature_files = [f for f in os.listdir(directory_path) if f.endswith('.feature')]
        logger.info(f"Directory mode: found {len(feature_files)} feature file(s)")
    else:
        logger.error(f"Feature path '{feature_path}' is neither a file nor a directory")
        return

    if not feature_files:
        logger.warning(f"No feature files found at '{feature_path}'")
        return

    # Log executor kwargs
    if executor_kwargs:
        logger.info(f"-> Executor parameters ({len(executor_kwargs)} items):")
        for key, value in executor_kwargs.items():
            logger.info(f"   {key}: {value}")
    else:
        logger.info("No executor parameters provided")

    logger.info(f"Loading instruction definitions...")
    instruction_defs = await _load_instruction_defs(isa_file)

    logger.info(f"Loading instruction filter...")
    instruction_filter = await _load_instruction_filter(isa_file)

    logger.info(f"Initializing assembly components...")
    isa = PatternMatchingBasedInstructionArchitecture(instruction_defs=instruction_defs)
    assembler = ExecutorContainerAssembler()
    scheduler = NaiveIsaDrivenSddScheduler(isa_file, isa, instruction_filter=instruction_filter)
    spec_reader = GherkinSpecReader()
    printer = AssemblerMessagePrinterFilter([PrintSpecAndCodeAfterTaskDone()])

    # Initialize AI API Caller if AI provider is specified
    ai_api_caller, ai_model_key = initialize_ai_provider(ai_provider, model_key, reasoning_effort)

    runner = AssemblyRunner(spec_reader, scheduler, assembler, printer)

    try:
        context = AssemblyContext(executor_kwargs=executor_kwargs, ai_api_caller=ai_api_caller, ai_model_key=ai_model_key)
        await runner.run(directory_path, feature_files, context)
        logger.info(f"Automation completed successfully!")
    except Exception as e:
        logger.error(f"Automation failed: {str(e)}")
        logger.exception("Full error details:")
        raise

async def main():
    logo = """
   _____ _____  _____ _________          __
  / ____|  __ \\|  __ \\__   __\\ \\        / /
 | (___ | |  | | |  | | | |   \\ \\  /\\  / /
  \\___ \\| |  | | |  | | | |    \\ \\/  \\/ /
  ____) | |__| | |__| | | |     \\  /\\  /
 |_____/|_____/|_____(_)|_|      \\/  \\/

「當全世界的工程師只會寫 Doc，全臺灣的工程師已經都在寫 Spec。」
"""
    print(f"{Fore.CYAN + Style.BRIGHT}{logo}{Style.RESET_ALL}")
    await anyio.sleep(2)

    parser = argparse.ArgumentParser(description="Execute SDD development - Gherkin Runner")
    parser.add_argument("-d", dest="directory_path", help="(Deprecated: use --feature) Execute all Feature Files in a specific directory")
    parser.add_argument("--feature", dest="feature_path", help="Path to a directory containing feature files OR a single .feature file")
    parser.add_argument("--isa", default="GWT-ISA.yml", help="ISA definition file path (default: GWT-ISA.yml)")
    parser.add_argument("--executor-kwargs", nargs="*", help="Additional kwargs to pass to the executor's implementation")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       help="Set logging level (default: INFO)")

    # Add AI Provider arguments using shared utility
    add_ai_provider_arguments(parser)

    args = parser.parse_args()

    # Setup logging configuration for root logger with custom formatter
    # This ensures all module loggers inherit the same configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, args.log_level.upper()))

    # Create console handler with custom formatter
    console_handler = logging.StreamHandler()
    formatter = CompactNameFormatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)

    # Clear any existing handlers and add our custom one
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    executor_kwargs = {}
    if args.executor_kwargs:
        for arg in args.executor_kwargs:
            if '=' in arg:
                key, value = arg.split('=', 1)
                executor_kwargs[key] = value
            else:
                # If no '=' found, treat as boolean flag
                executor_kwargs[arg] = True

    # Support both --feature (new) and -d (deprecated) for backwards compatibility
    feature_path = args.feature_path or args.directory_path
    if not feature_path:
        parser.error("Either --feature or -d must be specified")

    await run_automation(
        feature_path=feature_path,
        isa_file=args.isa,
        ai_provider=args.ai_provider,
        model_key=args.model_key,
        reasoning_effort=args.reasoning_effort,
        **executor_kwargs
    )

if __name__ == '__main__':
    anyio.run(main)