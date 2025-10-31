# SDD.os

「規格驅動開發的作業系統」
The operating system of Spec-Driven Development.

SDD.os 將「[可執行規格](https://blog.waterballsa.tw/ai-bdd-2-executable-spec/)」透過 99%~100% 精準度翻譯成對應技術環境的「測試程式碼」，做到「高精度的 AI 全自動化開發」。

## 開發設定

1.  **克隆此儲存庫：**
    ```bash
    git clone <repository_url>
    cd sdd.os
    ```
2.  **創建並激活虛擬環境：**
    ```bash
    # macOS/Linux
    python -m venv .venv
    source .venv/bin/activate
    # Windows PowerShell
    .venv\Scripts\Activate.ps1
    ```
3.  **安裝核心依賴項：**
    ```bash
    python -m pip install -U pip setuptools
    pip install -e ".[dev]"
    ```
4.  **安裝 AI 提供者 SDK：**
    *   **對於 Google Gemini：**
        ```bash
        pip install google-generativeai python-dotenv
        ```
    *   **對於 Claude Code：** (請參閱官方文件以了解安裝)
        ```bash
        # pip install anthropic # 範例，請驗證官方文件
        ```

## 如何使用 SDD.os 來進行「AI 全自動開發」

SDD.os 將「[可執行規格](https://blog.waterballsa.tw/ai-bdd-2-executable-spec/)」透過 99%~100% 精準度翻譯成對應技術環境的「測試程式碼」，做到「高精度的 AI 全自動化開發」。

1.  **設定 AI API 金鑰：**
    *   **對於 Google Gemini：** 從 Google AI Studio 獲取 `GEMINI_API_KEY`。在您的 shell 中將其設定為環境變數：
        ```bash
        # macOS/Linux
        export GEMINI_API_KEY="您的_GEMINI_API_金鑰"
        # Windows CMD
        set GEMINI_API_KEY="您的_GEMINI_API_金鑰"
        ```
        或者，您可以將 `GEMINI_API_KEY="您的_GEMINI_API_金鑰"` 放在專案根目錄的 `.env` 檔案中。
    *   **對於 Claude Code：** 請參閱其官方文件以了解 API 金鑰設定。

2. **準備 ISA 配置以及規格文件:**
    # TODO

3.  **運行 SDD 自動開發系統：**
    *   執行 `sdd/cli.py` 腳本，指定您的工作目錄、AI 提供者、模型和適當的測試運行器腳本。
    *   **對於 Python Pytest 專案：**
        ```bash
        python src/sdd/cli.py --cwd . \
            --ai-provider "Google Gemini" \
            --model-key "GEMINI_2_5_FLASH" \
            --test-runner-path src/sdd/scripts/verify_python_pytest.sh
        ```
    *   **對於 Maven 專案：**
        ```bash
        python src/sdd/cli.py --cwd . \
            --ai-provider "Google Gemini" \
            --model-key "GEMINI_2_5_FLASH" \
            --test-runner-path src/sdd/scripts/verify_mvn.sh
        ```
    *   系統將迭代，使用 AI 實作程式碼並運行測試，直到所有測試通過或達到最大嘗試次數。

## 運行測試（手動驗證）

要手動運行專案的單元測試（例如，SDD.OS 框架本身）：

```bash
python -m unittest discover -s tests -p "test_*.py" -t .
```

## LICENSE

此原始碼雖然即將在明年會開源，但是在開源之前，此原始碼仍受版權保護，請尊重版權，請勿分享和公開此原始碼給非 Repository 成員，僅可在個人專案中使用，請勿在企業中商用。
© 2025 水球球特務有限公司版權所有。
