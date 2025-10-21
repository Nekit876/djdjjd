import subprocess
import sys
import time
import os

def install_requirements():
    """Установка необходимых пакетов"""
    requirements = [
        "python-telegram-bot==20.7",
        "selenium==4.15.0",
        "webdriver-manager==4.0.1"
    ]
    
    for package in requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✅ Установлен: {package}")
        except subprocess.CalledProcessError:
            print(f"❌ Ошибка установки: {package}")

def main():
    print("🚀 Запуск системы трансляции Max → Telegram")
    print("=" * 50)
    
    # Установка зависимостей
    print("\n📦 Проверка зависимостей...")
    install_requirements()
    
    # Запрос токенов ботов
    print("\n🤖 Настройка ботов:")
    
    admin_token = input("Введите токен АДМИН бота: ").strip()
    user_token = input("Введите токен ПОЛЬЗОВАТЕЛЬСКОГО бота: ").strip()
    
    # Замена токенов в файлах
    print("\n⚙️ Настройка конфигурации...")
    
    with open("admin_bot.py", "r", encoding="utf-8") as f:
        admin_content = f.read()
    
    with open("user_bot.py", "r", encoding="utf-8") as f:
        user_content = f.read()
    
    admin_content = admin_content.replace("YOUR_ADMIN_BOT_TOKEN", admin_token)
    user_content = user_content.replace("YOUR_USER_BOT_TOKEN", user_token)
    
    with open("admin_bot.py", "w", encoding="utf-8") as f:
        f.write(admin_content)
    
    with open("user_bot.py", "w", encoding="utf-8") as f:
        f.write(user_content)
    
    print("✅ Конфигурация сохранена!")
    
    # Запуск ботов
    print("\n🎯 Запуск ботов...")
    print("Админ-бот будет доступен только первому пользователю, который напишет /start")
    print("Пользовательский бот - для всех остальных")
    print("\nДля остановки нажмите Ctrl+C")
    
    try:
        # Запуск в отдельных процессах
        admin_process = subprocess.Popen([sys.executable, "admin_bot.py"])
        user_process = subprocess.Popen([sys.executable, "user_bot.py"])
        
        admin_process.wait()
        user_process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 Остановка ботов...")
        admin_process.terminate()
        user_process.terminate()
        print("✅ Боты остановлены")

if __name__ == "__main__":
    main()