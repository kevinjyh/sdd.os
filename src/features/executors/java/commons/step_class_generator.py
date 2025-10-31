"""
Step Class Generator Executor

This executor generates empty Java step class files with only package declaration and class name.
It uses the to_template_and_class utility to determine the appropriate class name and package structure.
"""

import os
import logging
from typing import AsyncGenerator
from pathlib import Path

from assembly.core import AssemblerMessage, task_start, task_end, message
from features.executors.commons.codegen.utils import to_template_and_class

logger = logging.getLogger(__name__)


async def execute(
    instruction, 
    context,
    *, 
    output_dir: str,
    step_type: str,
    app_pkg_path: str,
    stepdef_pkg_path: str,
    subpkg: str,
    **kwargs
) -> AsyncGenerator[AssemblerMessage, None]:
    """
    Generate an empty Java step class file.
    
    Args:
        instruction: The instruction containing the step pattern
        output_dir: Target directory for the generated Java file
        step_type: Type of step (e.g., 'API', 'ENTITY') for template generation
        app_pkg_path: Application package path
        stepdef_pkg_path: Step definition package path (default: 'stepdefs')  
        subpkg: Target subpackage name
    Yields:
        AssemblerMessage: Progress messages
    """
    yield task_start("Step Class Generator: Generating empty step class")
    
    try:
        # Extract step pattern from instruction text
        step_statement = instruction.instruction_text.strip()
        
        # Generate template and class info using the utility
        _, class_name = to_template_and_class(step_type, step_statement)
        
        # Create package name based on executor kwargs
        package_name = f"{app_pkg_path}.{stepdef_pkg_path}.{subpkg}"
        
        yield message(f"Generated class name: {class_name}")
        yield message(f"Package: {package_name}")
        
        # Create package directory structure
        package_path = package_name.replace('.', '/')
        full_output_dir = Path(output_dir) / package_path
        full_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate Java file content (empty class)
        java_content = f"""package {package_name};

public class {class_name} {{
    // TODO: Add step implementation
}}
"""
        
        # Write the Java file
        java_file_path = full_output_dir / f"{class_name}.java"
        with open(java_file_path, 'w', encoding='utf-8') as f:
            f.write(java_content)
        
        yield message(f"Generated empty step class: {java_file_path}")
        
        # Store generated file info in execution context for subsequent executors
        # Use absolute path for file path
        absolute_file_path = java_file_path.resolve()
        context.set_variable("generated_step_class_file_path", str(absolute_file_path))
        context.set_variable("generated_step_class_name", class_name)
        context.set_variable("generated_package_name", package_name)
        
        yield task_end(f"Step Class Generator: Successfully generated {class_name}.java")
        
    except Exception as e:
        error_msg = f"Failed to generate step class: {e}"
        logger.error(error_msg)
        yield message(f"Error: {error_msg}")
        raise
