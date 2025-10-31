import os
import re
import yaml
import logging
from asyncio.tasks import sleep
from typing import AsyncGenerator

from jinja2 import Environment, FileSystemLoader

from assembly.core import Instruction, AssemblerMessage, task_start, task_end

from features.executors.commons.codegen.utils import to_template_and_class

logger = logging.getLogger(__name__)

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
    logger.debug(f"Searching for API operation with summary: '{summary}'")

    for path, item in (spec.get('paths') or {}).items():
        for method, op in (item or {}).items():
            if isinstance(op, dict) and op.get('summary', '').strip() == summary:
                logger.info(f"Found matching operation: {method.upper()} {path}")
                return method.upper(), path, op

    logger.error(f"No operation found with exact summary: '{summary}'")
    raise RuntimeError(f'No operation with exact summary="{summary}" found. '
                      f'Please ensure Gherkin step summary matches OpenAPI operation summary exactly.')

def _get_request_parameters(op, spec, http_method):
    """
    Extract request parameters based on HTTP method:
    - GET/DELETE: extract from 'parameters' (query/path params)
    - POST/PUT/PATCH: extract from 'requestBody' schema
    """
    logger.debug(f"Extracting request parameters for HTTP method: {http_method}")
    if http_method.upper() in ['GET', 'DELETE']:
        # Extract query and path parameters
        params = []
        for param in op.get('parameters', []):
            if param.get('in') in ['query', 'path']:
                params.append(param.get('name'))
        logger.debug(f"Extracted {len(params)} parameters from URL/query: {params}")
        return params
    else:
        # Extract from request body schema (existing logic)
        params = _extract_body_fields(op, spec)
        logger.debug(f"Extracted {len(params)} parameters from request body: {params}")
        return params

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
                # 遞歸處理巢狀物件
                nested_fields = extract_fields(prop_schema, field_path)
                fields.extend(nested_fields)
            else:
                # 一般欄位
                fields.append(field_path)

        # 將 required 欄位排在前面
        required_fields = []
        optional_fields = []

        for field in fields:
            # 檢查頂層欄位是否為 required
            top_level_field = field.split('.')[0]
            if top_level_field in required:
                required_fields.append(field)
            else:
                optional_fields.append(field)

        return required_fields + optional_fields

    return extract_fields(schema)

async def _generate_step_class(api_yaml_path, step_line,
                  java_test_root_path='src/test/java',
                  stepdef_pkg_path='steps',
                  subpkg='api',
                  app_pkg_path='com.example',
                  step_fake_delay_sec: int = 0) -> AsyncGenerator[AssemblerMessage, None]:

    templates_dir = os.path.dirname(__file__)

    # Check if API YAML file exists
    logger.debug(f"Checking API YAML file: {api_yaml_path}")
    if not os.path.exists(api_yaml_path):
        logger.error(f"API YAML file not found: {api_yaml_path}")
        raise FileNotFoundError(f"API YAML file not found: {api_yaml_path}")

    with open(api_yaml_path, 'r', encoding='utf-8') as f:
        api_spec = yaml.safe_load(f)
    logger.info(f"Loaded API spec from: {api_yaml_path}")

    yield task_start(f"Naming API call step class")
    await sleep(step_fake_delay_sec)
    step_template, class_name = to_template_and_class("API", step_line)
    logger.info(f"Generated class name: {class_name} for step: {step_line[:80]}...")
    yield task_end(f"Naming API call step class")

    yield task_start(f"Generating {class_name}")
    await sleep(step_fake_delay_sec)
    yield task_end(f"Generated {class_name}")

    yield task_start(f"Finding API operation for {step_line}")
    await sleep(step_fake_delay_sec)
    http_method, http_path, op = _find_operation_by_summary(api_spec, step_template)
    parameters = _get_request_parameters(op, api_spec, http_method)
    yield task_end(f"Finding API operation for {step_line}")

    step_package = f'{stepdef_pkg_path}.{subpkg}'
    scenario_pkg = stepdef_pkg_path  # ScenarioContext 放在上層包

    # Build directory structure: test_root_path/app_pkg_path/stepdef_pkg_path/subpkg
    app_path_parts = app_pkg_path.split('.')
    step_path_parts = step_package.split('.')

    out_dir = os.path.join(java_test_root_path, *app_path_parts, *step_path_parts)
    os.makedirs(out_dir, exist_ok=True)
    logger.debug(f"Created output directory: {out_dir}")

    env = Environment(loader=FileSystemLoader(templates_dir), trim_blocks=True, lstrip_blocks=True)

    # Check if template file exists
    template_file = 'template.j2'
    template_path = os.path.join(templates_dir, template_file)
    if not os.path.exists(template_path):
        logger.error(f"Template file not found: {template_path}")
        raise FileNotFoundError(f"Template file not found: {template_path}")

    tpl = env.get_template(template_file)

    yield task_start(f"Implementing {class_name}")
    await sleep(step_fake_delay_sec)
    code = tpl.render(
        app_package=app_pkg_path,
        step_package=step_package,
        scenario_pkg=scenario_pkg,
        class_name=class_name,
        step_template=step_template,
        http_method=http_method,
        http_path=http_path,
        parameters=parameters,
        is_get_request=(http_method.upper() == 'GET')
    )

    out_path = os.path.join(out_dir, f'{class_name}.java')
    yield task_start(f"Writing {class_name} to path: {out_path}")
    logger.debug(f"Writing generated code to: {out_path}")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(code)
        if not code.endswith('\n'):
            f.write('\n')
    logger.info(f"Successfully wrote {class_name}.java ({len(code)} characters)")
    await sleep(step_fake_delay_sec)
    yield task_end(f"Writing {class_name} to path: {out_path}", output_path=out_path, api_spec=api_spec, code=code)


async def execute(instruction: Instruction,
                app_pkg_path: str,
                 stepdef_pkg_path: str,
                 api_yaml_path: str,
                 test_root_path: str,
                 api_subpkg: str = "api",
                 step_fake_delay_sec: str = "0",
                 **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    delay_sec = int(step_fake_delay_sec)
    
    logger.info(f"=== Starting API call executor for instruction: {instruction.instruction_text[:80]}... ===")
    logger.debug(f"Parameters: app_pkg={app_pkg_path}, api_yaml={api_yaml_path}, test_root={test_root_path}")

    yield task_start(f"Read {api_yaml_path}")
    await sleep(delay_sec)
    yield task_end(f"Read {api_yaml_path}")

    async for message in _generate_step_class(
        api_yaml_path=api_yaml_path,
        step_line=instruction.instruction_text,
        java_test_root_path=test_root_path,
        stepdef_pkg_path=stepdef_pkg_path,
        subpkg=api_subpkg,
        app_pkg_path=app_pkg_path
    ):
        yield message
    
    logger.info(f"=== Completed API call executor for instruction ===")