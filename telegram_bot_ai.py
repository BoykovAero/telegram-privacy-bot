"""
Telegram-бот с AI анализом персональных данных (использует Claude).
"""

import os
import requests
import sys
from datetime import datetime
from anthropic import Anthropic

# UTF-8 для Windows
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError:
    pass


class ExcelLogger:
    """Сохраняет результаты в Excel."""

    def __init__(self, filename='data_log.xlsx'):
        self.filename = filename
        self.init_excel()

    def init_excel(self):
        """Инициализирует Excel файл."""
        if not os.path.exists(self.filename):
            wb = Workbook()
            ws = wb.active
            ws.title = "Результаты"

            headers = ["Время", "Пользователь", "Исходный текст", "Очищенный текст", "Найдено данных"]
            ws.append(headers)

            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")

            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            ws.column_dimensions['A'].width = 15
            ws.column_dimensions['B'].width = 12
            ws.column_dimensions['C'].width = 40
            ws.column_dimensions['D'].width = 40
            ws.column_dimensions['E'].width = 30

            wb.save(self.filename)

    def log_result(self, user_id: int, original: str, masked: str, found_types: str):
        """Логирует результат в Excel."""
        try:
            wb = load_workbook(self.filename)
            ws = wb.active

            row_data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                str(user_id),
                original[:60],
                masked[:60],
                found_types
            ]

            ws.append(row_data)
            wb.save(self.filename)
            print(f"✅ Результат сохранён в Excel")
        except Exception as e:
            print(f"❌ Ошибка при сохранении в Excel: {e}")


