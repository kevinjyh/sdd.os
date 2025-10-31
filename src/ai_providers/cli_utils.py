"""
AI Provider CLI Utilities

Common utilities for handling AI provider configuration in CLI applications.
"""

import argparse
import logging
from typing import Optional, Tuple

from ai_apis.protocols import AIApiCaller, AIModelKey
from ai_providers.claude_code.api import ClaudeCodeClient
from ai_providers.claude_code.model_name import ClaudeModel
from ai_providers.gemini_code.api import GeminiApiCaller, GeminiModel
from ai_providers.codex_cli.api import CodexCliClient
from ai_providers.codex_cli.model_name import CodexModel, CodexReasoningEffort

logger = logging.getLogger(__name__)


def add_ai_provider_arguments(parser: argparse.ArgumentParser) -> None:
    """
    Add AI provider related arguments to an argparse parser.
    
    Args:
        parser: The argparse ArgumentParser to add arguments to
    """
    parser.add_argument(
        "--ai-provider",
        dest="ai_provider",
        choices=["Claude Code SDK", "Google Gemini", "Codex CLI"],
        help="The AI provider to use for SDD (default: Claude Code SDK)"
    )
    parser.add_argument(
        "--model-key",
        dest="model_key",
        type=str,
        help="The model name to use. Must be supported by the specified AI provider"
    )
    parser.add_argument(
        "--reasoning-effort",
        dest="reasoning_effort",
        type=str,
        choices=["low", "medium", "high"],
        default="medium",
        help="Reasoning effort level for Codex CLI (only applicable when using Codex CLI provider)"
    )


def initialize_ai_provider(
    ai_provider: Optional[str], 
    model_key: Optional[str] = None,
    reasoning_effort: Optional[str] = "medium"
) -> Tuple[Optional[AIApiCaller], Optional[AIModelKey]]:
    """
    Initialize AI API caller and model key based on provider configuration.
    
    Args:
        ai_provider: AI provider name ("Claude Code SDK", "Google Gemini", "Codex CLI")
        model_key: Model name to use with the provider
        reasoning_effort: Reasoning effort for Codex CLI ("low", "medium", "high")
        
    Returns:
        Tuple of (ai_api_caller, ai_model_key). Both can be None if no provider specified.
    """
    if not ai_provider:
        return None, None
        
    logger.info(f"Initializing AI provider: {ai_provider}")
    
    if ai_provider == "Claude Code SDK":
        ai_api_caller = ClaudeCodeClient()
        ai_model_key = ClaudeModel.from_string(model_key) if model_key else ClaudeModel.CLAUDE_SONNET_4_5
        
    elif ai_provider == "Google Gemini":
        ai_api_caller = GeminiApiCaller()
        ai_model_key = GeminiModel[model_key.upper()] if model_key else GeminiModel.GEMINI_2_5_FLASH
        
    elif ai_provider == "Codex CLI":
        reasoning_effort_enum = CodexReasoningEffort.from_string(reasoning_effort)
        ai_api_caller = CodexCliClient(reasoning_effort=reasoning_effort_enum)
        ai_model_key = CodexModel.from_string(model_key) if model_key else CodexModel.GPT_5_CODEX
        logger.info(f"Codex CLI configured with reasoning effort: {reasoning_effort}")
        
    else:
        logger.warning(f"Unknown AI provider: {ai_provider}, falling back to Claude Code SDK")
        ai_api_caller = ClaudeCodeClient()
        ai_model_key = ClaudeModel.CLAUDE_SONNET_4_5
    
    if model_key:
        logger.info(f"Using model: {model_key}")
        
    return ai_api_caller, ai_model_key


def get_default_ai_provider() -> Tuple[AIApiCaller, AIModelKey]:
    """
    Get default AI provider (Claude Code SDK with default model).
    
    Returns:
        Tuple of (ai_api_caller, ai_model_key)
    """
    return ClaudeCodeClient(), ClaudeModel.CLAUDE_SONNET_4_5
