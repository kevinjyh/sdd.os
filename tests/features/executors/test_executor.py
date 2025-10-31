#!/usr/bin/env python3
"""
JSON Test Case Based Code Generator Tests
Uses JSON format to define test cases, including Instruction objects
"""

import asyncio
import importlib
import json
import sys
import os
import shutil
import unittest
import yaml
from pathlib import Path
from typing import Dict, Tuple, List

from assembly.core import Instruction, InstructionDef, InstructionExecutorDef


class JsonTestCaseBasedCodeGenerator(unittest.TestCase):
    """
    Configuration-driven JSON test case based code generator tests

    Design:
    - Test cases are organized by feature/executor in separate directories (package by feature)
    - Configuration file (testcases_register.yml) defines registered testcase directories
    - Each test case is defined as a JSON file containing instruction data and executor parameters
    - Test cases are automatically discovered from all registered directories
    - Each test case gets its own isolated output directory to prevent conflicts
    - Generated code is compared against expected output files (configurable extension)
    - If no expected output file exists, it will be created automatically for future comparisons

    Configuration Structure:
    testcases_register.yml:
    ├── testcases:
    │   ├── api_call:        # Executor type
    │   │   ├── path: "../../codegen/java/backend/api_call/testcases"
    │   │   ├── test_pattern: "api_call_*.json"
    │   │   └── enabled: true
    │   └── validate:        # Another executor type
    │       ├── path: "../../codegen/java/backend/validate/testcases"
    │       ├── test_pattern: "*_entity_validate.json"
    │       └── enabled: true
    └── global_settings:     # Global configuration
        ├── test_output_prefix: "test_output_"
        ├── cleanup_after_test: true
        └── expected_output_extension: ".out"

    Assumptions:
    - JSON test case files follow the structure: {"instruction": {...}, "executor_kwargs": {...}}
    - Instruction objects contain: text, instruction_def (kind, format, executor_def)
    - Each test case produces exactly one generated file (first file found is used)
    - Generated files are Java source code that can be compared as plain text
    - Test case names match their JSON filenames (without extension)
    - Expected output files are stored in the same directory as JSON test cases
    - The code generator is deterministic (same input always produces same output)
    - Test execution is isolated (no shared state between test cases)

    File Structure Example:
    tests/features/executors/codegen/java/backend/
    ├── api_call/testcases/
    │   ├── api_call_get.json     # Test case definition
    │   ├── api_call_get.out      # Expected output
    │   ├── api_call_post.json
    │   ├── api_call_post.out
    │   └── test_api.yml          # Shared test spec
    └── validate/testcases/
        ├── string_entity_validate.json
        ├── string_entity_validate.out
        └── entity_specs/         # Shared test spec
            ├── StringEntity.yml
            └── IntegerEntity.yml
    """

    def setUp(self):
        """Set up test environment"""
        self.config_file = Path(__file__).parent / "testcases_register.yml"
        self.test_output_dirs = set()
        self.config = self._load_config()

    def tearDown(self):
        """Clean up test environment"""
        for test_dir in self.test_output_dirs:
            if Path(test_dir).exists():
                shutil.rmtree(test_dir)

    def _load_config(self) -> Dict:
        """Load testcases configuration from YAML file"""
        if not self.config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_file}")

        with open(self.config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _load_test_case(self, json_file: Path) -> Dict:
        """Load JSON test case"""
        encoding = self.config.get('global_settings', {}).get('file_encoding', 'utf-8')
        with open(json_file, 'r', encoding=encoding) as f:
            return json.load(f)

    def _create_instruction(self, instruction_data: Dict) -> Instruction:
        """Create Instruction object from JSON data"""
        instruction_def_data = instruction_data["instruction_def"]

        instruction_def = InstructionDef(
            kind=instruction_def_data["kind"],
            format=instruction_def_data["format"],
            executor_def=InstructionExecutorDef(**instruction_def_data["executor_def"])
        )

        return Instruction(
            text=instruction_data["text"],
            instruction_def=instruction_def,
            instruction_text=instruction_data["text"],
            executor_def=InstructionExecutorDef(**instruction_def_data["executor_def"])
        )

    async def _run_test_case(self, case_name: str, testcase_dir: Path) -> Tuple[bool, str]:
        """Execute a single test case"""
        json_file = testcase_dir / f"{case_name}.json"
        expected_extension = self.config.get('global_settings', {}).get('expected_output_extension', '.out')
        expected_out_file = testcase_dir / f"{case_name}{expected_extension}"

        if not json_file.exists():
            return False, f"JSON file not found: {json_file}"

        # Prepare test environment
        test_case = self._load_test_case(json_file)
        instruction = self._create_instruction(test_case["instruction"])

        # Create unique output directory for each test case
        executor_kwargs = test_case["executor_kwargs"].copy()
        output_prefix = self.config.get('global_settings', {}).get('test_output_prefix', 'test_output_')
        unique_test_root = f"{output_prefix}{case_name}"
        executor_kwargs["test_root_path"] = unique_test_root

        test_root_path = Path(unique_test_root)
        self.test_output_dirs.add(str(test_root_path))

        # Clean and execute
        if test_root_path.exists():
            shutil.rmtree(test_root_path)

        try:
            # Dynamic executor loading based on instruction
            executor_path_str = instruction.executor_def.plugin_python_path
            # Convert module path (e.g., src.features.executors.fastapi_pytest.executor) to file path
            # Assuming project root is the base for 'src'
            project_root = Path(__file__).parents[3]
            # Convert module path (e.g., src.features.executors.fastapi_pytest.executor) to file path
            # Handle cases where plugin_python_path might or might not start with 'src.'
            if executor_path_str.startswith("src."):
                relative_file_path = Path(executor_path_str.replace('.', os.sep) + '.py')
            else:
                relative_file_path = Path("src") / Path(executor_path_str.replace('.', os.sep) + '.py')
            executor_file_path = project_root / relative_file_path

            if not executor_file_path.exists():
                return False, f"Executor file not found: {executor_file_path}"

            spec = importlib.util.spec_from_file_location(executor_path_str, executor_file_path)
            if spec is None:
                return False, f"Could not create module spec for {executor_file_path}"
            executor_module = importlib.util.module_from_spec(spec)
            sys.modules[executor_path_str] = executor_module
            spec.loader.exec_module(executor_module)
            execute_func = getattr(executor_module, 'execute')

            # Execute code generator
            async for _ in execute_func(instruction=instruction, **executor_kwargs):
                pass  # Ignore messages, only care about results

            # Find generated files
            generated_files = [f for f in test_root_path.rglob("*")
                             if f.is_file() and not f.name.startswith('.')]

            if not generated_files:
                return False, "No generated files found"

            # Read generated code
            with open(generated_files[0], 'r', encoding='utf-8') as f:
                generated_code = f.read()

            # Compare results
            if expected_out_file.exists():
                with open(expected_out_file, 'r', encoding='utf-8') as f:
                    expected_code = f.read()

                if generated_code.strip() == expected_code.strip():
                    return True, "Generated code matches expected output"
                else:
                    return False, f"Generated code doesn't match expected output"
            else:
                # Create expected file if missing
                with open(expected_out_file, 'w', encoding='utf-8') as f:
                    f.write(generated_code)
                return True, f"Created .out file: {expected_out_file}"

        except Exception as e:
            return False, f"Exception during execution: {e}"

    def _discover_test_cases(self) -> List[Tuple[str, str, Path]]:
        """Dynamically discover all JSON test cases from registered testcase directories

        Returns:
            List of tuples: (executor_name, case_name, testcase_dir_path)
        """
        test_cases = []
        testcases_config = self.config.get('testcases', {})

        for executor_name, executor_config in testcases_config.items():
            if not executor_config.get('enabled', True):
                continue

            relative_path = executor_config['path']
            testcase_dir = Path(relative_path).resolve()

            if not testcase_dir.exists():
                print(f"Warning: Testcase directory not found: {testcase_dir}")
                continue

            test_pattern = executor_config.get('test_pattern', '*.json')

            # Find all matching test files
            for json_file in testcase_dir.glob(test_pattern):
                case_name = json_file.stem
                test_cases.append((executor_name, case_name, testcase_dir))

        return sorted(test_cases, key=lambda x: (x[0], x[1]))

    def test_all_json_cases(self):
        """Dynamically execute all JSON test cases from registered directories"""
        test_cases = self._discover_test_cases()

        if not test_cases:
            self.fail("No JSON test cases found in registered directories")

        failed_cases = []
        cleanup_enabled = self.config.get('global_settings', {}).get('cleanup_after_test', True)

        for executor_name, case_name, testcase_dir in test_cases:
            test_id = f"{executor_name}::{case_name}"
            try:
                success, message = asyncio.run(self._run_test_case(case_name, testcase_dir))
                self.assertTrue(success, f"{test_id}: {message}")
                print(f"✓ {test_id}: {message}")
            except AssertionError as e:
                failed_cases.append(test_id)
                print(f"✗ {test_id}: {str(e)}")

        if failed_cases:
            self.fail(f"Failed test cases: {', '.join(failed_cases)}")