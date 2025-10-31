"""
Codex API model version constants.

This module centralizes all Codex model version strings used across the application.
"""
from enum import Enum


class CodexModel(Enum):
    """OpenAI Codex models available via Codex CLI

    Based on Codex CLI documentation and config.toml defaults.
    """
    # Primary Codex model
    GPT_5_CODEX = "gpt-5-codex"
    GPT_5 = "gpt-5"

    @property
    def value(self) -> str:
        """Return the model's string value (required by AIModelKey protocol)"""
        return self._value_

    @classmethod
    def validate_model(cls, model_str: str) -> bool:
        """Validate if is a valid Codex model name"""
        return model_str in {model.value for model in cls}

    @classmethod
    def from_string(cls, model_str: str) -> "CodexModel":
        """Create CodexModel from string"""
        for model in cls:
            if model.value == model_str:
                return model
        raise ValueError(
            f"invalid model name: {model_str}. "
            f"Valid models: {', '.join(m.value for m in cls)}"
        )


class CodexReasoningEffort(Enum):
    """Reasoning effort levels for Codex models

    Controls the depth of reasoning for models that support it (like o3, o3-mini).
    """
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def value(self) -> str:
        """Return the effort level's string value"""
        return self._value_

    @classmethod
    def from_string(cls, effort_str: str) -> "CodexReasoningEffort":
        """Create CodexReasoningEffort from string"""
        for effort in cls:
            if effort.value == effort_str:
                return effort
        raise ValueError(
            f"invalid reasoning effort: {effort_str}. "
            f"Valid values: {', '.join(e.value for e in cls)}"
        )

