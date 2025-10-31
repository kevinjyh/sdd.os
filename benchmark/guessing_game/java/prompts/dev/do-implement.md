現在我已經在這個專案中，寫了一大堆「測試程式碼」了，（powered by Cucumber Feature File)
請你先仔細閱讀這些 Cucumber feature files (放在 src/test/resources/features)
然後再閱讀這些測試 StepDef 程式碼（放在 src/test/java/tw/waterballsa/bddworkshop/stepdefs 

接著，快、狠、準地實作出對應的 Spring Boot 程式碼
程式碼要良好分層、遵守 Clean Code 和 SOLID 原則

但最重要的事情是，你必須通過所有的測試程式碼。
你每一次執行完實作後，就要主動跑一次 mvn test 看看有沒有所有測試都通過，如果有任何一個測試尚未通過，你就必須從測試報告中查看錯誤，並且再次計劃下一次實作修正，自行 test、自行修 code，直到通過所有測試。

在所有測試通過之前，任何工具使用都不需要經過我的同意，請獨立開發直到通過所有測試才能停止動作。