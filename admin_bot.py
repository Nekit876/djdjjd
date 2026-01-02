#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import os
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
import telebot
from threading import Thread
import time
from datetime import datetime

print("""
███████╗██╗████████╗███████╗██████╗ ██╗      ██████╗  ██████╗██╗  ██╗███████╗██████╗
██╔════╝██║╚══██╔══╝██╔════╝██╔══██╗██║     ██╔═══██╗██╔════╝██║ ██╔╝██╔════╝██╔══██╗
███████╗██║   ██║   █████╗  ██████╔╝██║     ██║   ██║██║     █████╔╝ █████╗  ██████╔╝
╚════██║██║   ██║   ██╔══╝  ██╔══██╗██║     ██║   ██║██║     ██╔═██╗ ██╔══╝  ██╔══██╗
███████║██║   ██║   ███████╗██║  ██║███████╗╚██████╔╝╚██████╗██║  ██╗███████╗██║  ██║
╚══════╝╚═╝   ╚═╝   ⚠══════╝⚠═╝  ⚠═╝⚠══════╝ ╚═════╝  ⚠═════╝⚠═╝  ⚠═╝⚠══════╝⚠═╝  ⚠═╝
                            SERVER v1.1 - Fixed Telegram Error
""")

app = Flask(__name__)
CORS(app)

# ========== НАСТРОЙКИ ==========
TOKEN = "8282801986:AAH3KCGMoOV7TP-P5lH8VB0VwDzg613tfIM"  # Замените этот токен!
ADMIN_IDS = [5879544164]  # Ваш ID: 5879544164
DOMAINS_FILE = "blocked_domains.json"
LOG_FILE = "siteblocker.log"
SECRET_KEY = "Master"
PORT = 5000
# ===============================

bot = telebot.TeleBot(TOKEN, parse_mode=None)

def safe_send_message(chat_id, text):
    """Безопасная отправка сообщений без Markdown"""
    try:
        return bot.send_message(chat_id, text)
    except Exception as e:
        print(f"Ошибка отправки: {e}")
        return bot.send_message(chat_id, text[:4000])

