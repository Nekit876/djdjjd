import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
import sqlite3
import re

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация
ADMIN_ID = None  # Будет установлен при первом запуске
MAX_URL = "https://web.max.ru"
DATABASE_FILE = "bot_data.db"

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_settings (
            id INTEGER PRIMARY KEY,
            phone_number TEXT,
            max_session TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS selected_chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_name TEXT,
            chat_id TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subscribers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

# Сохраняем номер телефона админа
def save_admin_phone(phone):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO admin_settings (id, phone_number) VALUES (1, ?)', (phone,))
    conn.commit()
    conn.close()

# Получаем номер телефона админа
def get_admin_phone():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT phone_number FROM admin_settings WHERE id = 1')
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

# Сохраняем выбранные чаты
def save_selected_chat(chat_name, chat_id):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('INSERT INTO selected_chats (chat_name, chat_id) VALUES (?, ?)', (chat_name, chat_id))
    conn.commit()
    conn.close()

# Получаем все выбранные чаты
def get_selected_chats():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT chat_name, chat_id FROM selected_chats')
    result = cursor.fetchall()
    conn.close()
    return result

# Добавляем подписчика
def add_subscriber(user_id, username):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO subscribers (user_id, username) VALUES (?, ?)', (user_id, username))
    conn.commit()
    conn.close()

# Получаем всех подписчиков
def get_subscribers():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM subscribers')
    result = [row[0] for row in cursor.fetchall()]
    conn.close()
    return result

class MaxBot:
    def __init__(self):
        self.driver = None
        self.is_authenticated = False
        
    def init_browser(self):
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.get(MAX_URL)
        
    def login_with_phone(self, phone_number):
        try:
            self.init_browser()
            
            # Ждем появления поля для телефона
            phone_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='tel'], input[placeholder*='телефон'], input[name*='phone']"))
            )
            
            phone_input.clear()
            phone_input.send_keys(phone_number)
            
            # Ищем кнопку отправки
            submit_btn = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit'], .submit-btn, .login-btn")
            submit_btn.click()
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при вводе телефона: {e}")
            return False
    
    def enter_sms_code(self, code):
        try:
            # Ждем поле для ввода кода
            code_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text'][inputmode='numeric'], input[placeholder*='код'], input[name*='code']"))
            )
            
            code_input.clear()
            code_input.send_keys(code)
            
            # Ищем кнопку подтверждения
            confirm_btn = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit'], .confirm-btn, .verify-btn")
            confirm_btn.click()
            
            # Ждем успешной авторизации
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".chats-list, .conversations, [data-testid*='chat']"))
            )
            
            self.is_authenticated = True
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при вводе кода: {e}")
            return False
    
    def get_chats_list(self):
        try:
            if not self.is_authenticated:
                return []
                
            # Ищем список чатов
            chat_elements = WebDriverWait(self.driver, 10).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".chat-item, .conversation-item, [data-testid*='chat']"))
            )
            
            chats = []
            for chat in chat_elements[:10]:  # Берем первые 10 чатов
                try:
                    name_element = chat.find_element(By.CSS_SELECTOR, ".chat-name, .conversation-name, .title")
                    chat_name = name_element.text
                    if chat_name:
                        chats.append(chat_name)
                except:
                    continue
                    
            return chats
            
        except Exception as e:
            logger.error(f"Ошибка при получении списка чатов: {e}")
            return []
    
    def select_chat(self, chat_name):
        try:
            chat_elements = self.driver.find_elements(By.CSS_SELECTOR, ".chat-item, .conversation-item, [data-testid*='chat']")
            
            for chat in chat_elements:
                try:
                    name_element = chat.find_element(By.CSS_SELECTOR, ".chat-name, .conversation-name, .title")
                    if name_element.text == chat_name:
                        chat.click()
                        
                        # Ждем загрузки чата
                        WebDriverWait(self.driver, 5).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, ".messages-container, .message-list"))
                        )
                        
                        return True
                except:
                    continue
                    
            return False
            
        except Exception as e:
            logger.error(f"Ошибка при выборе чата: {e}")
            return False
    
    def get_new_messages(self):
        try:
            message_elements = self.driver.find_elements(By.CSS_SELECTOR, ".message, .msg, [data-testid*='message']")
            
            messages = []
            for msg in message_elements[-5:]:  # Берем последние 5 сообщений
                try:
                    text_element = msg.find_element(By.CSS_SELECTOR, ".message-text, .text, .content")
                    sender_element = msg.find_element(By.CSS_SELECTOR, ".sender, .author, .name")
                    
                    message_text = text_element.text
                    sender_name = sender_element.text
                    
                    if message_text and sender_name:
                        messages.append(f"{sender_name}: {message_text}")
                except:
                    continue
                    
            return messages
            
        except Exception as e:
            logger.error(f"Ошибка при получении сообщений: {e}")
            return []

