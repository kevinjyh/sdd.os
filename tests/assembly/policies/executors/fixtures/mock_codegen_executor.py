"""
Mock CodeGen Executor for testing

This executor simulates a CodeGen executor that directly generates code.
It creates a marker file to track execution.
"""

import os
import tempfile
from typing import AsyncGenerator

from assembly.core import AssemblerMessage, task_start, task_end, Instruction


def get_marker_file(marker_id: str) -> str:
    """Get marker file path for the given marker_id"""
    return os.path.join(tempfile.gettempdir(), f"mock_codegen_executor_{marker_id}.marker")


async def execute(instruction: Instruction, marker_id: str = "1", **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    """
    Execute mock CodeGen
    
    Args:
        instruction: The instruction to execute
        marker_id: ID to distinguish between different instances (default: "1")
        **kwargs: Additional arguments
    """
    marker_file = get_marker_file(marker_id)
    
    yield task_start(f"Mock CodeGen Executor {marker_id}: Starting")
    
    # Create marker file to track execution
    with open(marker_file, "w") as f:
        f.write(f"Executed CodeGen Executor {marker_id}\n")
        f.write(f"Instruction: {instruction.instruction_text}\n")
        f.write(f"Marker ID: {marker_id}\n")
    
    yield task_end(f"Mock CodeGen Executor {marker_id}: Completed", marker_file=marker_file)


