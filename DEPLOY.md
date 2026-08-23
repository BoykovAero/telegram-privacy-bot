# 🚀 Развертывание бота в облаке (Бесплатно)

## Шаг 1: Создать GitHub репозиторий

1. Откройте https://github.com/new
2. Введите имя репо: `telegram-privacy-bot`
3. Выберите "Public"
4. Нажмите "Create repository"

---

## Шаг 2: Загрузить код на GitHub

После создания репо вы увидите инструкции. Выполните в PowerShell:

```powershell
cd "C:\Users\ILuSsa\Desktop\Claude"
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/telegram-privacy-bot.git
git push -u origin main
```

**Замените `YOUR_USERNAME` на ваш GitHub username!**

---

## Шаг 3: Развернуть на Render

1. Откройте https://render.com
2. Нажмите "Sign up"
3. Выберите "GitHub" и авторизируйтесь
4. Нажмите "New +" → "Web Service"
5. Выберите репозиторий `telegram-privacy-bot`
6. Заполните:
   - **Name:** `telegram-privacy-bot`
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python telegram_bot_excel.py`
   - **Plan:** Free

7. Нажмите "Advanced" и добавьте переменную окружения:
   - **Key:** `TELEGRAM_BOT_TOKEN`
   - **Value:** `8875326327:AAGlhXZfZPK5YImNY1IokjRrMpHyvhVcZjg`

8. Нажмите "Create Web Service"

✅ Бот развернут! Скопируйте URL вида `https://telegram-privacy-bot.onrender.com`

---

## Шаг 4: Добавить Uptime Robot (чтобы бот не спал)

1. Откройте https://uptimerobot.com
2. Нажмите "Sign Up"
3. Заполните email: `boykovvlad-2009@yandex.ru`
4. Нажмите "Add New Monitor"
5. Заполните:
   - **Monitor Type:** HTTP(s)
   - **URL:** Вставьте URL из Render (из шага 3)
   - **Monitoring Interval:** 5 minutes
   - Нажмите "Create Monitor"

✅ Теперь бот будет проверяться каждые 5 минут и не будет спать!

---

## 🎉 Готово!

- ✅ Бот работает 24/7 в облаке
- ✅ Совсем бесплатно
- ✅ Данные сохраняются в Excel (на сервере Render)
- ✅ Отвечает мгновенно

**Отправь сообщение боту в Telegram - он должен работать!**

---

## 📥 Загружать файлы на GitHub через Git:

Нужны следующие файлы в репо:
- `telegram_bot_excel.py` - основной бот
- `requirements.txt` - зависимости
- `render.yaml` - конфиг Render
- `README.md` - описание

Все они готовы в `C:\Users\ILuSsa\Desktop\Claude\`
