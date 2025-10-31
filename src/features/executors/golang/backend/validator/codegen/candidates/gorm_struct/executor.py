import os
import re
import yaml
from asyncio.tasks import sleep
from typing import AsyncGenerator

from jinja2 import Environment, FileSystemLoader

from assembly.core import Instruction, AssemblerMessage, task_start, task_end

# Pattern to match entity name from Gherkin step
_STEP_PATTERN = re.compile(
    r'存在一(?:個|名)(?P<entity>[\u4e00-\u9fffA-Za-z0-9_]+)',
    re.IGNORECASE | re.MULTILINE
)

def parse_entity_from_step(text: str) -> str:
    """
    Extract entity name from Gherkin step text.

    Supports format: 存在一個<Entity>, with:

    Returns entity name with first letter capitalized.
    """
    m = _STEP_PATTERN.search(text.strip())
    if not m:
        raise ValueError(f"Cannot find entity pattern in: {text!r}")

    entity = m.group('entity')
    return entity[:1].upper() + entity[1:]

def load_entity_spec(entity_name: str, entity_specs_path: str) -> dict:
    """Load entity specification from YAML file"""
    spec_file = os.path.join(entity_specs_path, f"{entity_name}.yml")

    if not os.path.exists(spec_file):
        raise FileNotFoundError(f"Entity spec not found: {spec_file}")

    with open(spec_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def build_id_field_info(entity_spec: dict) -> dict:
    """
    Build ID field information from entity spec.

    Returns dict with:
    - id_field: name of ID field
    - id_type: Go type (int, int64, string)
    - id_conversion: code to convert string to ID type
    - needs_conversion: whether conversion is needed
    - gorm_column_name: database column name for the ID
    """
    props = entity_spec.get('properties', {})
    id_spec = props.get('id', {})
    spec_type = (id_spec.get('type') or 'string').lower()

    # ID field name is always 'id' in lowercase for the table column
    id_field_name = 'id'
    gorm_column = get_gorm_column_name(id_field_name)

    # Map spec type to Go type
    if spec_type == 'integer':
        go_type = 'int'
        conversion = 'strconv.Atoi(idStr)'
        needs_conversion = True
    elif spec_type == 'long':
        go_type = 'int64'
        conversion = 'strconv.ParseInt(idStr, 10, 64)'
        needs_conversion = True
    else:  # string or other
        go_type = 'string'
        conversion = None
        needs_conversion = False

    return {
        'id_field': id_field_name,
        'id_type': go_type,
        'id_conversion': conversion,
        'needs_conversion': needs_conversion,
        'gorm_column_name': gorm_column
    }

def snake_to_camel_case(snake_str: str) -> str:
    """Convert snake_case to camelCase"""
    components = snake_str.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])

def get_table_name(entity_spec: dict) -> str:
    """Get table name from entity spec, defaulting to english_name in lowercase plural"""
    if 'table_name' in entity_spec:
        return entity_spec['table_name']

    english_name = entity_spec.get('english_name', 'Entity')
    # Simple pluralization: add 's'
    return english_name.lower() + 's'

def get_gorm_column_name(field_name: str) -> str:
    """Convert field name to database column name (snake_case)"""
    # Insert underscore before uppercase letters and convert to lowercase
    import re
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', field_name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

