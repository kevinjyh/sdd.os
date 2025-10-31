from dataclasses import dataclass

from gherkin import parser_types

from assembly.core import Step


@dataclass(frozen=True, kw_only=True, slots=True)
class GherkinStep(Step):
    keyword: str
    raw: parser_types.Step
