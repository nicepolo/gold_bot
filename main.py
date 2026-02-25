import os
import logging
from datetime import datetime
from threading import Thread
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

# 設定日誌
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# 會話狀態
(WEIGHT, TW_BUY, VN_SELL, EXCHANGE_RATE, FLIGHT, 
 ACCOMMODATION, FOOD, TRANSPORT, WAITING_UPDATE) = range(9)

# Flask Keep-alive 伺服器
app = Flask(__name__)

@app.route('/')
def home():
    return "Telegram Bot is running!"

def run_flask():
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)

# 計算利潤函數
def calculate_profit(data):
    """計算黃金套利利潤"""
    weight = data['weight']
    tw_buy = data['tw_buy']
    vn_sell = data['vn_sell']
    exchange_rate = data['exchange_rate']
    flight = data['flight']
    accommodation = data['accommodation']
    food = data['food']
    transport = data['transport']
    
    # 台灣購買成本
    tw_cost = weight * tw_buy
    
    # 越南售出收益（越南盾轉台幣）
    vn_revenue_vnd = weight * vn_sell
    vn_revenue_twd = vn_revenue_vnd / exchange_rate
    
    # 總開銷
    total_expense = flight + accommodation + food + transport
    
    # 淨利潤
    gross_profit = vn_revenue_twd - tw_cost
    net_profit = gross_profit - total_expense
    
    # 報酬率
    roi = (net_profit / (tw_cost + total_expense)) * 100 if (tw_cost + total_expense) > 0 else 0
    
    return {
        'tw_cost': tw_cost,
        'vn_revenue_vnd': vn_revenue_vnd,
        'vn_revenue_twd': vn_revenue_twd,
        'total_expense': total_expense,
        'gross_profit': gross_profit,
        'net_profit': net_profit,
        'roi': roi
    }

