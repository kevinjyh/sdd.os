from typing import List, AsyncIterator, Optional
import logging

from ...core import Instruction, InstructionArchitecture, SchedulePlan, AssemblyScheduler, Spec, Step, InstructionFilter
from ...runner import BatchWiseSchedulePlan

class IsaDrivenAssemblyScheduler(AssemblyScheduler):
    """
    ISA-driven scheduler that uses instruction set architecture file to guide scheduling.
    This scheduler reads the ISA specification from a file and uses it to determine
    the execution order of steps.
    """
    def __init__(self, isa_file: str, isa: InstructionArchitecture, instruction_filter: Optional[InstructionFilter] = None):
        """
        Initialize the ISA-driven scheduler.

        Args:
            isa_file: Path to the instruction set architecture specification file
            isa: Instruction architecture to use for scheduling
            instruction_filter: Optional filter to apply to instructions
        """
        self.isa_file = isa_file
        self.isa = isa
        self.instruction_filter = instruction_filter

logger = logging.getLogger(__name__)

class NaiveIsaDrivenSddScheduler(IsaDrivenAssemblyScheduler):
    """
    Simple ISA-driven scheduler that doesn't consider dependencies
    """

    def __init__(self, isa_file: str, isa: InstructionArchitecture, instruction_filter: Optional[InstructionFilter] = None, batch_size: int=4):
        """
        Initialize the ISA-driven scheduler.

        Args:
            isa_file: Path to the instruction set architecture specification file
            isa: Instruction architecture to use for scheduling
            batch_size: Size of the batch to schedule
            instruction_filter: Optional filter to apply to instructions
        """
        super().__init__(isa_file, isa, instruction_filter)
        self.batch_size = batch_size

    async def schedule(self, specs: List[Spec]) -> SchedulePlan:
        """
        Schedule the execution of specifications based on ISA rules.
        Deduplicates steps with the same instruction_text - only the first occurrence is processed.

        Args:
            specs: List of specifications to schedule

        Returns:
            A schedule plan that determines the execution order
        """
        # Collect steps and deduplicate by instruction_text in one pass
        seen_instruction_texts = set()
        all_steps: List[Step] = []
        duplicate_count = 0

        for spec in specs:
            async for step in spec.steps():
                if step.instruction_text not in seen_instruction_texts:
                    seen_instruction_texts.add(step.instruction_text)
                    all_steps.append(step)
                else:
                    duplicate_count += 1
                    logger.debug(f"Skipping duplicate step with instruction_text: {step.instruction_text}")

        if duplicate_count > 0:
            logger.info(f"Removed {duplicate_count} duplicate steps based on instruction_text")

        all_instructions = []
        for step in all_steps:
            instruction: Optional[Instruction] = self.isa.fill(step)
            if instruction is None:
                logger.info(f"No instruction found for step: {step.instruction_text}")
                continue
            # Apply filter only if it exists
            if self.instruction_filter and not self.instruction_filter.allow(instruction):
                logger.info(f"Instruction filtered out: {step.instruction_text}")
                continue
            all_instructions.append(instruction)

        return BatchWiseSchedulePlan(self.batch_size, all_instructions)

