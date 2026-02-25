# 黃金套利計算 Telegram Bot

## 功能特色

### 1. 引導式輸入流程
當用戶輸入 `/start`，Bot 會依序詢問：
- 📦 黃金重量（兩）
- 💵 台灣買價（NT$/兩）
- 💎 越南賣價（VND/兩）
- 🔄 匯率（1 TWD = ? VND）
- ✈️ 機票費用
- 🏨 住宿費用
- 🍜 餐飲費用
- 🚕 交通費用

### 2. 實戰報告
計算完畢後自動生成完整的【黃金套利實戰報告】，包含：
- 基本資料摘要
- 成本分析
- 收益分析
- 利潤結算（毛利、淨利、投資報酬率）

### 3. 即時修正功能（重點優化）
報告下方提供 Inline Buttons，支援快速修正：
- 📝 修改台買價
- 📝 修改越賣價
- 💰 修改開銷（機票/住宿/餐飲/交通）

**修正邏輯**：
- 點擊按鈕後，只需輸入新數值
- Bot 自動重新計算並**更新原報告訊息**
- 無需重新跑整個問答流程

### 4. 附加功能
- ✈️ 台北/台中/高雄查詢按鈕（連動 Google Flights → 河內）
- 🔄 Flask Keep-alive 伺服器（可用 UptimeRobot 監控）

## 安裝與部署

### 1. 安裝依賴
```bash
pip install -r requirements.txt
```

### 2. 設定環境變數
```bash
export TELEGRAM_TOKEN="你的_Telegram_Bot_Token"
```

或在 Replit/Render 等平台的環境變數中設定：
- Key: `TELEGRAM_TOKEN`
- Value: 你從 [@BotFather](https://t.me/BotFather) 取得的 Token

### 3. 執行程式
```bash
python main.py
```

## 使用說明

### 基本操作
1. 在 Telegram 搜尋你的 Bot
2. 輸入 `/start` 開始計算
3. 依序輸入各項數據
4. 查看完整報告

### 修改數據
1. 點擊報告下方的修改按鈕
2. 輸入新數值
3. 報告自動更新

### 查詢機票
點擊報告下方的航班查詢按鈕，直接開啟 Google Flights

## UptimeRobot 監控設定

1. 前往 [UptimeRobot](https://uptimerobot.com/)
2. 新增監控：
   - Monitor Type: HTTP(s)
   - URL: `https://你的部署網址/`
   - Monitoring Interval: 5 分鐘

Flask 伺服器運行在 Port 8080，會回應 "Telegram Bot is running!"

## 技術架構

- **python-telegram-bot 20.7**：處理 Telegram Bot API
- **ConversationHandler**：管理多步驟對話流程
- **InlineKeyboardButton**：實現互動式按鈕
- **Flask**：提供 HTTP Keep-alive 端點

## 注意事項

1. **Token 安全**：請勿將 Token 寫死在代碼中，務必使用環境變數
2. **數值驗證**：Bot 會驗證輸入數值的合法性
3. **訊息更新**：修改數據時會直接更新原報告，保持聊天記錄簡潔
4. **錯誤處理**：輸入錯誤時會提示重新輸入

## 命令列表

- `/start` - 開始新的計算
- `/cancel` - 取消當前操作

## 問題排解

**Q: Bot 沒有回應？**
- 檢查 TELEGRAM_TOKEN 是否正確設定
- 確認網路連線正常

**Q: 修改後報告沒有更新？**
- 確認原報告訊息仍存在
- 嘗試重新 `/start` 計算

**Q: Keep-alive 無法訪問？**
- 檢查 Port 8080 是否開放
- 確認 Flask 是否正常啟動

## 授權

MIT License
