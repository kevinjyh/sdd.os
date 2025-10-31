from assembly.core import Spec, SpecReader

from .spec import GherkinSpec

class GherkinSpecReader(SpecReader):
    async def read(self, spec_file_path: str) -> Spec:
        with open(spec_file_path, "r", encoding="utf-8") as f:
            content = f.read()

        return GherkinSpec(content)
