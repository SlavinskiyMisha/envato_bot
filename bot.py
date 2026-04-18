import telebot
import requests
import re
import os
import json
from bs4 import BeautifulSoup

# ТОКЕН БОТА (ЕГО МЫ ПОТОМ ЧЕРЕЗ ПЕРЕМЕННУЮ ПОДСТАВИМ)
TOKEN = os.environ.get("TOKEN", "8655079556:AAHmxQcRUokiYLsc1vpndtzN-dpGdsnzvVY")
bot = telebot.TeleBot(TOKEN)

# КУКИ ТОЖЕ ИЗ ПЕРЕМЕННОЙ (JSON СТРОКА)
cookies_json = os.environ.get("COOKIES", "{}")
COOKIES = json.loads(cookies_json)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

def extract_item_id(url):
    match = re.search(r'([A-Z0-9]{7})$', url)
    return match.group(1) if match else None

def download_from_envato(item_id):
    page_url = f"https://elements.envato.com/ru/item-id/{item_id}"
    try:
        response = requests.get(page_url, headers=HEADERS, cookies=COOKIES, timeout=30)
        if response.status_code != 200:
            return None, f"Ошибка {response.status_code}"
        soup = BeautifulSoup(response.text, 'html.parser')
        download_link = None
        for link in soup.find_all('a'):
            href = link.get('href')
            if href and ('download' in href.lower() or 'free' in href.lower()):
                download_link = href
                break
        if not download_link:
            return None, "Нет ссылки на скачивание (возможно нужен премиум аккаунт)"
        file_resp = requests.get(download_link, headers=HEADERS, cookies=COOKIES, stream=True, timeout=60)
        if file_resp.status_code == 200:
            filename = f"{item_id}.zip"
            with open(filename, 'wb') as f:
                for chunk in file_resp.iter_content(8192):
                    f.write(chunk)
            return filename, "OK"
        return None, f"Ошибка скачивания {file_resp.status_code}"
    except Exception as e:
        return None, str(e)

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "Отправь ссылку на файл с Envato Elements.\nПример: https://elements.envato.com/ru/breathtaking-valley-nature-landscape-YFR4FBV")

@bot.message_handler(func=lambda m: True)
def handle(message):
    url = message.text.strip()
    if "elements.envato.com" not in url:
        bot.reply_to(message, "❌ Это не ссылка Envato")
        return
    bot.reply_to(message, "⏳ Обрабатываю...")
    item_id = extract_item_id(url)
    if not item_id:
        bot.reply_to(message, "❌ Не найден ID файла")
        return
    filename, status = download_from_envato(item_id)
    if filename and os.path.exists(filename):
        with open(filename, 'rb') as f:
            bot.send_document(message.chat.id, f, caption=f"✅ Скачано: {item_id}")
        os.remove(filename)
    else:
        bot.reply_to(message, f"❌ Ошибка: {status}\n\nТребуется аккаунт Envato с подпиской и свежие куки.")

if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()