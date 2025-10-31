import os, re, yaml
import logging
from asyncio.tasks import sleep

from jinja2 import Environment, FileSystemLoader
from typing import AsyncGenerator

from assembly.core import Instruction, AssemblerMessage, task_start, task_end
from features.executors.commons.codegen.utils import to_template_and_class

logger = logging.getLogger(__name__)

# 支援整段文字（含 Then/資料表），或只是一行 statement
_STEP_LINE = re.compile(
    r'(?:the\s+([A-Za-z0-9_]+)\s+should\s+be|存在一(?:個|名)(?P<entity>[\u4e00-\u9fffA-Za-z0-9_]+))',
    re.IGNORECASE | re.MULTILINE
)

def parse_entity_from_step(text: str) -> str:
    """
    從文字中找出第一行符合:
      [Then|And|But] the <Entity> should be: (英文格式)
      存在一<Entity>, with: (中文格式)
    的步驟，回傳 Entity（首字大寫）。
    """
    logger.debug(f"Parsing entity from step text: {text[:100]}...")
    m = _STEP_LINE.search(text.strip())
    if not m:
        logger.error(f"Failed to match entity pattern in step: {text!r}")
        raise ValueError(f"找不到符合 'the <entity> should be' 或 '存在一<entity>' 的步驟：{text!r}")

    # 檢查是否匹配中文格式 (named group)
    try:
        entity = m.group('entity') if m.group('entity') else m.group(1)
    except IndexError:
        entity = m.group('entity') if 'entity' in m.groupdict() and m.group('entity') else None
        if not entity:
            logger.error(f"Failed to extract entity name from matched groups: {text!r}")
            raise ValueError(f"無法提取 entity 名稱：{text!r}")

    entity_capitalized = entity[:1].upper() + entity[1:]
    logger.info(f"Parsed entity name: {entity_capitalized}")
    return entity_capitalized

def build_id_conversion_code(entity_spec: dict) -> tuple[str, str]:
    """
    根據 entity spec 中 id 的型別，生成適當的 ID 轉換和查找程式碼

    Returns:
        tuple: (id_conversion_code, repository_findbyid_code)
    """
    props = (entity_spec or {}).get("properties") or {}
    id_spec = props.get("id", {})
    id_type = (id_spec.get("type") or "string").lower()
    
    logger.debug(f"Building ID conversion code for type: {id_type}")

    if id_type == "integer":
        id_conversion = "Integer idInt = Integer.parseInt(id);"
        findbyid_call = "repository.findById(idInt)"
    elif id_type == "long":
        id_conversion = "Long idLong = Long.parseLong(id);"
        findbyid_call = "repository.findById(idLong)"
    else:  # string or other types
        id_conversion = "// ID is string type, no conversion needed"
        findbyid_call = "repository.findById(id)"

    logger.debug(f"Generated ID conversion: {id_conversion}")
    return id_conversion, findbyid_call

