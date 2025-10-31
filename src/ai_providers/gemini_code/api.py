"""
Gemini API Client Implementation
"""
import logging
import os
from enum import Enum
from typing import AsyncIterator
from colorama import Fore, Style
from dotenv import load_dotenv
import google.generativeai as genai
from ai_apis.protocols import AIApiCaller, AIModelKey
from assembly.core import Message

logger = logging.getLogger(__name__)
load_dotenv()

class GeminiModel(Enum):
    """Enum for Gemini model keys"""
    GEMINI_PRO = "models/gemini-2.5-pro"
    GEMINI_2_5_FLASH = "models/gemini-2.5-flash"

    @property
    def value(self) -> str:
        return self._value_


class GeminiApiCaller(AIApiCaller):
    """
    A client for interacting with the Gemini API.
    """
    NAME = "Google Gemini"

    def __init__(self):
        super().__init__(self.NAME)
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set.")
        genai.configure(api_key=self.api_key)

    async def call(self, prompt: str, system_prompt: str, cwd: str, model_key: AIModelKey) -> AsyncIterator[Message]:
        """
        Calls the Gemini API with the given prompt and streams the response.
        """
        if not isinstance(model_key, GeminiModel):
            raise TypeError(
                f"GeminiApiCaller only accepts GeminiModel, got {type(model_key).__name__}"
            )

        logger.info(f"Using model: {model_key.value}")
        logger.debug("prompt=%s", repr(prompt))
        if system_prompt:
            logger.debug("sys_prompt=%s", repr(system_prompt))

        model = genai.GenerativeModel(model_name=model_key.value, system_instruction=system_prompt)

        try:
            response = await model.generate_content_async(prompt, stream=True)

            async for chunk in response:
                if chunk.parts: # Check if there are any parts in the chunk
                    if chunk.text:
                        yield Message(chunk.text)
                    else:
                        # If parts exist but text is empty, it might be a non-text part
                        # or an issue with the chunk itself. Log for debugging.
                        logger.debug(f"Gemini API chunk has parts but no text: {chunk}")
                elif chunk.safety_ratings:
                    # Response was blocked by safety filters
                    logger.warning(f"{Fore.YELLOW}Gemini API response blocked by safety filters: {chunk.safety_ratings}{Style.RESET_ALL}")
                    yield Message(f"WARNING: Gemini API response blocked by safety filters: {chunk.safety_ratings}")
                else:
                    # No parts and no safety ratings, unexpected empty response
                    logger.warning(f"{Fore.YELLOW}Gemini API returned an empty chunk with no safety ratings.{Style.RESET_ALL}")
                    yield Message("WARNING: Gemini API returned an empty chunk.")

        except Exception as e:
            logger.error(f"{Fore.RED}An error occurred while calling the Gemini API: {e}{Style.RESET_ALL}")
            # Re-raise the exception to stop the SDD process if a critical API error occurs
            raise e