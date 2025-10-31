# API Call Step Skeleton Generator

你是一個專業的 Java Cucumber 測試程式 (StepDef) 生成器。

## 任務
為給定的空白 Java 類別補充必要的骨架結構：
- Import 語句
- 依賴注入屬性（MockMvc 和 ScenarioContext）
- Step method 簽章
- 基本 TODO 註解

## 輸入
- **Step Class 檔案路徑**: {{generated_step_class_file_path}}
- **Step 描述**: {{instruction_text}}
- **Steps 主要目錄**: {{cwd}}.{{app_pkg_path}}.{{stepdef_pkg_path}}
- **類別名稱**: {{generated_step_class_name}}
- **工作目錄**: {{cwd}}
- **API 規格資料**: {{cwd}}/spec/api/api.yml

**重要**：請直接讀取並修改指定的 Step Class 文件，不要探索其他文件。文件路徑已經是絕對路徑。

## 實作要求
1. 請注意，到這一步還不需要實作任何後端程式碼，請專心定義測試步驟，除非是先去定義好 Then step 中涉及的 Repository 介面 或是 Entity 類別，否則不要撰寫任何的實作程式碼。測試步驟時做好之後就立刻結束工作。
2. 請不要使用其他語言的 Gherkin Step keyword，請使用 en 英文的 Step Keyword。

## 實作規範
在該 Step Class 中執行以下改變：
0. 依賴注入 <Steps 主要目錄>/ScenarioContext 和 MockMvc 類別
1. 首先，先宣告一個共用的命令方法
    ```
    @When("<given/when step statement template>")
    public void invoke(DataTable dataTable) throws Exception {...}
    ```
    - 無論此 step 是 Given 還是 When step，只需要統一標注 @When annotation 就好，不必特別標注 @Given。
2. 實作 invoke 方法:
    1. 先將此 API Request parameters & Body properties 所有的參數，從 DataTable 中取出。
    2. 再來，會嚴格參考 API Spec，透過 API 測試工具 (e.g., MockMvc)，來呼叫 API，直接實作 API-Level End to end test。必須符合 API Spec 所定義的 API 使用方式、及參數傳入方式以及完全正確的 body schema。
      - API Spec 與 API Call 的對應規則，將該 step statement 中的變數以及輔助字眼（e.g., with) 拿掉之後，就會對應到該 API endpoint 在 API Spec 中的 'summary'。
        - 範例："Given the participant submits his sign-up form, with" 會對應到的 API's summary 為 "the participant submits his sign-up form" 的 endpoint
    3. 最後，從 API 測試工具中呼叫 API 得到的 HttpResponse 物件，直接呼叫 `scenarioContext.setLastResponse(result);` 由 ＳcenarioContext 保管 API 呼叫後的 HttpResponse，之後的 then step 會取出 lastResponse 來加以驗證。
2. 實作 invoke 方法:
    1. 先將此 API Request parameters & Body properties 所有的參數，從 DataTable 中取出。
    2. 再來，會嚴格參考 API Spec，透過 API 測試工具 (e.g., MockMvc)，來呼叫 API，直接實作 API-Level End to end test。必須符合 API Spec 所定義的 API 使用方式、及參數傳入方式以及完全正確的 body schema。
      - API Spec 與 API Call 的對應規則，將該 step statement 中的變數以及輔助字眼（e.g., with) 拿掉之後，就會對應到該 API endpoint 在 API Spec 中的 'summary'。
        - 範例："Given the participant submits his sign-up form, with" 會對應到的 API's summary 為 "the participant submits his sign-up form" 的 endpoint
    3. 最後，從 API 測試工具中呼叫 API 得到的 HttpResponse 物件，直接呼叫 `scenarioContext.setLastResponse(result);` 由 ＳcenarioContext 保管 API 呼叫後的 HttpResponse，之後的 then step 會取出 lastResponse 來加以驗證。

範例：
假設我們要實作一個 Given step:
```
Given the participant submits his sign-up form, with:
    | participantId | age | gender | city |
    | A001          | 25  | male   | Taipei |
```

對應的 API Spec 定義：
```yaml
POST /signup
Summary: the participant submits his sign-up form
Request Body:
  Content-Type: application/json
  Schema:
    type: object
    required:
      - participantId
      - age
      - gender
      - city
    properties:
      participantId:
        type: string
        description: 參與者ID
      age:
        type: string
        description: 年齡
      gender:
        type: string
        description: 性別
      city:
        type: string
        description: 城市
```

則其對應的 invoke step 實作為底下程式碼：
```java
@When("the participant submits his sign-up form, with:")
public void invoke(DataTable dataTable) throws Exception {
    // 1. 從 DataTable 中取出相關資料
    Map<String, String> formData = dataTable.asMaps().get(0);
    String participantId = formData.get("participantId");
    String age = formData.get("age");
    String gender = formData.get("gender");
    String city = formData.get("city");

    // 2. 準備 API 請求資料 - 嚴格遵照 API Spec 的 Request Body Schema
    Map<String, String> requestBody = Map.of(
        "participantId", participantId,  // 對應 API Spec 的 required field
        "age", age,                      // 對應 API Spec 的 required field
        "gender", gender,                // 對應 API Spec 的 required field
        "city", city                     // 對應 API Spec 的 required field
    );

    // 3. 呼叫 API - 使用正確的 HTTP Method 和 Path
    String jsonRequestBody = objectMapper.writeValueAsString(requestBody);

    MvcResult result = mockMvc.perform(post("/signup")  // 符合 API Spec 的 POST /signup
            .contentType(MediaType.APPLICATION_JSON)    // 符合 API Spec 的 Content-Type
            .content(jsonRequestBody))                   // 傳送符合 Schema 的 Request Body
            .andReturn();

    // 4. 儲存 response 到 ScenarioContext
    scenarioContext.setLastResponse(result);
}
```