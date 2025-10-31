# Golang 後端 API 呼叫 Executor（godog + httpexpect）

這個 executor 負責產生 Golang 的 API 測試程式碼，使用以下技術堆疊：
- **godog**：Golang 版本的 Cucumber BDD 框架
- **httpexpect**：宣告式 HTTP API 測試函式庫

## 架構設計

### 程式碼產生流程

1. 解析 Gherkin 步驟（格式：`<摘要>, call table:`）
2. 從 OpenAPI 規格檔中找到對應的 API 操作（透過 summary 精確比對）
3. 產生 Go struct 型態的 step definition，內含 httpexpect HTTP 呼叫
4. 支援 GET、POST、PUT、PATCH、DELETE 方法
5. 依據 HTTP 方法處理參數：
   - **GET/DELETE**：使用 query parameters
   - **POST/PUT/PATCH**：使用 request body

### 模板架構

Executor 使用 Jinja2 模板系統產生 step definition 程式碼

## 產生的程式碼結構

每個產生的 step definition 包含：

```go
type Step_<步驟名稱> struct {
    expect *httpexpect.Expect
    ctx    *ScenarioContext
}

func NewStep_<步驟名稱>(expect *httpexpect.Expect, ctx *ScenarioContext) *Step_<步驟名稱>

func (s *Step_<步驟名稱>) Invoke(table *godog.Table) error

func (s *Step_<步驟名稱>) RegisterStep(sc *godog.ScenarioContext)
```

### 檔案命名規則

- Struct 名稱：`Step_<步驟文字>`（例如：`Step_玩家加入遊戲`）
- 檔案名稱：snake_case（例如：`step_玩家加入遊戲.go`）

## 功能特色
支援的 HTTP 方法

| 方法   | 參數來源              | 產生的程式碼                                |
|--------|-----------------------|---------------------------------------------|
| GET    | Query parameters      | `s.expect.GET(path).WithQuery(key, val)`    |
| POST   | Request body          | `s.expect.POST(path).WithJSON(body)`        |
| PUT    | Request body          | `s.expect.PUT(path).WithJSON(body)`         |
| PATCH  | Request body          | `s.expect.PATCH(path).WithJSON(body)`       |
| DELETE | Query/path parameters | `s.expect.DELETE(path).WithQuery(key, val)` |

## 測試框架整合

### 測試案例配置

在 `tests/features/executors/testcases_register.yml` 中註冊：

```yaml
testcases:
  golang_api_call:
    description: "Golang API call related test cases using godog and httpexpect"
    path: "tests/features/executors/golang/backend/api_call/codegen/candidates/godog_httpexpect"
    enabled: true
    test_pattern: "*.json"
```

### 執行 Executor 測試

```bash
# 執行所有 codegen 測試
python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases -v

# 只執行 Golang API call 測試
python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases -v -k golang_api_call
```

### 測試案例結構

```
tests/features/executors/golang/backend/api_call/codegen/candidates/godog_httpexpect/
├── api_call_post.json          # 測試案例定義
├── api_call_post.out           # 預期產生的程式碼
├── api_call_get.json           # GET 測試案例
├── api_call_get.out            # 預期的 GET 程式碼
├── api_call_put.json           # PUT 測試案例
├── api_call_delete.json        # DELETE 測試案例
├── api_call_patch.json         # PATCH 測試案例
├── test_api.yml                # 測試用的 OpenAPI 規格
└── template.j2                 # Step definition 模板
```

## 與 Java MockMVC Executor 的比較

| 特性            | Java MockMVC                     | Golang godog/httpexpect  |
|-----------------|----------------------------------|--------------------------|
| BDD 框架        | Cucumber Java                    | godog                    |
| HTTP 測試函式庫 | Spring MockMVC                   | httpexpect               |
| 語言            | Java                             | Golang                   |
| 類別/結構       | Class with `@Autowired`          | Struct with constructor  |
| HTTP 呼叫       | `MockMvc.perform()`              | `httpexpect.POST()`      |
| DataTable 解析  | `DataTable.asMaps()`             | 手動解析 `godog.Table`   |
| 情境上下文      | `ScenarioContext`（Spring bean） | `ScenarioContext` struct |
| 檔案命名        | PascalCase.java                  | snake_case.go            |
