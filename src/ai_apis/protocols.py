"""
AI API Protocols

This module defines abstract protocols for AI API interactions.
"""
from abc import ABC
from typing import Optional, Protocol, AsyncIterator, TYPE_CHECKING

if TYPE_CHECKING:
    from assembly.core import Message


class AIModelKey(Protocol):
    """Protocol for AI model definitions"""
    @property
    def value(self) -> str:
        """The model's string value"""
        ...


class AIApiCaller(ABC):

    def __init__(self, name: str):
        self.name = name

    """Protocol for AI API callers

    This protocol defines the interface that AI API implementations should follow.
    """
    async def call(self, prompt: str, system_prompt: str, cwd: str, model_key: AIModelKey) -> AsyncIterator["Message"]:
        """Call the AI API with the given parameters

        Args:
            prompt: The main prompt to send to the AI
            system_prompt: Optional system prompt to guide AI behavior
            cwd: Current working directory for the AI's operation
            model_key: The AI model to use

        Returns:
            Optional result string from the AI API
        """
        ...
