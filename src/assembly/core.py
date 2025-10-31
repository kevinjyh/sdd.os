from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, List, TYPE_CHECKING
from enum import Enum

from .runner_context import AssemblyContext


@dataclass(frozen=True, kw_only=True, slots=True)
class InstructionExecutorDef:
    plugin_python_path: str

@dataclass(frozen=True, kw_only=True, slots=True)
class InstructionDef:
    """Represents a instruction definition"""
    kind: str
    format: str
    executor_def: InstructionExecutorDef
    step_type: str = None
    subpackage: str = None

@dataclass(frozen=True, kw_only=True, slots=True)
class Step:
    text: str
    instruction_text: str

class Spec(ABC):
    @abstractmethod
    async def steps(self) -> AsyncIterator[Step]:
        pass

class SchedulePlan(ABC):
    @abstractmethod
    async def next_batch(self) -> AsyncIterator[List[Step]]:
        pass

    @abstractmethod
    def is_done(self) -> bool:
        pass

class AssemblyScheduler(ABC):
    @abstractmethod
    async def schedule(self, spec: List[Spec]) -> SchedulePlan:
        pass

@dataclass(frozen=True, kw_only=True, slots=True)
class Instruction(Step):
    instruction_def: InstructionDef
    executor_def: InstructionExecutorDef


class InstructionRule(ABC):
    """Abstract base class representing different rules for instructions"""

    @abstractmethod
    def match(self, instruction: Instruction) -> bool:
        """Determine if an instruction matches this rule"""
        pass


class InstructionFilter(ABC):
    """Abstract base class for filtering instructions based on rules"""

    @abstractmethod
    def allow(self, instruction: Instruction) -> bool:
        """Determine if an instruction should be allowed through the filter"""
        pass


class InstructionExecutor(ABC):
    @abstractmethod
    def execute(self, instruction: Instruction) -> None:
        pass


class InstructionArchitecture(ABC):
    @abstractmethod
    def fill(self, step: Step) -> Instruction:
        pass


@dataclass(kw_only=True, slots=True)
class AssemblerMessage:
    from enum import Enum
    class MessageType(Enum):
        TASK_START = "TASK START"
        TASK_END = "TASK END"
        MESSAGE = "MESSAGE"

    message_type: MessageType
    message: str
    kwargs: dict

    def __init__(self, message_type: MessageType, content: str, **kwargs):
        self.message_type = message_type
        self.message = content
        self.kwargs = kwargs

    def __str__(self):
        return f"[{self.message_type.name}] {self.message}"

    def __repr__(self):
        return f"[{self.message_type.name}] {self.message}"

    def __eq__(self, other):
        return self.message == other.message


class TaskStartMessage(AssemblerMessage):
    def __init__(self, task_name: str, **kwargs):
        super().__init__(AssemblerMessage.MessageType.TASK_START, task_name, **kwargs)


class TaskEndMessage(AssemblerMessage):
    def __init__(self, task_name: str, **kwargs):
        super().__init__(AssemblerMessage.MessageType.TASK_END, task_name, **kwargs)


def task_start(task_name: str, **kwargs) -> TaskStartMessage:
    return TaskStartMessage(task_name, **kwargs)


def task_end(task_name: str, **kwargs) -> TaskEndMessage:
    return TaskEndMessage(task_name, **kwargs)


class Message(AssemblerMessage):
    def __init__(self, msg: str):
        super().__init__(AssemblerMessage.MessageType.MESSAGE, msg)


def message(msg: str) -> Message:
    return Message(msg)


class AssemblerMessagePrinter(ABC):
    @abstractmethod
    def print(self, instruction: Instruction, msg: AssemblerMessage, context: AssemblyContext) -> None:
        pass

class Assembler(ABC):
    @abstractmethod
    async def perform(self, instruction: Instruction, context: AssemblyContext, printer: AssemblerMessagePrinter) -> None:
        pass

class SpecReader(ABC):
    @abstractmethod
    async def read(self, spec_file_path: str) -> Spec:
        pass

