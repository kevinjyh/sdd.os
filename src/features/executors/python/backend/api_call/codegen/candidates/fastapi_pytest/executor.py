import asyncio
import os
import yaml
import logging
from pathlib import Path
from typing import AsyncGenerator
from jinja2 import Template

from assembly.core import AssemblerMessage, Instruction, task_start, task_end
from features.executors.commons.codegen.utils import to_template_and_class

logger = logging.getLogger(__name__)

async def execute(instruction: Instruction, **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    yield task_start("開始生成 FastAPI pytest 測試程式碼")
    logger.info(f"=== Starting FastAPI pytest executor for instruction: {instruction.text[:80]}... ===")
    
    # 解析參數
    app_module = kwargs.get("app_module", "app.main")
    test_root_path = kwargs.get("test_root_path", "test_output")
    api_spec_path = kwargs.get("api_spec_path")
    logger.debug(f"Parameters: app_module={app_module}, test_root={test_root_path}, api_spec={api_spec_path}")
    
    # 解析指令文本
    step_text = instruction.text
    import re
    match = re.match(instruction.instruction_def.format, step_text)
    summary = match.group("summary") if match else step_text
    logger.debug(f"Extracted summary from step: '{summary}'")
    
    # 讀取 API 規格
    logger.debug(f"Loading API spec from: {api_spec_path}")
    with open(api_spec_path, 'r', encoding='utf-8') as f:
        api_spec = yaml.safe_load(f)
    logger.info(f"Loaded API spec from: {api_spec_path}")

    # 從 api_spec 中提取 method 和 path
    http_method = ""
    api_path = ""
    logger.debug(f"Searching for API operation with summary: '{summary}'")
    for path, methods in api_spec.get("paths", {}).items():
        for method, details in methods.items():
            if details.get("summary") == summary:
                http_method = method.lower()
                api_path = path
                logger.info(f"Found matching operation: {method.upper()} {path}")
                break
        if http_method:
            break

    if not http_method or not api_path:
        logger.error(f"Could not find matching API operation for summary: '{summary}'")
        raise ValueError(f"Could not find matching API method and path for summary: {summary}")
    
    # 讀取模板
    template_path = Path(__file__).parent / "template.j2"
    logger.debug(f"Loading template from: {template_path}")
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    template = Template(template_content)
    logger.debug("Template loaded successfully")
    
    # 生成程式碼
    logger.debug("Rendering template with context")
    generated_code = template.render(
        app_module=app_module,
        step_text=step_text,
        api_spec=api_spec,
        summary=summary,
        http_method=http_method,
        api_path=api_path
    )
    logger.info(f"Generated code ({len(generated_code)} characters)")
    
    # 寫入檔案
    output_dir = Path(test_root_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.debug(f"Created output directory: {output_dir}")
    
    output_file = output_dir / f"test_{summary.replace(' ', '_')}.py"
    logger.debug(f"Writing generated code to: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(generated_code)
    logger.info(f"Successfully wrote test file: {output_file}")
    
    logger.info(f"=== Completed FastAPI pytest executor ===")
    yield task_end(f"成功生成測試檔案: {output_file}")
