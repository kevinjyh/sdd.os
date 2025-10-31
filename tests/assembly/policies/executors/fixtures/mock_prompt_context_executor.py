"""
Mock Prompt and Context Engineering Executor for testing

This executor simulates the prompt_and_context_engineering executor that interacts with AI providers.
It tracks:
- Prompt loading
- Context loading  
- AI provider calls
"""

import os
import tempfile
from typing import AsyncGenerator, Optional

from assembly.core import AssemblerMessage, task_start, task_end, Instruction

# Marker file to track executor execution
marker_file = os.path.join(tempfile.gettempdir(), "mock_prompt_context_executor.marker")
prompt_calls = []  # Track all prompt calls made


async def execute(
    instruction: Instruction,
    prompt_path: Optional[str] = None,
    context_api_specs_dir: Optional[str] = None,
    context_entity_specs_dir: Optional[str] = None,
    ai_provider: Optional[object] = None,
    execution_id: str = "1",
    **kwargs
) -> AsyncGenerator[AssemblerMessage, None]:
    """
    Execute mock prompt and context engineering
    
    Args:
        instruction: The instruction to execute
        prompt_path: Path to prompt file (for testing)
        context_api_specs_dir: Directory containing API specs
        context_entity_specs_dir: Directory containing entity specs
        ai_provider: Mock AI provider (for testing)
        execution_id: ID to distinguish between different executions
        **kwargs: Additional arguments
    """
    yield task_start(f"Mock Prompt & Context Engineering {execution_id}: Loading prompt")
    
    # Simulate loading prompt
    prompt_content = "Mock prompt content"
    if prompt_path and os.path.exists(prompt_path):
        with open(prompt_path, "r") as f:
            prompt_content = f.read()
    
    yield task_end(f"Mock Prompt & Context Engineering {execution_id}: Prompt loaded")
    
    # Simulate loading context
    yield task_start(f"Mock Prompt & Context Engineering {execution_id}: Loading context")
    
    context_info = {}
    if context_api_specs_dir:
        context_info['api_specs_dir'] = context_api_specs_dir
    if context_entity_specs_dir:
        context_info['entity_specs_dir'] = context_entity_specs_dir
    
    yield task_end(f"Mock Prompt & Context Engineering {execution_id}: Context loaded")
    
    # Simulate AI provider call
    yield task_start(f"Mock Prompt & Context Engineering {execution_id}: Calling AI provider")
    
    if ai_provider and hasattr(ai_provider, 'generate'):
        # Call mock AI provider
        response = await ai_provider.generate(prompt_content, context_info)
    else:
        response = "Mock AI generated code"
    
    # Track the prompt call
    prompt_call_info = {
        'execution_id': execution_id,
        'prompt_path': prompt_path,
        'prompt_content': prompt_content,
        'context_info': context_info,
        'response': response,
        'instruction': instruction.instruction_text
    }
    prompt_calls.append(prompt_call_info)
    
    # Write marker file
    marker_file_with_id = marker_file.replace('.marker', f'_{execution_id}.marker')
    with open(marker_file_with_id, "w") as f:
        f.write(f"Executed Prompt & Context Engineering {execution_id}\n")
        f.write(f"Instruction: {instruction.instruction_text}\n")
        f.write(f"Prompt Path: {prompt_path}\n")
        f.write(f"Context API Specs: {context_api_specs_dir}\n")
        f.write(f"Context Entity Specs: {context_entity_specs_dir}\n")
        f.write(f"AI Provider Called: {ai_provider is not None}\n")
        f.write(f"Response: {response}\n")
    
    yield task_end(f"Mock Prompt & Context Engineering {execution_id}: AI generation completed", 
                   marker_file=marker_file_with_id,
                   response=response)


def get_prompt_calls():
    """Get all prompt calls made during testing"""
    return prompt_calls


def clear_prompt_calls():
    """Clear all tracked prompt calls"""
    global prompt_calls
    prompt_calls = []