def build_field_validations(entity_name: str, entity_spec: dict) -> list:
    """
    Build validation code for each field.

    Returns list of dicts with field validation info.
    """
    props = entity_spec.get('properties', {})
    validations = []

    for field_name, field_spec in props.items():
        field_type = (field_spec.get('type') or 'string').lower()
        nullable = field_spec.get('nullable', False) or field_spec.get('required', True) is False
        is_enum = 'enum' in field_spec

        # Convert field name to Go convention (capitalize first letter)
        go_field_name = field_name[:1].upper() + field_name[1:]

        # Get GORM column name
        gorm_column = get_gorm_column_name(field_name)

        validation_info = {
            'field_name': field_name,
            'go_field_name': go_field_name,
            'gorm_column': gorm_column,
            'field_type': field_type,
            'nullable': nullable,
            'is_enum': is_enum,
        }

        # Build comparison code based on type
        if field_type == 'integer':
            base_type = 'int'
            validation_info['go_type'] = f'*{base_type}' if nullable else base_type
            validation_info['conversion'] = 'strconv.Atoi(expected)'
            validation_info['assert_type'] = 'Equal'
            validation_info['needs_conversion'] = True
        elif field_type == 'long':
            base_type = 'int64'
            validation_info['go_type'] = f'*{base_type}' if nullable else base_type
            validation_info['conversion'] = 'strconv.ParseInt(expected, 10, 64)'
            validation_info['assert_type'] = 'Equal'
            validation_info['needs_conversion'] = True
        elif field_type == 'number':
            base_type = 'float64'
            validation_info['go_type'] = f'*{base_type}' if nullable else base_type
            validation_info['conversion'] = 'strconv.ParseFloat(expected, 64)'
            validation_info['assert_type'] = 'InDelta'
            validation_info['needs_conversion'] = True
        elif field_type == 'boolean':
            base_type = 'bool'
            validation_info['go_type'] = f'*{base_type}' if nullable else base_type
            validation_info['conversion'] = 'strconv.ParseBool(expected)'
            validation_info['assert_type'] = 'Equal'
            validation_info['needs_conversion'] = True
        else:  # string or enum
            validation_info['go_type'] = '*string' if nullable else 'string'
            validation_info['assert_type'] = 'Equal'
            validation_info['needs_conversion'] = False

        validations.append(validation_info)

    return validations

async def _generate_validator_step(entity_specs_path, step_line,
                  go_test_root_path='tests',
                  step_pkg_name='steps',
                  module_name='example.com/api',
                  step_fake_delay_sec: int = 0) -> AsyncGenerator[AssemblerMessage, None]:

    templates_dir = os.path.dirname(__file__)

    # Parse entity name from step
    yield task_start(f"Parsing entity name from step")
    await sleep(step_fake_delay_sec)
    entity_name = parse_entity_from_step(step_line)
    yield task_end(f"Parsed entity name: {entity_name}")

    # Load entity spec
    yield task_start(f"Loading entity spec for {entity_name}")
    await sleep(step_fake_delay_sec)
    entity_spec = load_entity_spec(entity_name, entity_specs_path)
    yield task_end(f"Loaded entity spec for {entity_name}")

    # Build struct name
    struct_name = f"Step_存在一個{entity_name}"

    # Build ID field info
    id_info = build_id_field_info(entity_spec)

    # Build field validations
    field_validations = build_field_validations(entity_name, entity_spec)

    # Get table name
    table_name = get_table_name(entity_spec)

    # Setup Jinja2 environment
    out_dir = os.path.join(go_test_root_path, step_pkg_name)
    os.makedirs(out_dir, exist_ok=True)

    env = Environment(loader=FileSystemLoader(templates_dir), trim_blocks=True, lstrip_blocks=True)

    template_file = 'template.j2'
    template_path = os.path.join(templates_dir, template_file)
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    tpl = env.get_template(template_file)

    # Render template
    yield task_start(f"Generating {struct_name}")
    await sleep(step_fake_delay_sec)
    code = tpl.render(
        module_name=module_name,
        step_pkg_name=step_pkg_name,
        struct_name=struct_name,
        entity_name=entity_name,
        table_name=table_name,
        step_template=step_line.strip(),
        id_info=id_info,
        field_validations=field_validations
    )
    yield task_end(f"Generated {struct_name}")

    # Convert struct name to snake_case for filename
    filename = re.sub(r'(?<!^)(?=[A-Z])', '_', struct_name).lower() + '.go'
    out_path = os.path.join(out_dir, filename)

    yield task_start(f"Writing {struct_name} to path: {out_path}")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(code)
        if not code.endswith('\n'):
            f.write('\n')
    await sleep(step_fake_delay_sec)
    yield task_end(f"Writing {struct_name} to path: {out_path}", output_path=out_path, code=code)


async def execute(instruction: Instruction,
                 module_name: str,
                 step_pkg_name: str,
                 entity_specs_path: str,
                 test_root_path: str,
                 step_fake_delay_sec: str = "0",
                 **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    delay_sec = int(step_fake_delay_sec)

    yield task_start(f"Read entity specs from {entity_specs_path}")
    await sleep(delay_sec)
    yield task_end(f"Read entity specs from {entity_specs_path}")

    async for message in _generate_validator_step(
        entity_specs_path=entity_specs_path,
        step_line=instruction.instruction_text,
        go_test_root_path=test_root_path,
        step_pkg_name=step_pkg_name,
        module_name=module_name
    ):
        yield message