def build_validation_code(entity_name: str, entity_spec: dict) -> str:
    props = (entity_spec or {}).get("properties") or {}
    # Use the actual entity name from the specification
    entity_class_name = entity_name
    
    logger.debug(f"Building validation code for entity: {entity_class_name} with {len(props)} properties")

    def getter(field: str) -> str:
        return f"get{field[:1].upper()}{field[1:]}"

    def compare_block(field: str, field_type: str, is_enum: bool, nullable: bool) -> list[str]:
        g = getter(field)
        lines = []
        # 共同前置
        lines.append(f'Object v = actual.{g}();')

        def for_string():
            return [
                'String actualStr = (v == null) ? null : String.valueOf(v);',
                f'assertEquals(expected, actualStr, "{entity_class_name}.{field} should match");',
            ]

        def for_enum():
            return [
                'String actualStr = (v instanceof Enum<?>) ? ((Enum<?>) v).name() : String.valueOf(v);',
                f'assertEquals(expected, actualStr, "{entity_class_name}.{field} should match");',
            ]

        def for_integer():
            return [
                'int actualInt = (v instanceof Number) ? ((Number) v).intValue() : Integer.parseInt(String.valueOf(v));',
                'int expectedInt = Integer.parseInt(expected);',
                f'assertEquals(expectedInt, actualInt, "{entity_class_name}.{field} should match");',
            ]

        def for_long():
            return [
                'long actualLong = (v instanceof Number) ? ((Number) v).longValue() : Long.parseLong(String.valueOf(v));',
                'long expectedLong = Long.parseLong(expected);',
                f'assertEquals(expectedLong, actualLong, "{entity_class_name}.{field} should match");',
            ]

        def for_number():
            return [
                'BigDecimal actualNum = new BigDecimal(String.valueOf(v));',
                'BigDecimal expectedNum = new BigDecimal(expected);',
                f'assertEquals(0, expectedNum.compareTo(actualNum), "{entity_name}.{field} should match");',
            ]

        def for_boolean():
            return [
                'boolean actualBool = (v instanceof Boolean) ? ((Boolean) v).booleanValue() : Boolean.parseBoolean(String.valueOf(v));',
                'boolean expectedBool = Boolean.parseBoolean(expected);',
                f'assertEquals(expectedBool, actualBool, "{entity_name}.{field} should match");',
            ]

        # nullable 分支
        if nullable:
            lines += [
                'if (expected == null || expected.isEmpty()) {',
                f'    assertNull(v, "{entity_name}.{field} should be null");',
                '} else {'
            ]

        # 非 nullable：先 not-null
        else:
                lines.append(f'assertNotNull(v, "{entity_class_name}.{field} should not be null");')

        indent_level = 0
        # 依型別/列舉輸出比對
        if nullable:
            indent_level = 1
        if is_enum:
            lines += ["    "*indent_level + ln for ln in for_enum()]
        else:
            t = (field_type or "string").lower()
            if t == "integer":
                lines += ["    "*indent_level + ln for ln in for_integer()]
            elif t == "long":
                lines += ["    "*indent_level + ln for ln in for_long()]
            elif t == "number":
                lines += ["    "*indent_level + ln for ln in for_number()]
            elif t == "boolean":
                lines += ["    "*indent_level + ln for ln in for_boolean()]
            else:
                lines += ["    "*indent_level + ln for ln in for_string()]

        if nullable:
            lines.append('}')

        return lines

    def field_validate_block(field: str, field_type: str, is_enum: bool, nullable: bool) -> str:
        field_type = (meta.get("type") or "string").lower()
        nullable = bool(meta.get("nullable", False))
        is_enum = isinstance(meta.get("enum"), list)

        return [
            f'// === validate field: {field} ===',
            f'if (row.containsKey("{field}")) {{',
            f'    String expected = row.get("{field}");',
            *['    ' + ln for ln in compare_block(field, field_type, is_enum, nullable)],
            '}',
            ''  # 空行分隔
        ]

    out_lines = []
    for field, meta in props.items():
        field_type = (meta.get("type") or "string").lower()
        nullable = bool(meta.get("nullable", False))
        is_enum = isinstance(meta.get("enum"), list)
        logger.debug(f"Generating validation for field '{field}': type={field_type}, nullable={nullable}, enum={is_enum}")
        out_lines += ['            ' + ln for ln in field_validate_block(field, field_type, is_enum, nullable)]

    logger.info(f"Generated validation code for {len(props)} fields")
    return "\n".join(out_lines).rstrip()

