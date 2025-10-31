Feature: 特務查詢
  透過密碼查詢特務

  Rule: 密碼正確，回傳特務資料
    # - 姓名
    # - 電子郵件
    # - 暱稱
    # - 職位
    # - 密碼
    Example: 資料齊全
        When 註冊一名特務, call table:
          | name | email | nickname | position | password |
          | 王大明 | wang@example.tw | 大明 | 特務 | 123456 |
        Then 操作成功, with:
        | id |
        | 1 |
        And 存在一個特務, with:
          | id | name   | email        | nickname | position | password   |
          |  1 | 王大明 | wang@example.tw | 大明 | 特務 | 123456 |

    Scenario Outline: 資料不齊全 -> 失敗
        When 註冊一名特務, call table:
          | name | email | nickname | position | password |
          | {name} |  {email} | {nickname} | {position} | {password} |
        Then 操作失敗

        Examples:
          | name | email | nickname | position | password |
          |  | wang@example.tw | 大明 | 特務 | 123456 |
          | 王大明 |  | 大明 | 特務 | 123456 |
          | 王大明 | wang@example.tw |  | 特務 | 123456 |
          | 王大明 | wang@example.tw | 大明 |  | 123456 |
          | 王大明 | wang@example.tw | 大明 | 特務 |  |




