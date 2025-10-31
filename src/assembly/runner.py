
from dataclasses import dataclass
from typing import AsyncIterator, List
import logging
import os

from .core import AssemblerMessagePrinter, SpecReader, Step, Spec, SchedulePlan, AssemblyScheduler, Assembler
from .runner_context import AssemblyContext


class BatchWiseSchedulePlan(SchedulePlan):
    def __init__(self, batchSize: int, steps: List[Step]):
        self.batchSize = batchSize
        self.index = 0
        self.steps = steps

    async def next_batch(self) -> AsyncIterator[List[Step]]:
        batch = self.steps[self.index: self.index + self.batchSize]
        self.index += self.batchSize
        yield batch

    def is_done(self) -> bool:
        return self.index >= len(self.steps)


logger = logging.getLogger(__name__)

class Runner:
    def __init__(self, specReader: SpecReader, scheduler: AssemblyScheduler, assembler: Assembler,
                 printer: AssemblerMessagePrinter):
        self.specReader = specReader
        self.scheduler = scheduler
        self.assembler = assembler
        self.printer = printer

    async def run(self,specFolderPath: str, spec_files: list[str], context: AssemblyContext):
        logger.info(f"Scanning directory for feature files: {specFolderPath}")

        specs = []
        logger.info(f"Found {len(spec_files)} spec files")
        
        for specFilePath in spec_files:
            logger.info(f"Reading spec file: {specFilePath}")
            spec = await self.specReader.read(os.path.join(specFolderPath, specFilePath))
            specs.append(spec)

        logger.info(f"Successfully loaded {len(specs)} specifications")
        logger.info(f"Creating schedule plan...")
        schedulePlan = await self.scheduler.schedule(specs)

        logger.info(f"Starting execution...")
        instruction_count = 0
        batch_count = 0

        while not schedulePlan.is_done():
            async for batch in schedulePlan.next_batch():
                batch_count += 1
                logger.info(f"Processing batch {batch_count} with {len(batch)} instructions")

                for instruction in batch:
                    instruction_count += 1
                    logger.debug(f"Executing instruction {instruction_count}: {instruction.text[:50]}...")
                    await self.assembler.perform(instruction, context.clone(), self.printer)

        logger.info(f"Execution completed! Processed {instruction_count} instructions in {batch_count} batches")

AssemblyRunner = Runner