async def _generate_step_class(
    step_line: str,
    *,
    stepdef_pkg_path: str = None,
    subpkg: str = None,
    app_pkg_path: str = None,
    repo_subpkg_path: str = None,
    entity_subpkg_path: str = None,
    entity_specs_dir: str = None,
    java_test_root_path: str = None,
    step_fake_delay_sec: int = 0
) -> AsyncGenerator[AssemblerMessage, None]:

    yield task_start(f"Parsing entity from step line")
    await sleep(step_fake_delay_sec)
    logger.info(f"Processing step line: {step_line[:100]}...")
    entity_name = parse_entity_from_step(step_line)
    step_template, class_name = to_template_and_class("Then", step_line)
    logger.info(f"Generated class name: {class_name} for entity: {entity_name}")
    yield task_end(f"Parsing entity from step line")

    yield task_start(f"Generating {class_name}")
    await sleep(step_fake_delay_sec)
    yield task_end(f"Generated {class_name}")

    yield task_start(f"Setting up template environment")
    await sleep(step_fake_delay_sec)
    # Internal template directory - encapsulated within the generator
    templates_dir = os.path.dirname(__file__)
    env = Environment(loader=FileSystemLoader(templates_dir), trim_blocks=True, lstrip_blocks=True)

    # Build directory structure: test_root_path/app_pkg_path/stepdef_pkg_path/subpkg
    step_package = f'{stepdef_pkg_path}.{subpkg}'
    app_path_parts = app_pkg_path.split('.')
    step_path_parts = step_package.split('.')

    step_dir = os.path.join(java_test_root_path, *app_path_parts, *step_path_parts)
    os.makedirs(step_dir, exist_ok=True)
    logger.debug(f"Created step directory: {step_dir}")
    yield task_end(f"Setting up template environment")

    yield task_start(f"Loading entity specification for {entity_name}")
    await sleep(step_fake_delay_sec)
    # 讀取 Entity YML spec 檔案
    if not entity_specs_dir:
        logger.error("Entity specs directory path not specified")
        raise FileNotFoundError("entity-specs 目錄路徑未指定")
    target_entity_spec_file_path = os.path.join(entity_specs_dir, f"{entity_name}.yml")
    logger.debug(f"Looking for entity spec file: {target_entity_spec_file_path}")
    if not os.path.exists(target_entity_spec_file_path):
        logger.error(f"Entity spec file not found: {target_entity_spec_file_path}")
        raise FileNotFoundError(f"找不到 Entity Spec 檔案：{target_entity_spec_file_path}")
    with open(target_entity_spec_file_path, "r", encoding="utf-8") as f:
        entity_spec = yaml.safe_load(f) or {}
    logger.info(f"Loaded entity spec for {entity_name} from {target_entity_spec_file_path}")

    # Read english_name from spec file, fallback to entity_name if not specified
    english_entity_name = entity_spec.get('english_name', entity_name)
    entity_var = english_entity_name.lower()  # Variable name based on English entity name
    logger.debug(f"Entity English name: {english_entity_name}, variable name: {entity_var}")

    yield task_end(f"Loading entity specification for {entity_name}")

    yield task_start(f"Building validation code for {english_entity_name}")
    await sleep(step_fake_delay_sec)
    validate_code = build_validation_code(english_entity_name, entity_spec)
    id_conversion_code, repository_findbyid_code = build_id_conversion_code(entity_spec)
    yield task_end(f"Building validation code for {english_entity_name}")

    yield task_start(f"Implementing {class_name}")
    await sleep(step_fake_delay_sec)
    # 產 Then 驗證 class
    tpl = env.get_template("template.j2")
    code = tpl.render(
        step_package=step_package,
        app_package=app_pkg_path,
        entity_name=english_entity_name,
        entity_var=entity_var,
        repo_package=repo_subpkg_path,
        entity_package=entity_subpkg_path,
        class_name=class_name,
        step_template=step_template,
        validation_code=validate_code,
        id_conversion_code=id_conversion_code,
        repository_findbyid_code=repository_findbyid_code
    )
    yield task_end(f"Implementing {class_name}")

    out_path = os.path.join(step_dir, f"{class_name}.java")
    yield task_start(f"Writing {class_name} to path: {out_path}")
    logger.debug(f"Writing generated code to: {out_path}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(code)
    logger.info(f"Successfully wrote {class_name}.java ({len(code)} characters)")
    await sleep(step_fake_delay_sec)
    yield task_end(f"Writing {class_name} to path: {out_path}", output_path=out_path, entity_spec=entity_spec, code=code)



async def execute(instruction: Instruction,
                app_pkg_path: str, repo_subpkg_path: str, entity_subpkg_path: str,
                 stepdef_pkg_path: str, entity_specs_path: str,
                 test_root_path: str,
                 entity_validate_subpkg: str = "then", step_fake_delay_sec: str = "0", **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    delay_sec = int(step_fake_delay_sec)
    
    logger.info(f"=== Starting validator executor for instruction: {instruction.instruction_text[:80]}... ===")
    logger.debug(f"Parameters: app_pkg={app_pkg_path}, stepdef_pkg={stepdef_pkg_path}, entity_specs={entity_specs_path}")

    yield task_start(f"Read {entity_specs_path}")
    await sleep(delay_sec)
    yield task_end(f"Read {entity_specs_path}")
    async for message in _generate_step_class(
            step_line=instruction.instruction_text,
            stepdef_pkg_path=stepdef_pkg_path,
            subpkg=entity_validate_subpkg,
            app_pkg_path=app_pkg_path,
            repo_subpkg_path=repo_subpkg_path,
            entity_subpkg_path=entity_subpkg_path,
            entity_specs_dir=entity_specs_path,
            java_test_root_path=test_root_path
    ):
        yield message
    
    logger.info(f"=== Completed validator executor for instruction ===")  