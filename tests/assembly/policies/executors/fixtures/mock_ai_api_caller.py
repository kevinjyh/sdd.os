"""
Mock AI API Caller for testing PromptEngineeringExecutor
"""

from typing import AsyncIterator
from assembly.core import Message
from ai_apis.protocols import AIApiCaller, AIModelKey


class MockModelKey:
    """Mock model key for testing"""
    def __init__(self, value: str = "mock-model"):
        self._value = value
    
    @property
    def value(self) -> str:
        return self._value


class MockAIApiCaller(AIApiCaller):
    """Mock AI API Caller that returns predefined responses"""
    
    def __init__(self, response: str = "Mock AI generated response"):
        super().__init__("mock-ai")
        self.response = response
        self.calls = []  # Track calls for testing
    
    async def call(self, prompt: str, system_prompt: str, cwd: str, model_key: AIModelKey) -> AsyncIterator[Message]:
        """Mock AI API call that yields a predefined response"""
        # Track the call for testing
        call_info = {
            'prompt': prompt,
            'system_prompt': system_prompt,
            'cwd': cwd,
            'model_key': model_key.value if model_key else None
        }
        self.calls.append(call_info)
        
        # Yield mock response
        yield Message(self.response)
    
    def get_calls(self):
        """Get all calls made to this mock"""
        return self.calls
    
    def clear_calls(self):
        """Clear call history"""
        self.calls = []
