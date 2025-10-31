import logging
import re
from typing import List, Optional

from ...core import Instruction, InstructionArchitecture, InstructionDef, Step

logger = logging.getLogger(__name__)

class PatternMatchingBasedInstructionArchitecture(InstructionArchitecture):
    def __init__(self, instruction_defs: List[InstructionDef]):
        self.instruction_defs = instruction_defs

    def fill(self, step: Step) -> Optional[Instruction]:
        for instruction_def in self.instruction_defs:
            if re.match(instruction_def.format, step.instruction_text, flags=re.IGNORECASE):
                logger.info(f"Matched text: {step.instruction_text} with instruction kind: {instruction_def.kind}")
                return Instruction(text=step.text, instruction_text=step.instruction_text, instruction_def=instruction_def, executor_def=instruction_def.executor_def)
        return None