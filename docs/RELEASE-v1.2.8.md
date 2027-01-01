# Research Hub v1.2.8

**桌面版**：下載安裝檔就能用，不需要安裝 Python，也不會出現黑色命令視窗。本版也包含 v1.2.7 的申論題型、評分標準、模擬試卷、45 題範例題庫與新圖標。

## 下載
| 系統 | 檔案 |
|---|---|
| Windows | `Research-Hub-Setup-1.2.8.exe`：雙擊安裝，可選安裝位置，會建立桌面與開始選單捷徑 |
| macOS（Apple 晶片） | `Research-Hub-1.2.8-arm64.dmg` |
| Linux | `Research-Hub-1.2.8-x86_64.AppImage` |

安裝檔會在發佈後約 10–20 分鐘自動出現在本頁下方（Assets）。

從 `start.cmd` 版本改用桌面版：資料位置相同（`~/ResearchHub`），原本的資料會直接沿用。兩者請不要同時開啟。

## 修正
- Windows 上沒有安裝 Office 時，下載的 Word、PowerPoint 檔案類型判斷錯誤。
- Windows 上匯入參考資料夾的檔案時，同一個檔案用不同寫法的路徑會找不到。

## 使用前請注意
- 安裝檔沒有數位簽章。Windows 出現「Windows 已保護您的電腦」時，按「其他資訊」→「仍要執行」；macOS 第一次請在應用程式上按右鍵 →「打開」。
- 桌面版第一次開啟需要幾秒解壓內建的服務，防毒軟體掃描時會更久。
