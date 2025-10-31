# 建議在 model_name.py 加上模組說明
"""
Claude API model version constants.

This module centralizes all Claude model version strings used across the application.
"""
from enum import Enum


class ClaudeModel(Enum):
    CLAUDE_3_HAIKU = "claude-3-haiku-20240307"
    CLAUDE_3_5_HAIKU = "claude-3-5-haiku-20241022"
    CLAUDE_3_7_SONNET = "claude-3-7-sonnet-20250219"
    CLAUDE_SONNET_4 = "claude-sonnet-4-20250514"
    CLAUDE_OPUS_4 = "claude-opus-4-20250514"
    CLAUDE_OPUS_4_1 = "claude-opus-4-1-20250805"
    CLAUDE_SONNET_4_5 = "claude-sonnet-4-5-20250929"

    @classmethod
    def validate_model(cls, model_str: str) -> bool:
        """validate if is a valid Claude model name"""
        return model_str in {model.value for model in cls}

    @classmethod
    def from_string(cls, model_str: str) -> "ClaudeModel":
        """create ClaudeModel from string"""
        for model in cls:
            if model.value == model_str:
                return model
        raise ValueError(f"invalid model name: {model_str}")
