import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import sqlite3

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_FILE = "bot_data.db"

def add_subscriber(user_id, username):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO subscribers (user_id, username) VALUES (?, ?)', (user_id, username))
    conn.commit()
    conn.close()

def remove_subscriber(user_id):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM subscribers WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

def is_subscribed(user_id):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM subscribers WHERE user_id = ?', (user_id,))
    result = cursor.fetchone() is not None
    conn.close()
    return result

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    username = user.username or user.first_name
    
    if is_subscribed(user.id):
        keyboard = [[InlineKeyboardButton("❌ Отписаться", callback_data="unsubscribe")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_html(
            f"👋 Привет, {user.mention_html()}!\n"
            f"Вы уже подписаны на получение сообщений.",
            reply_markup=reply_markup
        )
    else:
        keyboard = [[InlineKeyboardButton("✅ Подписаться", callback_data="subscribe")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_html(
            f"👋 Привет, {user.mention_html()}!\n\n"
            f"Это бот для получения трансляции сообщений из Max.\n"
            f"Нажмите кнопку ниже чтобы начать получать сообщения.",
            reply_markup=reply_markup
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    username = user.username or user.first_name
    
    if query.data == "subscribe":
        add_subscriber(user.id, username)
        keyboard = [[InlineKeyboardButton("❌ Отписаться", callback_data="unsubscribe")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "✅ Вы подписались на получение сообщений!\n"
            "Теперь вы будете получать все новые сообщения из выбранных чатов Max."
        )
    
    elif query.data == "unsubscribe":
        remove_subscriber(user.id)
        keyboard = [[InlineKeyboardButton("✅ Подписаться", callback_data="subscribe")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "❌ Вы отписались от рассылки.\n"
            "Чтобы снова получать сообщения, нажмите кнопку ниже."
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Помощь:\n\n"
        "Этот бот транслирует сообщения из выбранных чатов Max.\n\n"
        "Команды:\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать эту справку\n\n"
        "Для управления подпиской используйте кнопки в меню."
    )

def main():
    application = Application.builder().token("YOUR_USER_BOT_TOKEN").build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    print("🟢 Пользовательский бот запущен!")
    application.run_polling()

if __name__ == "__main__":
    main()