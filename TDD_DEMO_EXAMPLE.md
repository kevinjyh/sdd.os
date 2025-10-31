# 🎯 TDD 實作 Executor 的實際範例

這是一個完整的 TDD 流程演示，展示如何使用我們的測試框架來讓 AI 幫忙實作新的 executor。

## 📋 範例：建立 FastAPI + pytest 的 API 調用 Executor

### 第一步：建立測試案例 (Red Phase)

#### 1. 建立測試目錄
```bash
mkdir -p tests/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest
```

#### 2. 建立測試案例 JSON
建立 `user_api_post.json`：
```json
{
  "description": "FastAPI POST API 測試案例",
  "instruction": {
    "text": "當使用者建立新帳號, call table:",
    "instruction_def": {
      "kind": "API call",
      "format": "^(?P<summary>.+?), call table:$",
      "executor_def": {
        "plugin_python_path": "src.features.executors.python.backend.api_call.codegen.candidates.fastapi_pytest.executor"
      }
    }
  },
  "executor_kwargs": {
    "app_module": "app.main",
    "test_root_path": "test_output",
    "api_spec_path": "tests/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest/api_spec.yml"
  }
}
```

#### 3. 建立預期輸出檔案
建立 `user_api_post.out`：
```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_當使用者建立新帳號():
    # Test data from Gherkin table
    test_data = {
        "name": "John Doe",
        "email": "john@example.com",
        "age": 30
    }
    
    response = client.post("/api/users", json=test_data)
    
    assert response.status_code == 201
    assert "id" in response.json()
    assert response.json()["name"] == test_data["name"]
```

#### 4. 註冊測試案例
在 `testcases_register.yml` 中加入：
```yaml
testcases:
  fastapi_api_call:
    description: "FastAPI API call test cases"
    path: "tests/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest"
    enabled: true
    test_pattern: "*.json"
```

### 第二步：運行測試 (應該失敗)

```bash
python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases -v
```

**預期輸出：**
```
FAIL: test_all_json_cases (tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator)
fastapi_api_call::user_api_post: No module named 'src.features.executors.python.backend.api_call.codegen.candidates.fastapi_pytest.executor'
```

### 第三步：讓 AI 實作 Executor (Green Phase)

#### 1. 建立 Executor 檔案結構
```bash
mkdir -p src/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest
touch src/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest/executor.py
touch src/features/executors/python/backend/api_call/codegen/candidates/fastapi_pytest/template.j2
```

#### 2. 提供給 AI 的資訊
```markdown
請幫我實作一個 FastAPI + pytest 的 API 調用 executor。

**測試案例：**
[貼上 user_api_post.json 內容]

**預期輸出：**
[貼上 user_api_post.out 內容]

**參考實作：**
- src/features/executors/java/backend/api_call/codegen/candidates/mockmvc_openapi/executor.py
- src/features/executors/java/backend/api_call/codegen/candidates/mockmvc_openapi/template.j2

請實作：
1. executor.py - 主要邏輯
2. template.j2 - Jinja2 模板

需要處理 Gherkin 步驟解析和 Python 測試程式碼生成。
```

#### 3. AI 實作的 executor.py 範例
```python
import asyncio
import os
import yaml
from pathlib import Path
from typing import AsyncGenerator
from jinja2 import Template

from assembly.core import AssemblerMessage, Instruction
from features.executors.commons.codegen.utils import to_template_and_class

async def execute(instruction: Instruction, **kwargs) -> AsyncGenerator[AssemblerMessage, None]:
    yield AssemblerMessage.task_start("開始生成 FastAPI pytest 測試程式碼")
    
    # 解析參數
    app_module = kwargs.get("app_module", "app.main")
    test_root_path = kwargs.get("test_root_path", "test_output")
    api_spec_path = kwargs.get("api_spec_path")
    
    # 解析指令文本
    step_text = instruction.text
    
    # 讀取 API 規格
    with open(api_spec_path, 'r', encoding='utf-8') as f:
        api_spec = yaml.safe_load(f)
    
    # 讀取模板
    template_path = Path(__file__).parent / "template.j2"
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    template = Template(template_content)
    
    # 生成程式碼
    generated_code = template.render(
        app_module=app_module,
        step_text=step_text,
        api_spec=api_spec
    )
    
    # 寫入檔案
    output_dir = Path(test_root_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"test_{step_text.replace(' ', '_').replace(',', '')}.py"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(generated_code)
    
    yield AssemblerMessage.task_end(f"成功生成測試檔案: {output_file}")
```

### 第四步：運行測試 (應該通過)

```bash
python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases -v
```

**預期輸出：**
```
✓ fastapi_api_call::user_api_post: Generated code matches expected output
```

### 第五步：重構和擴展 (Refactor Phase)

1. **新增更多測試案例**
   - GET 請求測試
   - PUT 請求測試
   - DELETE 請求測試
   - 錯誤處理測試

2. **優化 executor 實作**
   - 改善錯誤處理
   - 支援更多 HTTP 方法
   - 支援認證機制

3. **重構模板**
   - 改善程式碼結構
   - 新增更多變數支援

## 🎯 TDD 的優勢

1. **明確的目標**：先定義想要的結果
2. **快速驗證**：自動化測試確保正確性
3. **AI 協作**：讓 AI 專注於實作，人類專注於設計
4. **迭代改進**：透過測試驅動持續優化
5. **品質保證**：每個功能都有對應的測試

## 🚀 總結

這個 TDD 流程讓您可以：
- 🎯 **專注於「什麼」而不是「如何」**
- 🤖 **讓 AI 處理實作細節**
- ✅ **確保程式碼品質**
- 🔄 **快速迭代和改進**

試試看這個流程，您會發現開發新的 executor 變得既簡單又有趣！
