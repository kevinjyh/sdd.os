"""
Prompt Engineering Executor

This executor loads prompt files and calls AI providers to handle the task.
It focuses on the core prompt engineering workflow without additional context loading.
"""

import os
import logging
from typing import AsyncGenerator

from assembly.core import InstructionExecutor, Instruction, AssemblerMessage, task_start, task_end, message
from assembly.runner_context import AssemblyContext
from ai_apis.protocols import AIApiCaller

logger = logging.getLogger(__name__)


class PromptEngineeringExecutor(InstructionExecutor):
    """
    Prompt Engineering instruction executor.
    
    This executor:
    1. Loads prompt file from `instruction.executor_def.prompt_path`
    2. Calls AI provider using AssemblyContext.ai_api_caller
    3. Yields AI responses as AssemblerMessages
    """
    
    async def execute(
        self, 
        instruction: Instruction, 
        *, 
        prompt_path: str, 
        context: AssemblyContext,
        system_prompt: str = "You are a helpful coding agent.",
        cwd: str = None,
        model_key = None,
        **kwargs
    ) -> AsyncGenerator[AssemblerMessage, None]:
        """
        Execute prompt engineering workflow.
        
        Args:
            instruction: The instruction to execute
            prompt_path: Path to prompt file (required)
            context: AssemblyContext containing ai_api_caller (required)  
            system_prompt: System prompt (optional, default: helpful coding agent)
            cwd: Working directory (optional, default: current dir)
            model_key: AI model key (optional, may cause warnings if missing)
            **kwargs: Additional parameters
            
        Yields:
            AssemblerMessage: Messages from the prompt engineering process
            
        Raises:
            ValueError: If ai_api_caller is missing
            FileNotFoundError: If prompt file doesn't exist
        """
        # Validate ai_api_caller
        if not context.ai_api_caller:
            raise ValueError("PromptEngineeringExecutor requires ai_api_caller in AssemblyContext")
        
        # Set default cwd if not provided
        if cwd is None:
            cwd = os.getcwd()
        
        if not model_key:
            logger.warning("No model_key specified, this might cause issues with AI API call")
        
        yield task_start("Prompt Engineering: Loading prompt file")
        
        # Load prompt file
        if not os.path.exists(prompt_path):
            raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
        
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                prompt_template = f.read().strip()
        except Exception as e:
            raise ValueError(f"Failed to read prompt file {prompt_path}: {e}")
        
        if not prompt_template:
            raise ValueError(f"Prompt file is empty: {prompt_path}")
        
        yield message(f"Loaded prompt template from: {prompt_path}")
        
        # Inject parameters into prompt template
        prompt_content = self._inject_parameters(prompt_template, instruction, context, cwd, **kwargs)
        yield message(f"Injected parameters into prompt template")
        yield message(f"Available variables: {list(context.execution_variables.keys())}")
        yield task_end("Prompt Engineering: Prompt file loaded")
        
        # Prepare AI API call parameters
        yield task_start("Prompt Engineering: Calling AI provider")
        
        try:
            # Call AI API - model_key must be provided
            if not model_key:
                raise ValueError("model_key is required for AI API call")
                
            async for ai_message in context.ai_api_caller.call(
                prompt=prompt_content,
                system_prompt=system_prompt,
                cwd=cwd,
                model_key=model_key
            ):
                # Convert AI Message to AssemblerMessage - handle different message types
                if hasattr(ai_message, 'message'):
                    yield message(f"AI Response: {ai_message.message}")
                elif hasattr(ai_message, 'content'):
                    yield message(f"AI Response: {ai_message.content}")
                else:
                    yield message(f"AI Response: {str(ai_message)}")
        
        except Exception as e:
            raise ValueError(f"AI API call failed: {e}")
        
        yield task_end("Prompt Engineering: AI generation completed")
    
    def _inject_parameters(self, prompt_template: str, instruction, context, cwd: str, **kwargs) -> str:
        """
        Inject parameters into prompt template using placeholders.
        
        Priority order: execution_variables > executor_def > executor_kwargs > base_params
        
        Args:
            prompt_template: The prompt template with placeholders
            instruction: The instruction object
            context: Assembly context containing execution variables from previous executors
            cwd: Working directory
            **kwargs: Additional parameters for injection
            
        Returns:
            Prompt content with parameters injected
        """
        # 1. Base parameters (lowest priority)
        injection_params = {
            'instruction_text': instruction.text.strip(),
            'cwd': cwd,
        }
        
        # 2. Add executor_kwargs from context (convert to snake_case)
        if context.executor_kwargs:
            for key, value in context.executor_kwargs.items():
                snake_key = self._to_snake_case(key)
                injection_params[snake_key] = str(value)
        
        # 3. Add executor_def from instruction (convert to snake_case, exclude 'type')
        if hasattr(instruction, 'executor_def') and instruction.executor_def:
            executor_def = instruction.executor_def
            for key, value in executor_def.items():
                if key != 'type':  # Exclude 'type' field
                    snake_key = self._to_snake_case(key)
                    injection_params[snake_key] = str(value)
        
        # 4. Add kwargs (convert to snake_case)
        for key, value in kwargs.items():
            snake_key = self._to_snake_case(key)
            injection_params[snake_key] = str(value)
        
        # 5. Add execution variables from context (highest priority, already in snake_case)
        for key, value in context.execution_variables.items():
            injection_params[key] = str(value)
        
        # Replace placeholders in template
        result = prompt_template
        for param, value in injection_params.items():
            # Support both {{param}} and {{PARAM}} formats for backward compatibility
            placeholder_snake = f"{{{{{param}}}}}"  # {{param}} format
            placeholder_upper = f"{{{{{param.upper()}}}}}"  # {{PARAM}} format
            result = result.replace(placeholder_snake, str(value))
            result = result.replace(placeholder_upper, str(value))
        
        return result
    
    def _to_snake_case(self, name: str) -> str:
        """
        Convert camelCase or PascalCase to snake_case.
        
        Args:
            name: The name to convert
            
        Returns:
            snake_case version of the name
        """
        import re
        # Insert underscore before uppercase letters that follow lowercase letters
        s1 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', name)
        # Convert to lowercase
        return s1.lower()