class AIDataMasker:
    """Использует Claude для интеллектуального анализа персональных данных."""

    def __init__(self):
        self.client = Anthropic()
        self.excel = ExcelLogger('data_log.xlsx')

    def analyze_and_mask(self, text: str) -> tuple:
        """
        Анализирует текст с помощью Claude и маскирует персональные данные.
        Возвращает: (очищенный текст, тип найденных данных)
        """
        try:
            prompt = f"""Ты - эксперт по защите персональных данных. Твоя задача:

1. ПРОАНАЛИЗИРОВАТЬ текст и найти РЕАЛЬНЫЕ персональные данные
2. ОТЛИЧИТЬ личные данные от обычного текста (даты, адреса, номера в контексте и т.д.)
3. ЗАМЕНИТЬ только реальные персональные данные на плейсхолдеры

ПЕРСОНАЛЬНЫЕ ДАННЫЕ ДЛЯ МАСКИРОВКИ:
- Email адреса (xxx@xxx.com)
- Номера телефонов (особенно с +7, 8, +1 и т.д.)
- Номера банковских карт (длинные последовательности цифр 16+)
- Паспортные данные (XXXX XXXXXX)
- СНИЛС (XXX-XXX-XXX XX)
- ИНН (10 или 12 цифр подряд)
- IP-адреса (xxx.xxx.xxx.xxx)
- Полные имена людей (3 слова с заглавной буквы: Иван Петрович Сидоров)
- ДАТЫ РОЖДЕНИЯ только если очевидно, что это дата рождения, а не просто дата события

НЕ МАСКИРОВАТЬ:
- Обычные даты в контексте событий ("сегодня 23.8.2026", "завтра 25.12", "в 2025 году")
- Адреса без явных персональных данных
- Номера документов без контекста, что это персональные данные

ПЛЕЙСХОЛДЕРЫ:
- Email → [EMAIL]
- Телефон → [ТЕЛЕФОН]
- Номер карты → [НОМЕР_КАРТЫ]
- Паспорт → [ПАСПОРТ]
- СНИЛС → [СНИЛС]
- ИНН → [ИНН]
- IP → [IP_АДРЕС]
- Дата рождения → [ДАТА_РОЖДЕНИЯ]
- ФИО → [ФИО]

ТЕКСТ ДЛЯ АНАЛИЗА:
"{text}"

Выведи в формате:
ОЧИЩЕННЫЙ ТЕКСТ:
[здесь текст с замаскированными данными]

НАЙДЕНО ДАННЫХ:
[список найденных типов данных через запятую, или "Нет" если ничего не найдено]"""

            message = self.client.messages.create(
                model="claude-opus-5",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text

            # Парсим ответ
            lines = response_text.split('\n')
            masked_text = ""
            found_data = ""

            capture_masked = False
            capture_found = False

            for line in lines:
                if "ОЧИЩЕННЫЙ ТЕКСТ:" in line:
                    capture_masked = True
                    capture_found = False
                    continue
                elif "НАЙДЕНО ДАННЫХ:" in line:
                    capture_masked = False
                    capture_found = True
                    continue

                if capture_masked and line.strip():
                    masked_text += line + "\n"
                elif capture_found and line.strip():
                    found_data += line + "\n"

            masked_text = masked_text.strip()
            found_data = found_data.strip()

            return masked_text, found_data

        except Exception as e:
            print(f"❌ Ошибка Claude API: {e}")
            return text, "Ошибка анализа"


class TelegramBot:
    """Telegram бот с AI анализом."""

    def __init__(self, token: str):
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.masker = AIDataMasker()
        self.offset = 0

    def get_updates(self):
        """Получить новые сообщения."""
        try:
            url = f"{self.base_url}/getUpdates"
            params = {'offset': self.offset, 'timeout': 5}
            response = requests.get(url, params=params, timeout=30)  # Увеличен с 10 на 30
            return response.json()
        except requests.exceptions.Timeout:
            print("⏱️  Таймаут подключения (повторим)")
            return {'ok': False}
        except requests.exceptions.ConnectionError:
            print("🌐 Проблема с подключением (проверь интернет или VPN)")
            return {'ok': False}
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return {'ok': False}

    def send_message(self, chat_id: int, text: str):
        """Отправить сообщение."""
        try:
            url = f"{self.base_url}/sendMessage"
            data = {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}
            print(f"📤 Отправляю ответ...")
            response = requests.post(url, json=data, timeout=10)
            result = response.json()
            if result.get('ok'):
                print(f"✅ Ответ отправлен!")
            return result
        except Exception as e:
            print(f"❌ Ошибка при отправке: {e}")
            return {'ok': False}

    def process_update(self, update):
        """Обработать сообщение."""
        if 'message' not in update:
            return

        message = update['message']
        chat_id = message['chat']['id']
        text = message.get('text', '')
        print(f"📥 Сообщение от {chat_id}: {text[:50]}")

        # Команда /start
        if text == '/start':
            welcome = (
                "👋 Привет! Я бот для защиты персональных данных.\n\n"
                "🤖 Я использую AI для анализа текста и маскирую только реальные персональные данные:\n"
                "📧 Email • 📱 Телефоны • 💳 Номера карт • 🪪 Паспорта\n"
                "🔐 СНИЛС и ИНН • 🌐 IP-адреса • 👤 ФИО\n\n"
                "✨ Я понимаю контекст - не маскирую обычные даты и события.\n\n"
                "Просто отправь текст, и я его очищу!"
            )
            self.send_message(chat_id, welcome)
            return

        # Обработка текста с AI
        if text:
            print("🤖 Анализирую текст с помощью Claude...")
            masked, found = self.masker.analyze_and_mask(text)

            # Сохраняем в Excel
            self.masker.excel.log_result(chat_id, text, masked, found)

            if found and found.lower() != "нет":
                response = (
                    f"✅ Текст проанализирован!\n\n"
                    f"📋 Очищенный текст:\n"
                    f"<code>{masked}</code>\n\n"
                    f"📊 Найдено:\n{found}"
                )
            else:
                response = f"✨ Персональные данные не обнаружены.\n\n📋 Текст:\n<code>{text}</code>"

            self.send_message(chat_id, response)

    def run(self):
        """Основной цикл бота."""
        print("\n" + "="*60)
        print("🤖 Инициализация бота с AI...")
        url = f"{self.base_url}/getUpdates"
        try:
            response = requests.get(url, params={'allowed_updates': []}, timeout=5)
            if response.json().get('ok'):
                result = response.json()['result']
                self.offset = result[-1]['update_id'] + 1 if result else 0
        except:
            pass

        print("🤖 Бот запущен (с Claude AI анализом)")
        print("📊 Результаты сохраняются в: data_log.xlsx")
        print("="*60)
        print("Нажми Ctrl+C для остановки\n")

        try:
            while True:
                updates = self.get_updates()

                if updates.get('ok'):
                    for update in updates.get('result', []):
                        self.process_update(update)
                        self.offset = update['update_id'] + 1

                import time
                time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n\n🛑 Бот остановлен")


def main():
    """Запуск бота."""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ Токен не найден в TELEGRAM_BOT_TOKEN")
        token = input("📝 Вставь токен: ").strip()
        if not token:
            print("❌ Токен не введён!")
            return

    # Проверяем Anthropic API key
    if not os.getenv('ANTHROPIC_API_KEY'):
        print("⚠️  ANTHROPIC_API_KEY не установлен")
        print("Установи переменную окружения: set ANTHROPIC_API_KEY=ваш_ключ")
        api_key = input("📝 Вставь API ключ Claude (или Ctrl+C для выхода): ").strip()
        if api_key:
            os.environ['ANTHROPIC_API_KEY'] = api_key

    bot = TelegramBot(token)
    bot.run()


if __name__ == '__main__':
    main()
