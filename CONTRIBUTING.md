
# 守則

- 短期內，本開源專案在開源前後時間，都只會推廣於台灣社群當地，因此請自在地使用「中文」來在 Github / Git 上進行任何交流或是版本紀錄。

## Coding Style

- 不過在程式中，一律使用英文註解。

# 目前歡迎底下類型的原始碼貢獻

1. Enhancement：優化程式碼、機制或流程，任何細微的優化都好，但是要提供參考來佐證優化。
2. Document：針對一些比較複雜的程式部分，撰寫「剛剛好」（請勿完全聽信於 AI）的註解或是文件量。
3. Debug：針對 Issues 列表中的 Bug 類型錯誤，或是尚未被張貼的 Bug 先提出「Bug 重現」再提出「解法」，如果可以請撰寫測試來先佐證 Bug 重現，再以通過測試為論據進行貢獻。
4. 實作新的 CodeGen Executor：為最顯著的貢獻，針對不同的 Tech Stack 貢獻不同的 Executor 實作。請參考 「CodeGen Executor 實作指導」。

## CodeGen Executor 實作指導

### 資料夾命名規範

實作新的 Executor 時，請依照以下命名格式建立資料夾結構：

```
src/features/executors/<language>/<solution_domain>/<instruction_type>/codegen/candidates/<tech_stack>/
```

#### 目錄結構說明

- **`<language>`**: 程式語言 (例如：`java`, `python`, `typescript`)
- **`<solution_domain>`**: 解決方案領域 (例如：`backend`, `frontend`, `mobile`)  
- **`<instruction_type>`**: 在可執行規格中，該 Step 的指令類型 (例如：`api_call`, `validator`, `entity_setup`)
- **`<tech_stack>`**: 技術棧作為套件名稱 (例如：`mockmvc_openapi`, `springjpa_pojo`, `fastapi_pytest`)

#### 現有範例參考

目前已實作的 Executor 可作為參考：

```
src/features/executors/java/backend/
├── api_call/codegen/candidates/mockmvc_openapi/
│   ├── executor.py      # 主要的 executor 邏輯
│   └── template.j2      # Jinja2 模板檔案
└── validator/codegen/candidates/springjpa_pojo/
    ├── executor.py      # 主要的 executor 邏輯  
    └── template.j2      # Jinja2 模板檔案
```

### Executor 實作步驟

1. **建立資料夾結構**
   ```bash
   mkdir -p src/features/executors/<language>/<solution_domain>/<指令類型>/codegen/candidates/<tech_stack>
   ```

2. **Executor 實作規範**
   - 必須實作 `async def execute(instruction: Instruction, **kwargs)` 函數
   - 函數必須回傳 `AsyncGenerator[AssemblerMessage, None]`
   - 使用 `AssemblerMessage` 來回報執行狀態和結果


### 新增測試案例

若要貢獻 Executor 請務必使用 TDD 流程貢獻

在對應的測試目錄下新增測試案例：

```
tests/features/executors/<language>/<solution_domain>/<instruction_type>/codegen/candidates/<tech_stack>/
```

測試檔案應包含：
- 輸入規格檔案 (`.yml`, `.json`)
- 預期你的輸出檔案 (`.out`)

### 測試案例結構

每個測試案例包含兩個檔案：
```
tests/features/executors/<language>/<solution_domain>/<instruction_type>/codegen/candidates/<tech_stack>/
├── <case_name>.json    # 測試案例定義
└── <case_name>.out     # 預期輸出程式碼
```

#### 運行測試 (應該失敗)
```bash
python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases -v
```