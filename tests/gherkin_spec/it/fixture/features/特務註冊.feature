Feature: 特務註冊
  註冊一名特務到系統中

  Rule: 特務註冊只需要給予以下資料：
    # - name
    # - email
    # - nickname
    # - position
    # - password

    Example: 資料齊全
      When 註冊一名特務, call table:
        | name   | email        | nickname | position | password   |
        | 王大明 | wang@example.tw | 大明 | 特務 | 123456 |
      Then 操作成功, with:
        | id |
        | 1 |
      And 存在一個特務, with:
        | id | name   | email        | nickname | position | password   |
        |  1 | 王大明 | wang@example.tw | 大明 | 特務 | 123456 |

  Rule: 姓名長度必須為 2 到 10 個字
    Scenario Outline: 長度不正確
      When 註冊一名特務, call table:
        | name   | email        | nickname | position | password   |
        | {name} | wang@example.tw | 大明 | 特務 | 123456 |
      Then 操作失敗

      Examples:
        | name | email | nickname | position | password |
        | 王 | wang@example.tw | 大明 | 特務 | 123456 |
        | 一二三四五六七八九十一 | wang@example.tw | 大明 | 特務 | 123456 |

  Rule: 電子郵件格式必須正確
    Scenario Outline: 電子郵件格式錯誤
      When 註冊一名特務, call table:
        | name   | email      | nickname | position     | password       |
        | 王大明 | <email>   | 大明 | 成長駭客 | Aa1234!@   |
      Then 操作失敗

      Examples:
        | email       |
        | plainaddress   |
        | @missingdomain |
        | missing@.com   |
        | missing.@com   |
        | wang@.com      |
        | wang@com       |
        | wang..@com.tw  |

  Rule: 暱稱長度必須為 2 到 10 個字
    Scenario Outline: 暱稱長度不正確
      When 註冊一名特務, call table:
        | name   | email        | nickname   | position     | password       |
        | 王大明 | wang@example.tw | <nickname> | 成長駭客 | Aa1234!@   |
      Then 操作失敗

      Examples:
        | nickname               |
        | 王                 |
        | 一二三四五六七八九十一 |

  Rule: 職位必須為 成長駭客、技術駭客、管理者 其中之一
    Scenario Outline: 職位不正確
      When 註冊一名特務, call table:
        | name   | email        | nickname | position   | password       |
        | 王大明 | wang@example.tw | 大明 | <position> | Aa1234!@   |
      Then 操作失敗

      Examples:
        | position     |
        | 特務     |
        | 工程師   |
        | 設計師   |
        | 產品經理 |
        | 業務     |

  Rule: 密碼長度必須為 6 到 10 個字，且必須包含至少一個數字、一個大寫字母、一個小寫字母、一個特殊字符
    Scenario Outline: 密碼格式不正確
      When 註冊一名特務, call table:
        | name   | email        | nickname | position     | password   |
        | 王大明 | wang@example.tw | 大明 | 成長駭客 | <password> |
      Then 操作失敗

      Examples:
        | password              |
        | Aa1!              |
        | Aa1234567890!@    |
        | abcdef!@          |
        | ABCDEF!@          |
        | Abcdef12          |
        | Abcdef!@          |
