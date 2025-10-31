import os
import re
import yaml
from asyncio.tasks import sleep
from typing import AsyncGenerator

from jinja2 import Environment, FileSystemLoader

from assembly.core import Instruction, AssemblerMessage, task_start, task_end

from features.executors.commons.codegen.utils import to_template_and_class

def _find_operation_by_summary(spec, step_template):
    """
    Find API operation by exact summary match.

    Extract summary from Gherkin step (remove ', call table:' suffix)
    and match it exactly with OpenAPI operation summary.

    If no exact match is found, raise an error - this indicates a
    specification inconsistency that should be fixed in the spec files,
    not worked around in code.
    """
    summary = re.sub(r',\s*call table:?\s*$', '', step_template, flags=re.IGNORECASE).strip()

    for path, item in (spec.get('paths') or {}).items():
        for method, op in (item or {}).items():
            if isinstance(op, dict) and op.get('summary', '').strip() == summary:
                return method.upper(), path, op

    raise RuntimeError(f'No operation with exact summary="{summary}" found. '
                      f'Please ensure Gherkin step summary matches OpenAPI operation summary exactly.')

def _get_request_parameters(op, spec, http_method):
    """
    Extract request parameters based on HTTP method:
    - GET/DELETE: extract from 'parameters' (query/path params)
    - POST/PUT/PATCH: extract from 'requestBody' schema
    """
    if http_method.upper() in ['GET', 'DELETE']:
        # Extract query and path parameters
        params = []
        for param in op.get('parameters', []):
            if param.get('in') in ['query', 'path']:
                params.append(param.get('name'))
        return params
    else:
        # Extract from request body schema (existing logic)
        return _extract_body_fields(op, spec)

def _extract_body_fields(op, spec):
    """Extract required properties from OpenAPI operation requestBody schema"""
    rb = (op.get('requestBody') or {}).get('content', {})
    appjson = rb.get('application/json', {})
    schema = appjson.get('schema', {}) or {}

    # Resolve $ref if present
    if '$ref' in schema:
        ref_path = schema['$ref']
        if ref_path.startswith('#/components/schemas/'):
            schema_name = ref_path.replace('#/components/schemas/', '')
            schema = (spec.get('components', {}).get('schemas', {}).get(schema_name, {})) or {}

    def extract_fields(schema, prefix=''):
        """Recursively extract all fields, including nested object fields"""
        fields = []
        properties = schema.get('properties', {})
        required = schema.get('required', [])

        for prop_name, prop_schema in properties.items():
            field_path = f"{prefix}.{prop_name}" if prefix else prop_name

            if prop_schema.get('type') == 'object' and 'properties' in prop_schema:
                # Recursively handle nested objects
                nested_fields = extract_fields(prop_schema, field_path)
                fields.extend(nested_fields)
            else:
                # Regular field
                fields.append(field_path)

        # Put required fields first
        required_fields = []
        optional_fields = []

        for field in fields:
            # Check if top-level field is required
            top_level_field = field.split('.')[0]
            if top_level_field in required:
                required_fields.append(field)
            else:
                optional_fields.append(field)

        return required_fields + optional_fields

    return extract_fields(schema)

def _to_go_struct_name(step_line):
    """Convert step line to Go struct name with Step prefix"""
    # Remove ', call table:' suffix and special chars
    clean = re.sub(r',\s*call table:?\s*$', '', step_line, flags=re.IGNORECASE).strip()
    # Prefix with 'Step_' for better readability
    return 'Step_' + clean

async def _generate_step_struct(api_yaml_path, step_line,
                  go_test_root_path='tests',
                  step_pkg_name='steps',
                  module_name='example.com/api',
                  step_fake_delay_sec: int = 0) -> AsyncGenerator[AssemblerMessage, None]:

    templates_dir = os.path.dirname(__file__)

    # Check if API YAML file exists
    if not os.path.exists(api_yaml_path):
        raise FileNotFoundError(f"API YAML file not found: {api_yaml_path}")

    with open(api_yaml_path, 'r', encoding='utf-8') as f:
        api_spec = yaml.safe_load(f)

    yield task_start(f"Naming API call step struct")
    await sleep(step_fake_delay_sec)
    step_template, _ = to_template_and_class("API", step_line)
    struct_name = _to_go_struct_name(step_line)
    yield task_end(f"Naming API call step struct")

    yield task_start(f"Generating {struct_name}")
    await sleep(step_fake_delay_sec)
    yield task_end(f"Generated {struct_name}")

    yield task_start(f"Finding API operation for {step_line}")
    await sleep(step_fake_delay_sec)
    http_method, http_path, op = _find_operation_by_summary(api_spec, step_template)
    parameters = _get_request_parameters(op, api_spec, http_method)
    yield task_end(f"Finding API operation for {step_line}")

    # Build directory structure
    out_dir = os.path.join(go_test_root_path, step_pkg_name)
    os.makedirs(out_dir, exist_ok=True)

    env = Environment(loader=FileSystemLoader(templates_dir), trim_blocks=True, lstrip_blocks=True)

    # Check if template file exists
    template_file = 'template.j2'
    template_path = os.path.join(templates_dir, template_file)
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    tpl = env.get_template(template_file)

    yield task_start(f"Implementing {struct_name}")
    await sleep(step_fake_delay_sec)
    code = tpl.render(
        module_name=module_name,
        step_pkg_name=step_pkg_name,
        struct_name=struct_name,
        step_template=step_template,
        http_method=http_method,
        http_path=http_path,
        parameters=parameters,
        is_get_request=(http_method.upper() == 'GET')
    )

    # Convert struct name to snake_case for filename
    filename = re.sub(r'(?<!^)(?=[A-Z])', '_', struct_name).lower() + '.go'
    out_path = os.path.join(out_dir, filename)

    yield task_start(f"Writing {struct_name} to path: {out_path}")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(code)
        if not code.endswith('\n'):
            f.write('\n')
    await sleep(step_fake_delay_sec)
    yield task_end(f"Writing {struct_name} to path: {out_path}", output_path=out_path, api_spec=api_spec, code=code)


async def execute(instruction: Instruction,
                 module_name: str,
                 step_pkg_name: str,
                 api_yaml_path: str,
                 test_root_path: str,
                 step_fake_delay_sec: str = "0",
                 **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    delay_sec = int(step_fake_delay_sec)

    yield task_start(f"Read {api_yaml_path}")
    await sleep(delay_sec)
    yield task_end(f"Read {api_yaml_path}")

    async for message in _generate_step_struct(
        api_yaml_path=api_yaml_path,
        step_line=instruction.instruction_text,
        go_test_root_path=test_root_path,
        step_pkg_name=step_pkg_name,
        module_name=module_name
    ):
        yield message
