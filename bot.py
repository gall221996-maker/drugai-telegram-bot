import os
import time
import requests
from openai import OpenAI

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OPENAI_KEY = os.environ["OPENAI_API_KEY"]

client = OpenAI(api_key=OPENAI_KEY)

TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

conversations = {}
offset = 0

def send_message(chat_id, text):
    for i in range(0, len(text), 4000):
        requests.post(
            f"{TELEGRAM_URL}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text[i:i+4000]
            },
            timeout=20
        ).raise_for_status()

def ask_ai(chat_id, message):
    previous_id = conversations.get(chat_id)

    response = client.responses.create(
        model="gpt-5-mini",
        instructions="Ты дружелюбный русскоязычный помощник. Отвечай понятно и по делу.",
        input=message,
        previous_response_id=previous_id
    )

    conversations[chat_id] = response.id
    return response.output_text

while True:
    try:
        updates = requests.get(
            f"{TELEGRAM_URL}/getUpdates",
            params={"offset": offset, "timeout": 30},
            timeout=40
        ).json()

        for update in updates.get("result", []):
            offset = update["update_id"] + 1

            msg = update.get("message")
            if not msg or "text" not in msg:
                continue

            chat_id = msg["chat"]["id"]
            text = msg["text"]

            if text == "/start":
                send_message(chat_id, "Привет, друган! Я твой ИИ-помощник. Напиши мне что-нибудь!")
                continue

            if text == "/reset":
                conversations.pop(chat_id, None)
                send_message(chat_id, "История нашего разговора сброшена.")
                continue

            try:
                answer = ask_ai(chat_id, text)
                send_message(chat_id, answer or "Не удалось получить ответ.")
            except Exception as e:
                print("AI error:", e)
                send_message(chat_id, "Возникла ошибка. Попробуй ещё раз.")

    except Exception as e:
        print("Connection error:", e)
        time.sleep(5)
