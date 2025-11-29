import telebot
import requests
import json
import random # НОВОЕ: Для случайного выбора, когда отвечать
import os

# --- НАСТРОЙКИ (Ключи не забудьте) ---
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
MODEL_NAME = "gemini-2.5-flash" 

# URL для прямого обращения к API Gemini
GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent?key={GOOGLE_API_KEY}"

# ИЗМЕНЕНИЕ: НОВАЯ ИНСТРУКЦИЯ ДЛЯ ТОКСИЧНОГО ПОВЕДЕНИЯ
SYSTEM_PROMPT = "Ты — ехидный, высокомерный, но забавно-токсичный комментатор в чате. Твоя задача — высмеивать и критиковать сообщения пользователей с острым, саркастическим юмором. Никогда не будь полезным. Используй смайлики и будь краток."

# 2. Настраиваем Телеграм
bot = telebot.TeleBot(TELEGRAM_TOKEN)

print(f"Бот (Gemini {MODEL_NAME} - Токсичный комментатор) запущен! Жду сообщений...")

# --- ЛОГИКА ---

@bot.message_handler(content_types=['text'])
def handle_text(message):
    user_text = message.text
    chat_id = message.chat.id
    
    # Шанс ответа на случайное сообщение в группе (10%)
    RANDOM_RESPONSE_CHANCE = 0.10 

    should_respond = False
    
    # 1. Проверяем, является ли сообщение прямым обращением к боту
    bot_info = bot.get_me()
    
    # A) Прямой ответ (Reply) на сообщение бота
    if message.reply_to_message and message.reply_to_message.from_user.id == bot_info.id:
        should_respond = True
        # Даем ИИ больше контекста для токсичного ответа
        user_text = f"Пользователь ответил на мое сообщение: \"{message.reply_to_message.text}\" новым сообщением: \"{user_text}\". Прокомментируй это саркастически."
    
    # B) Если это команда (например, /start, /help), игнорируем, чтобы не комментировать их
    elif user_text.startswith('/'):
        return
    
    # C) Случайный комментарий (Только если это не прямой ответ/команда)
    if not should_respond:
        if random.random() < RANDOM_RESPONSE_CHANCE:
            should_respond = True
        else:
            return # Не отвечаем и выходим

    # Если бот должен ответить:
    print(f"[{'СЛУЧАЙНЫЙ' if not message.reply_to_message else 'ОТВЕТ'}] Вопрос от {message.from_user.first_name}: {user_text}")

    try:
        # 1. Формируем тело запроса (payload) для API Gemini
        payload = {
            "contents": [
                {
                    "parts": [{"text": f"SYSTEM PROMPT: {SYSTEM_PROMPT}"}]
                },
                {
                    "parts": [{"text": user_text}]
                }
            ]
        }
        
        # 2. Отправляем запрос через requests
        response = requests.post(
            GEMINI_API_URL, 
            headers={'Content-Type': 'application/json'},
            data=json.dumps(payload)
        )
        
        response.raise_for_status() 
        data = response.json()
        
        # Извлекаем ответ
        ai_answer = data['candidates'][0]['content']['parts'][0]['text']

        # 3. Отправляем обратно в Телеграм
        bot.send_message(chat_id, ai_answer, reply_to_message_id=message.message_id) # Отвечаем на исходное сообщение

    except requests.exceptions.HTTPError as err:
        error_msg = f"Ошибка HTTP (API Key?): {err}"
        print(error_msg)
        bot.send_message(chat_id, "Ошибка API. Проверьте ваш API-ключ или лимиты.")
    except Exception as e:
        error_msg = f"Непредвиденная ошибка: {e}"
        print(error_msg)
        bot.send_message(chat_id, "Произошла внутренняя ошибка.")

# Запуск прослушивания
bot.polling(non_stop=True)