def generate_report(data, result):
    """生成實戰報告"""
    report = f"""
╔═══════════════════════════════╗
   💰 黃金套利實戰報告 💰
╚═══════════════════════════════╝

📊 【基本資料】
━━━━━━━━━━━━━━━━━━━━━━━━━━
🔸 黃金重量：{data['weight']:.2f} 兩
🔸 台灣買價：NT$ {data['tw_buy']:,.0f} / 兩
🔸 越南賣價：{data['vn_sell']:,.0f} VND / 兩
🔸 匯率：1 TWD = {data['exchange_rate']:.2f} VND

💵 【成本分析】
━━━━━━━━━━━━━━━━━━━━━━━━━━
💳 台灣購金成本：NT$ {result['tw_cost']:,.0f}
✈️ 機票費用：NT$ {data['flight']:,.0f}
🏨 住宿費用：NT$ {data['accommodation']:,.0f}
🍜 餐飲費用：NT$ {data['food']:,.0f}
🚕 交通費用：NT$ {data['transport']:,.0f}
➖➖➖➖➖➖➖➖➖➖➖➖➖➖
📌 總開銷：NT$ {result['total_expense']:,.0f}

💎 【收益分析】
━━━━━━━━━━━━━━━━━━━━━━━━━━
🇻🇳 越南售出（越南盾）：{result['vn_revenue_vnd']:,.0f} VND
🇹🇼 換算台幣：NT$ {result['vn_revenue_twd']:,.0f}

📈 【利潤結算】
━━━━━━━━━━━━━━━━━━━━━━━━━━
💹 毛利潤：NT$ {result['gross_profit']:,.0f}
🎯 淨利潤：NT$ {result['net_profit']:,.0f}
📊 投資報酬率：{result['roi']:.2f}%

{'🎉 恭喜！此趟套利有利可圖！' if result['net_profit'] > 0 else '⚠️ 注意：此趟可能虧損，請謹慎評估！'}

⏰ 報告時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    return report

def create_main_keyboard():
    """創建主要操作按鈕"""
    keyboard = [
        [
            InlineKeyboardButton("📝 修改台買價", callback_data="edit_tw_buy"),
            InlineKeyboardButton("📝 修改越賣價", callback_data="edit_vn_sell")
        ],
        [
            InlineKeyboardButton("💰 修改開銷", callback_data="edit_expense")
        ],
        [
            InlineKeyboardButton("✈️ 台北查詢", url="https://www.google.com/travel/flights?q=Flights%20to%20Hanoi%20from%20Taipei"),
            InlineKeyboardButton("✈️ 台中查詢", url="https://www.google.com/travel/flights?q=Flights%20to%20Hanoi%20from%20Taichung")
        ],
        [
            InlineKeyboardButton("✈️ 高雄查詢", url="https://www.google.com/travel/flights?q=Flights%20to%20Hanoi%20from%20Kaohsiung")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def create_expense_keyboard():
    """創建開銷修改按鈕"""
    keyboard = [
        [
            InlineKeyboardButton("✈️ 修改機票", callback_data="edit_flight"),
            InlineKeyboardButton("🏨 修改住宿", callback_data="edit_accommodation")
        ],
        [
            InlineKeyboardButton("🍜 修改餐飲", callback_data="edit_food"),
            InlineKeyboardButton("🚕 修改交通", callback_data="edit_transport")
        ],
        [
            InlineKeyboardButton("◀️ 返回主選單", callback_data="back_to_main")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# 開始對話
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """處理 /start 命令"""
    context.user_data.clear()
    await update.message.reply_text(
        "🎯 歡迎使用黃金套利計算機！\n\n"
        "請依序輸入以下資料，我將為您計算套利利潤。\n\n"
        "📦 請輸入黃金重量（單位：兩）："
    )
    return WEIGHT

# 接收重量
async def receive_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        weight = float(update.message.text)
        if weight <= 0:
            await update.message.reply_text("❌ 重量必須大於 0，請重新輸入：")
            return WEIGHT
        
        context.user_data['weight'] = weight
        await update.message.reply_text(
            f"✅ 重量：{weight} 兩\n\n"
            "💵 請輸入台灣買價（單位：NT$/兩）："
        )
        return TW_BUY
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return WEIGHT

# 接收台灣買價
async def receive_tw_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        tw_buy = float(update.message.text)
        if tw_buy <= 0:
            await update.message.reply_text("❌ 價格必須大於 0，請重新輸入：")
            return TW_BUY
        
        context.user_data['tw_buy'] = tw_buy
        await update.message.reply_text(
            f"✅ 台灣買價：NT$ {tw_buy:,.0f} / 兩\n\n"
            "💎 請輸入越南賣價（單位：VND/兩）："
        )
        return VN_SELL
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return TW_BUY

# 接收越南賣價
async def receive_vn_sell(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        vn_sell = float(update.message.text)
        if vn_sell <= 0:
            await update.message.reply_text("❌ 價格必須大於 0，請重新輸入：")
            return VN_SELL
        
        context.user_data['vn_sell'] = vn_sell
        await update.message.reply_text(
            f"✅ 越南賣價：{vn_sell:,.0f} VND / 兩\n\n"
            "🔄 請輸入匯率（1 TWD = ? VND）："
        )
        return EXCHANGE_RATE
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return VN_SELL

# 接收匯率
async def receive_exchange_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        exchange_rate = float(update.message.text)
        if exchange_rate <= 0:
            await update.message.reply_text("❌ 匯率必須大於 0，請重新輸入：")
            return EXCHANGE_RATE
        
        context.user_data['exchange_rate'] = exchange_rate
        await update.message.reply_text(
            f"✅ 匯率：1 TWD = {exchange_rate} VND\n\n"
            "✈️ 請輸入機票費用（單位：NT$）："
        )
        return FLIGHT
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return EXCHANGE_RATE

# 接收機票費用
async def receive_flight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        flight = float(update.message.text)
        if flight < 0:
            await update.message.reply_text("❌ 費用不能為負數，請重新輸入：")
            return FLIGHT
        
        context.user_data['flight'] = flight
        await update.message.reply_text(
            f"✅ 機票：NT$ {flight:,.0f}\n\n"
            "🏨 請輸入住宿費用（單位：NT$）："
        )
        return ACCOMMODATION
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return FLIGHT

# 接收住宿費用
async def receive_accommodation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        accommodation = float(update.message.text)
        if accommodation < 0:
            await update.message.reply_text("❌ 費用不能為負數，請重新輸入：")
            return ACCOMMODATION
        
        context.user_data['accommodation'] = accommodation
        await update.message.reply_text(
            f"✅ 住宿：NT$ {accommodation:,.0f}\n\n"
            "🍜 請輸入餐飲費用（單位：NT$）："
        )
        return FOOD
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return ACCOMMODATION

# 接收餐飲費用
async def receive_food(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        food = float(update.message.text)
        if food < 0:
            await update.message.reply_text("❌ 費用不能為負數，請重新輸入：")
            return FOOD
        
        context.user_data['food'] = food
        await update.message.reply_text(
            f"✅ 餐飲：NT$ {food:,.0f}\n\n"
            "🚕 請輸入交通費用（單位：NT$）："
        )
        return TRANSPORT
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return FOOD

# 接收交通費用並生成報告
async def receive_transport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        transport = float(update.message.text)
        if transport < 0:
            await update.message.reply_text("❌ 費用不能為負數，請重新輸入：")
            return TRANSPORT
        
        context.user_data['transport'] = transport
        
        # 計算利潤
        result = calculate_profit(context.user_data)
        context.user_data['result'] = result
        
        # 生成報告
        report = generate_report(context.user_data, result)
        
        # 發送報告並保存訊息 ID
        message = await update.message.reply_text(
            report,
            reply_markup=create_main_keyboard()
        )
        context.user_data['report_message_id'] = message.message_id
        context.user_data['report_chat_id'] = message.chat_id
        
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return TRANSPORT

# 處理按鈕點擊
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    callback_data = query.data
    
    # 修改台買價
    if callback_data == "edit_tw_buy":
        await query.message.reply_text("💵 請輸入新的台灣買價（NT$/兩）：")
        context.user_data['editing'] = 'tw_buy'
        return WAITING_UPDATE
    
    # 修改越賣價
    elif callback_data == "edit_vn_sell":
        await query.message.reply_text("💎 請輸入新的越南賣價（VND/兩）：")
        context.user_data['editing'] = 'vn_sell'
        return WAITING_UPDATE
    
    # 修改開銷選單
    elif callback_data == "edit_expense":
        await query.edit_message_reply_markup(reply_markup=create_expense_keyboard())
        return ConversationHandler.END
    
    # 修改機票
    elif callback_data == "edit_flight":
        await query.message.reply_text("✈️ 請輸入新的機票費用（NT$）：")
        context.user_data['editing'] = 'flight'
        return WAITING_UPDATE
    
    # 修改住宿
    elif callback_data == "edit_accommodation":
        await query.message.reply_text("🏨 請輸入新的住宿費用（NT$）：")
        context.user_data['editing'] = 'accommodation'
        return WAITING_UPDATE
    
    # 修改餐飲
    elif callback_data == "edit_food":
        await query.message.reply_text("🍜 請輸入新的餐飲費用（NT$）：")
        context.user_data['editing'] = 'food'
        return WAITING_UPDATE
    
    # 修改交通
    elif callback_data == "edit_transport":
        await query.message.reply_text("🚕 請輸入新的交通費用（NT$）：")
        context.user_data['editing'] = 'transport'
        return WAITING_UPDATE
    
    # 返回主選單
    elif callback_data == "back_to_main":
        await query.edit_message_reply_markup(reply_markup=create_main_keyboard())
        return ConversationHandler.END
    
    return ConversationHandler.END

# 處理更新數值
async def receive_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        new_value = float(update.message.text)
        editing_field = context.user_data.get('editing')
        
        if not editing_field:
            return ConversationHandler.END
        
        # 驗證數值
        if new_value < 0:
            await update.message.reply_text("❌ 數值不能為負數，請重新輸入：")
            return WAITING_UPDATE
        
        if editing_field in ['tw_buy', 'vn_sell'] and new_value <= 0:
            await update.message.reply_text("❌ 價格必須大於 0，請重新輸入：")
            return WAITING_UPDATE
        
        # 更新數值
        context.user_data[editing_field] = new_value
        
        # 重新計算
        result = calculate_profit(context.user_data)
        context.user_data['result'] = result
        
        # 生成新報告
        report = generate_report(context.user_data, result)
        
        # 更新原始訊息
        try:
            await context.bot.edit_message_text(
                chat_id=context.user_data['report_chat_id'],
                message_id=context.user_data['report_message_id'],
                text=report,
                reply_markup=create_main_keyboard()
            )
            await update.message.reply_text("✅ 報告已更新！")
        except Exception as e:
            logger.error(f"更新訊息失敗：{e}")
            await update.message.reply_text("❌ 更新失敗，請重新開始 /start")
        
        # 清除編輯狀態
        context.user_data.pop('editing', None)
        
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ 請輸入有效的數字：")
        return WAITING_UPDATE

# 取消對話
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ 操作已取消。\n如需重新開始，請輸入 /start"
    )
    return ConversationHandler.END

def main():
    """主程式"""
    # 啟動 Flask Keep-alive
    flask_thread = Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    logger.info("Flask Keep-alive 已啟動")
    
    # 取得 Token
    token = os.environ.get('TELEGRAM_TOKEN')
    if not token:
        logger.error("未設定 TELEGRAM_TOKEN 環境變數")
        return
    
    # 建立 Application
    application = Application.builder().token(token).build()
    
    # 對話處理器
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            WEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_weight)],
            TW_BUY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_tw_buy)],
            VN_SELL: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_vn_sell)],
            EXCHANGE_RATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_exchange_rate)],
            FLIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_flight)],
            ACCOMMODATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_accommodation)],
            FOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_food)],
            TRANSPORT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_transport)],
            WAITING_UPDATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_update)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
        allow_reentry=True
    )
    
    # 註冊處理器
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # 啟動 Bot
    logger.info("Telegram Bot 已啟動")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
