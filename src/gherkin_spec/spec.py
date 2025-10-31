from dataclasses import dataclass
from typing import AsyncIterator, Iterator

from gherkin import Parser, parser_types
from assembly.core import Spec, Step

from .step import GherkinStep


class GherkinSpec(Spec):

    def __init__(self, content):
        parser = Parser()
        self.gherkin_document: parser_types.GherkinDocument = parser.parse(content)

    async def steps(self) -> AsyncIterator[Step]:
        def _iter_all_steps(feature_dict):
            def _yield_steps(container):
                for st in container["steps"]:
                    yield st

            for child in feature_dict["children"]:
                if "background" in child:
                    yield from _yield_steps(child["background"])
                elif "scenario" in child:
                    yield from _yield_steps(child["scenario"])
                elif "rule" in child:
                    for rchild in child["rule"]["children"]:
                        if "background" in rchild:
                            yield from _yield_steps(rchild["background"])
                        elif "scenario" in rchild:
                            yield from _yield_steps(rchild["scenario"])

        feature: parser_types.Feature = self.gherkin_document["feature"]

        for step in _iter_all_steps(feature):
            text = step["text"]

            # Add docString content if present
            if "docString" in step:
                doc_string = step["docString"]
                delimiter = doc_string.get("delimiter", '"""')
                content = doc_string.get("content", "")
                text += f"\n{delimiter}\n{content}\n{delimiter}"

            # Add dataTable content if present
            if "dataTable" in step:
                data_table = step["dataTable"]
                rows = data_table.get("rows", [])
                for row in rows:
                    cells = row.get("cells", [])
                    cell_values = [cell.get("value", "") for cell in cells]
                    text += f"\n| {' | '.join(cell_values)} |"

            instruction_text = text.splitlines()[0] if text else ""
            keyword = step["keyword"]
            yield GherkinStep(text=text, instruction_text=instruction_text, keyword=keyword, raw=step)
