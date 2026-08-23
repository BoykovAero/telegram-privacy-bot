"""
Telegram-бот с сохранением результатов в Excel.
"""

import os
import re
import time
import requests
import sys
from typing import Dict, Tuple
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

# UTF-8 для Windows
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'


class PersonalDataMasker:
    """Маскирует персональные данные."""

    def __init__(self):
        self.patterns = {
            'EMAIL': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'ТЕЛЕФОН': r'(?:\+7|8)?[\s\-]?\(?[0-9]{3}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}',
            'НОМЕР_КАРТЫ': r'\b\d{16,19}\b',
            'ПАСПОРТ': r'\b\d{4}\s{1,2}\d{6}\b',
            'СНИЛС': r'\b\d{3}[\s\-]?\d{3}[\s\-]?\d{3}\s?\d{2}\b',
            'ИНН': r'\b(?:\d{10}|\d{12})\b',
            'IP_АДРЕС': r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
            'ДАТА_РОЖДЕНИЯ': r'\b(?:0?[1-9]|[12]\d|3[01])[\.\-/](?:0?[1-9]|1[0-2])[\.\-/](?:\d{4}|\d{2})\b',
            'ФИО': r'\b[А-Я][а-яё]+\s+[А-Я][а-яё]+\s+[А-Я][а-яё]+\b',
        }

    def mask_text(self, text: str) -> Tuple[str, Dict[str, int]]:
        """Маскирует данные в тексте."""
        found_data = {}
        masked_text = text

        for data_type, pattern in self.patterns.items():
            matches = list(re.finditer(pattern, masked_text, re.IGNORECASE))
            if matches:
                found_data[data_type] = len(matches)
                for match in reversed(matches):
                    start, end = match.span()
                    masked_text = masked_text[:start] + f'[{data_type}]' + masked_text[end:]

        return masked_text, found_data


class ExcelLogger:
    """Сохраняет результаты в Excel."""

    def __init__(self, filename='results.xlsx'):
        self.filename = filename
        self.init_excel()

    def init_excel(self):
        """Инициализирует Excel файл."""
        if not os.path.exists(self.filename):
            wb = Workbook()
            ws = wb.active
            ws.title = "Результаты"

            # Заголовки
            headers = ["Время", "Пользователь", "Исходный текст", "Очищенный текст", "EMAIL", "ТЕЛЕФОН",
                      "НОМЕР_КАРТЫ", "ПАСПОРТ", "СНИЛС", "ИНН", "IP_АДРЕС", "ДАТА_РОЖДЕНИЯ", "ФИО"]
            ws.append(headers)

            # Стиль заголовков
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")

            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            # Ширины колонок
            ws.column_dimensions['A'].width = 15
            ws.column_dimensions['B'].width = 12
            ws.column_dimensions['C'].width = 30
            ws.column_dimensions['D'].width = 30

            wb.save(self.filename)

    def log_result(self, user_id: int, original: str, masked: str, found_data: Dict[str, int]):
        """Логирует результат в Excel."""
        try:
            from openpyxl import load_workbook
            wb = load_workbook(self.filename)
            ws = wb.active

            # Подготавливаем данные
            row_data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                str(user_id),
                original[:50],  # Первые 50 символов
                masked[:50],
            ]

            # Добавляем счётчики для каждого типа данных
            data_types = ["EMAIL", "ТЕЛЕФОН", "НОМЕР_КАРТЫ", "ПАСПОРТ", "СНИЛС", "ИНН", "IP_АДРЕС", "ДАТА_РОЖДЕНИЯ", "ФИО"]
            for dtype in data_types:
                row_data.append(found_data.get(dtype, 0))

            ws.append(row_data)
            wb.save(self.filename)
            print(f"✅ Результат сохранён в Excel")
        except Exception as e:
            print(f"❌ Ошибка при сохранении в Excel: {e}")


class TelegramBot:
    """Telegram бот с логированием в Excel."""

    def __init__(self, token: str):
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.masker = PersonalDataMasker()
        self.excel = ExcelLogger('data_log.xlsx')
        self.offset = 0

    def get_updates(self):
        """Получить новые сообщения."""
        try:
            url = f"{self.base_url}/getUpdates"
            params = {'offset': self.offset, 'timeout': 5}
            response = requests.get(url, params=params, timeout=10)
            return response.json()
        except Exception as e:
            print(f"❌ Ошибка при получении обновлений: {e}")
            return {'ok': False}

    def send_message(self, chat_id: int, text: str):
        """Отправить сообщение."""
        try:
            url = f"{self.base_url}/sendMessage"
            data = {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}
            print(f"📤 Отправляю ответ пользователю {chat_id}...")
            response = requests.post(url, json=data, timeout=10)
            result = response.json()
            if result.get('ok'):
                print(f"✅ Ответ отправлен!")
            else:
                print(f"❌ Ошибка API: {result}")
            return result
        except Exception as e:
            print(f"❌ Ошибка при отправке сообщения: {e}")
            return {'ok': False}

    def process_update(self, update):
        """Обработать сообщение."""
        if 'message' not in update:
            return

        message = update['message']
        chat_id = message['chat']['id']
        text = message.get('text', '')
        print(f"📥 Новое сообщение от {chat_id}: {text[:50]}")

        # Команда /start
        if text == '/start':
            welcome = (
                "👋 Привет! Я бот для защиты персональных данных.\n\n"
                "Я ищу и маскирую:\n"
                "📧 Email • 📱 Телефоны • 💳 Номера карт • 🪪 Паспорта\n"
                "🔐 СНИЛС и ИНН • 🌐 IP-адреса • 📅 Даты • 👤 ФИО\n\n"
                "Просто отправь текст, и я его очищу!"
            )
            self.send_message(chat_id, welcome)
            return

        # Обработка текста
        if text:
            masked, found = self.masker.mask_text(text)

            # Сохраняем в Excel
            self.excel.log_result(chat_id, text, masked, found)

            if found:
                items = "\n".join(f"• {k}: {v}" for k, v in sorted(found.items()))
                response = (
                    f"✅ Текст очищен!\n\n"
                    f"📋 Очищенный текст:\n"
                    f"<code>{masked}</code>\n\n"
                    f"📊 Найдено:\n{items}"
                )
            else:
                response = f"✨ Данные не обнаружены.\n\n📋 Текст:\n<code>{text}</code>"

            self.send_message(chat_id, response)

    def run(self):
        """Основной цикл бота."""
        # Очищаем старые сообщения при запуске
        print("\n" + "="*60)
        print("🤖 Инициализация бота...")
        url = f"{self.base_url}/getUpdates"
        try:
            response = requests.get(url, params={'allowed_updates': []}, timeout=5)
            if response.json().get('ok'):
                result = response.json()['result']
                self.offset = result[-1]['update_id'] + 1 if result else 0
        except:
            pass

        print("🤖 Бот запущен, ожидаю сообщения...")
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

                time.sleep(0.01)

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

    bot = TelegramBot(token)
    bot.run()


if __name__ == '__main__':
    main()