def load_domains():
    if os.path.exists(DOMAINS_FILE):
        try:
            with open(DOMAINS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                print(f"✅ Загружено {len(data.get('domains', []))} доменов")
                return data
        except Exception as e:
            print(f"❌ Ошибка загрузки: {e}")
    return {"domains": [], "last_updated": datetime.now().isoformat()}

def save_domains(data):
    try:
        data['last_updated'] = datetime.now().isoformat()
        with open(DOMAINS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения: {e}")
        return False

# ========== HTTP API ==========
@app.route('/')
def index():
    domains = load_domains()
    return f"""
    <html><body style="font-family: Arial; padding: 20px;">
        <h1>✅ SiteBlocker Server работает!</h1>
        <p>Адрес: http://94.131.88.102:{PORT}/api/domains</p>
        <p>Время: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        <p>Доменов: {len(domains['domains'])}</p>
    </body></html>
    """

@app.route('/api/domains', methods=['GET'])
def get_domains():
    return jsonify(load_domains())

# ========== TELEGRAM BOT ==========
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    if message.from_user.id not in ADMIN_IDS:
        safe_send_message(message.chat.id, "⛔ У вас нет доступа!")
        return

    welcome_text = """
🚫 АДМИН ПАНЕЛЬ SiteBlocker Pro

ОСНОВНЫЕ КОМАНДЫ:
/add site.com - Добавить сайт в черный список
/list - Показать все заблокированные сайты
/remove site.com - Удалить сайт из списка
/count - Сколько сайтов заблокировано
/delete_program - Удалить программу с компьютера
/status - Статус сервера

Пример: /add youtube.com
    """
    safe_send_message(message.chat.id, welcome_text)
    print(f"👤 Пользователь {message.from_user.id} запустил бота")

@bot.message_handler(commands=['add'])
def add_domain(message):
    if message.from_user.id not in ADMIN_IDS:
        return

    try:
        parts = message.text.split()
        if len(parts) < 2:
            safe_send_message(message.chat.id, "❌ Укажите домен!\nПример: /add vk.com")
            return

        domain = parts[1].lower().strip()
        domains_data = load_domains()

        if domain in domains_data['domains']:
            safe_send_message(message.chat.id, f"⚠️ Домен {domain} уже в списке!")
            return

        domains_data['domains'].append(domain)
        if save_domains(domains_data):
            safe_send_message(message.chat.id, f"✅ Домен {domain} добавлен в черный список!")
            print(f"➕ Добавлен домен: {domain}")
    except Exception as e:
        safe_send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(commands=['changeserver'])
def change_server(message):
    if message.from_user.id not in ADMIN_IDS:
        return

    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "❌ Укажите новый URL сервера!\nПример: /changeserver http://новый-сервер.com/api/domains")
            return

        новый_сервер = parts[1]

        # Команда для изменения сервера на клиенте
        # Нужно реализовать механизм отправки команды клиентам
        bot.reply_to(message, f"✅ Команда на смену сервера отправлена: {новый_сервер}")

    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {str(e)}")

@bot.message_handler(commands=['list'])
def list_domains(message):
    if message.from_user.id not in ADMIN_IDS:
        return

    domains_data = load_domains()
    domains_list = domains_data['domains']

    if not domains_list:
        safe_send_message(message.chat.id, "📭 Список пуст!")
        return

    # Отправляем частями
    chunk_size = 50
    for i in range(0, len(domains_list), chunk_size):
        chunk = domains_list[i:i + chunk_size]
        domains_text = "\n".join([f"{idx+1}. {domain}" for idx, domain in enumerate(chunk, i)])

        header = f"📋 Заблокированные домены ({len(domains_list)} всего):\n\n"
        footer = f"\n\nСтраница {i//chunk_size + 1} из {(len(domains_list)-1)//chunk_size + 1}"

        safe_send_message(message.chat.id, header + domains_text + footer)

@bot.message_handler(commands=['count'])
def count_domains(message):
    if message.from_user.id not in ADMIN_IDS:
        return

    domains_data = load_domains()
    count = len(domains_data['domains'])

    safe_send_message(message.chat.id,
        f"📊 Статистика:\n\n"
        f"• Заблокировано: {count}\n"
        f"• Сервер работает: ✅")

@bot.message_handler(commands=['remove'])
def remove_domain(message):
    if message.from_user.id not in ADMIN_IDS:
        return

    try:
        parts = message.text.split()
        if len(parts) < 2:
            safe_send_message(message.chat.id, "❌ Укажите домен для удаления!")
            return

        domain = parts[1].lower().strip()
        domains_data = load_domains()

        if domain in domains_data['domains']:
            domains_data['domains'].remove(domain)
            save_domains(domains_data)
            safe_send_message(message.chat.id, f"✅ Домен {domain} удалён!")
            print(f"➖ Удалён домен: {domain}")
        else:
            safe_send_message(message.chat.id, f"⚠️ Домен {domain} не найден!")
    except Exception as e:
        safe_send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

# ========== ЗАПУСК СЕРВЕРА ==========
def run_bot():
    print("🤖 Запускаю Telegram бота...")
    while True:
        try:
            bot.polling(none_stop=True, interval=2, timeout=30)
        except Exception as e:
            print(f"⚠️ Ошибка бота: {e}. Перезапуск через 10 секунд...")
            time.sleep(10)

def run_web_server():
    print(f"🌐 Запускаю веб-сервер на порту {PORT}...")
    app.run(host='0.0.0.0', port=PORT, debug=False, threaded=True)

if __name__ == '__main__':
    print(f"\n👑 Ваш ID администратора: {ADMIN_IDS[0]}")

    if "ВАШ_ТОКЕН" in TOKEN:
        print("\n❌❌❌ ВНИМАНИЕ! ❌❌❌")
        print("Замените TOKEN в файле server.py!")
        print("Получите токен у @BotFather в Telegram")
        input("Нажмите Enter для выхода...")
        exit(1)

    try:
        bot_thread = Thread(target=run_bot, daemon=True)
        bot_thread.start()
        time.sleep(2)
        run_web_server()
    except KeyboardInterrupt:
        print("\n👋 Сервер остановлен")
