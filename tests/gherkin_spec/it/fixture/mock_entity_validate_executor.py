

import os
import tempfile
from typing import AsyncGenerator

from assembly.core import AssemblerMessage
from assembly.core import Instruction

marker_file = os.path.join(tempfile.gettempdir(), "mock_entity_validate_executor_executed.marker")

async def execute(instruction: Instruction, arg2: str = None, **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    # Create a marker file to indicate this executor was dynamically loaded and executed
    with open(marker_file, "w",encoding='utf-8') as f:
        f.write(f"Executed at instruction: {instruction}, with the arguments: {arg2}")
    print(f"mock_entity_validate_executor executed, marker created at: {marker_file}")

    # Yield a message to make this function an actual async generator
    yield AssemblerMessage(AssemblerMessage.MessageType.MESSAGE, f"Mock entity validation executed for: {instruction.text}")