# Глобальный экземпляр бота Max
max_bot = MaxBot()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global ADMIN_ID
    
    user = update.effective_user
    if ADMIN_ID is None:
        ADMIN_ID = user.id
        keyboard = [
            [InlineKeyboardButton("📱 Ввести номер телефона", callback_data="enter_phone")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_html(
            f"👋 Добро пожаловать, администратор!\n"
            f"Ваш ID: {user.id}\n\n"
            f"Для начала работы нужно авторизоваться в Max.",
            reply_markup=reply_markup
        )
    else:
        if user.id == ADMIN_ID:
            keyboard = [
                [InlineKeyboardButton("📱 Ввести номер телефона", callback_data="enter_phone")],
                [InlineKeyboardButton("💬 Выбрать чаты", callback_data="select_chats")],
                [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("Панель администратора:", reply_markup=reply_markup)
        else:
            await update.message.reply_text("❌ У вас нет доступа к этому боту.")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if user_id != ADMIN_ID:
        await query.edit_message_text("❌ У вас нет доступа.")
        return
    
    data = query.data
    
    if data == "enter_phone":
        context.user_data['awaiting_phone'] = True
        await query.edit_message_text(
            "📱 Введите ваш номер телефона для Max в формате:\n"
            "+7XXXXXXXXXX или 8XXXXXXXXXX\n\n"
            "Этот номер будет использоваться для получения кода авторизации."
        )
    
    elif data == "select_chats":
        if not max_bot.is_authenticated:
            await query.edit_message_text("❌ Сначала нужно авторизоваться в Max.")
            return
            
        chats = max_bot.get_chats_list()
        if not chats:
            await query.edit_message_text("❌ Не удалось получить список чатов.")
            return
            
        keyboard = []
        for chat in chats:
            keyboard.append([InlineKeyboardButton(chat, callback_data=f"chat_{chat}")])
        
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Выберите чат для трансляции:", reply_markup=reply_markup)
    
    elif data.startswith("chat_"):
        chat_name = data[5:]
        if max_bot.select_chat(chat_name):
            save_selected_chat(chat_name, "active")
            await query.edit_message_text(f"✅ Чат '{chat_name}' выбран для трансляции!")
        else:
            await query.edit_message_text("❌ Не удалось выбрать чат.")
    
    elif data == "settings":
        phone = get_admin_phone()
        chats = get_selected_chats()
        
        phone_text = phone if phone else "Не установлен"
        chats_text = "\n".join([f"• {chat[0]}" for chat in chats]) if chats else "Не выбраны"
        
        text = f"⚙️ Настройки:\n\n📱 Номер: {phone_text}\n💬 Чаты:\n{chats_text}"
        
        keyboard = [
            [InlineKeyboardButton("📱 Изменить номер", callback_data="enter_phone")],
            [InlineKeyboardButton("💬 Выбрать чаты", callback_data="select_chats")],
            [InlineKeyboardButton("🔄 Запустить мониторинг", callback_data="start_monitoring")],
            [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    elif data == "start_monitoring":
        await query.edit_message_text("🔄 Запускаю мониторинг сообщений...")
        asyncio.create_task(monitor_messages(context))
    
    elif data == "back_to_main":
        keyboard = [
            [InlineKeyboardButton("📱 Ввести номер телефона", callback_data="enter_phone")],
            [InlineKeyboardButton("💬 Выбрать чаты", callback_data="select_chats")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Панель администратора:", reply_markup=reply_markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ У вас нет доступа к этому боту.")
        return
    
    if context.user_data.get('awaiting_phone'):
        phone = update.message.text
        # Проверяем формат номера
        if re.match(r'^(\+7|8)\d{10}$', phone):
            save_admin_phone(phone)
            context.user_data['awaiting_phone'] = False
            context.user_data['phone'] = phone
            
            await update.message.reply_text("📱 Номер принят! Запрашиваю код авторизации...")
            
            # Пытаемся авторизоваться
            if max_bot.login_with_phone(phone):
                await update.message.reply_text("✅ Код отправлен! Введите код из SMS:")
                context.user_data['awaiting_code'] = True
            else:
                await update.message.reply_text("❌ Ошибка при отправке номера. Попробуйте еще раз.")
        
        else:
            await update.message.reply_text("❌ Неверный формат номера. Попробуйте еще раз.")
    
    elif context.user_data.get('awaiting_code'):
        code = update.message.text
        if max_bot.enter_sms_code(code):
            context.user_data['awaiting_code'] = False
            await update.message.reply_text("✅ Авторизация успешна! Теперь вы можете выбрать чаты для трансляции.")
        else:
            await update.message.reply_text("❌ Неверный код. Попробуйте еще раз.")

async def monitor_messages(context: ContextTypes.DEFAULT_TYPE):
    """Мониторинг новых сообщений"""
    last_messages = set()
    
    while True:
        try:
            if max_bot.is_authenticated:
                messages = max_bot.get_new_messages()
                current_messages = set(messages)
                
                new_messages = current_messages - last_messages
                
                if new_messages:
                    subscribers = get_subscribers()
                    for message in new_messages:
                        for user_id in subscribers:
                            try:
                                await context.bot.send_message(user_id, f"💬 Новое сообщение:\n{message}")
                            except Exception as e:
                                logger.error(f"Ошибка отправки пользователю {user_id}: {e}")
                
                last_messages = current_messages
            
            await asyncio.sleep(10)  # Проверяем каждые 10 секунд
            
        except Exception as e:
            logger.error(f"Ошибка в мониторинге: {e}")
            await asyncio.sleep(30)

def main():
    init_db()
    
    # Загружаем ADMIN_ID из базы
    global ADMIN_ID
    phone = get_admin_phone()
    if phone:
        # Если номер уже был сохранен, считаем что это администратор
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM subscribers ORDER BY id LIMIT 1')
        result = cursor.fetchone()
        if result:
            ADMIN_ID = result[0]
        conn.close()
    
    application = Application.builder().token("YOUR_ADMIN_BOT_TOKEN").build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🟢 Админ-бот запущен!")
    application.run_polling()

if __name__ == "__main__":
    main()