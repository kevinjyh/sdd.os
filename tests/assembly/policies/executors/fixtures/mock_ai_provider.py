"""
Mock AI Provider for testing

This mock AI provider simulates interactions with an AI service.
It tracks all calls made to it for verification in tests.
"""


class MockAIProvider:
    """Mock AI provider that tracks generation calls"""
    
    def __init__(self):
        self.calls = []
    
    async def generate(self, prompt: str, context: dict) -> str:
        """
        Mock generate method that tracks calls
        
        Args:
            prompt: The prompt to send to AI
            context: Context information
            
        Returns:
            Mock generated response
        """
        call_info = {
            'prompt': prompt,
            'context': context
        }
        self.calls.append(call_info)
        
        # Return a mock response
        return f"Mock AI Response: Generated code based on prompt length {len(prompt)}"
    
    def get_calls(self):
        """Get all calls made to this provider"""
        return self.calls
    
    def clear_calls(self):
        """Clear all tracked calls"""
        self.calls = []
    
    def call_count(self):
        """Get the number of calls made"""
        return len(self.calls)


