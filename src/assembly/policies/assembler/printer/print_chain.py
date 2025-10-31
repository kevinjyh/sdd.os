from typing import List

from ....core import AssemblerMessagePrinter, Instruction
from ....core import AssemblerMessage
from ....runner_context import AssemblyContext


class AssemblerMessagePrinterFilter(AssemblerMessagePrinter):
    def __init__(self, printers: List[AssemblerMessagePrinter]):
        self.printers = printers

    def print(self, instruction: Instruction, msg: AssemblerMessage, context: AssemblyContext) -> None:
        for printer in self.printers:
            printer.print(instruction, msg, context)