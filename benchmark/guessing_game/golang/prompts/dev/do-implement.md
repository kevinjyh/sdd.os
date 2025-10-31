現在我已經在這個專案中，寫了一大堆「測試程式碼」了，（powered by Cucumber Feature File）
請你先仔細閱讀這些 Cucumber feature files (放在測試目錄的 features 資料夾)
然後再閱讀這些測試 StepDef 程式碼（放在測試目錄的 stepdefs 或 steps 資料夾）

接著，快、狠、準地實作出對應的 Golang 程式碼
程式碼要良好分層 Clean Architecture、遵守 Clean Code 和 SOLID 原則
使用 Gin 作為 Web 框架、GORM 作為 ORM、SQLite 作為資料庫

專案結構建議：
```
/workspaces/sdd.os/benchmark/guessing_game/golang/src
├── cmd/
│   └── server/          # 應用程式入口點
│       └── main.go
├── internal/
│   ├── entity/          # GORM 實體定義
│   ├── repository/      # 資料存取層
│   ├── service/         # 業務邏輯層
│   └── handler/         # HTTP handlers (Gin)
├── tests/
│   ├── features/        # Cucumber feature files
│   └── stepdefs/        # Step definitions
└── go.mod
```

但最重要的事情是，你必須通過所有的測試程式碼。
你每一次執行完實作後，就要主動跑一次 `go test ./...` 或特定的測試命令，看看有沒有所有測試都通過。
如果有任何一個測試尚未通過，你就必須從測試報告中查看錯誤，並且再次計劃下一次實作修正，自行 test、自行修 code，直到通過所有測試。

在所有測試通過之前，任何工具使用都不需要經過我的同意，請獨立開發直到通過所有測試才能停止動作。

## 技術要點
1. 使用 Gin framework 建立 RESTful API
2. 使用 GORM 操作 SQLite 資料庫（測試使用記憶體模式）
3. Entity struct 使用 GORM tags (`gorm:"column:xxx"`)
4. Repository 負責資料存取，Service 負責業務邏輯
5. Handler 處理 HTTP 請求和回應，使用 Gin 的 context
6. 錯誤處理要完整，HTTP 狀態碼要正確
7. JSON 序列化使用 struct tags (`json:"xxx"`)
8. 資料驗證可使用 `go-playground/validator/v10`

## 測試執行
```bash
# 執行所有測試
go test ./... -v

# 執行特定套件測試
go test ./tests/... -v

# 執行 godog 測試
godog ./tests/features/
```
