import telebot
import requests
import time
import re
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
from flask import Flask
from threading import Thread

# =========================
# Flask Keep-Alive Server
# =========================
app = Flask('')

@app.route('/')
def home():
    return "Bot is running and alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# =========================
# Configuration
# =========================

BOT_TOKEN = '8666915763:AAEVRfHnTLa5hipjilG8_nEhoYBLlt2H-ts'
CURRENCY_API_KEY = '2319f756cf2129771a28990b'
GOLD_API_KEY = 'goldapi-0653a9853501945935c8d5d8e5b191fe-io'

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")

UPDATE_INTERVAL = 4 * 60 * 60

CURRENCIES = {
    "USD": {"name": "دولار أمريكي", "flag": "🇺🇸"},
    "EGP": {"name": "جنيه مصري", "flag": "🇪🇬"},
    "SAR": {"name": "ريال سعودي", "flag": "🇸🇦"},
    "CAD": {"name": "دولار كندي", "flag": "🇨🇦"},
    "AED": {"name": "درهم إماراتي", "flag": "🇦🇪"},
    "KWD": {"name": "دينار كويتي", "flag": "🇰🇼"},
    "EUR": {"name": "يورو", "flag": "🇪🇺"},
    "GBP": {"name": "جنيه إسترليني", "flag": "🇬🇧"},
    "QAR": {"name": "ريال قطري", "flag": "🇶🇦"}
}

CURRENCY_ALIASES = {
    "$": "USD", "USD": "USD", "DOLLAR": "USD", "DOLLARS": "USD",
    "EGP": "EGP", "LE": "EGP", "L.E": "EGP", "ج": "EGP", "جنيه": "EGP", "مصري": "EGP",
    "SAR": "SAR", "SR": "SAR", "ريال": "SAR", "سعودي": "SAR",
    "CAD": "CAD", "كندي": "CAD",
    "AED": "AED", "درهم": "AED", "اماراتي": "AED", "إماراتي": "AED",
    "KWD": "KWD", "دينار": "KWD", "كويتي": "KWD",
    "EUR": "EUR", "EURO": "EUR", "يورو": "EUR",
    "GBP": "GBP", "POUND": "GBP", "STERLING": "GBP", "استرليني": "GBP", "إسترليني": "GBP",
    "QAR": "QAR", "قطري": "QAR"
}

DISPLAY_CODES = ["EGP", "USD", "SAR", "CAD", "AED", "KWD", "EUR", "GBP", "QAR"]

cache = {
    "rates": {},
    "gold": {},
    "last_update": 0,
    "last_update_text": "غير متاح"
}

# =========================
# Functions & Logic (Keep as your original)
# =========================

def main_keyboard():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.row(KeyboardButton("🏆 سعر الذهب في مصر"), KeyboardButton("💱 أسعار العملات"))
    return keyboard

def format_number(value, digits=2):
    try: return f"{value:,.{digits}f}"
    except: return str(value)

def get_currency_label(code):
    info = CURRENCIES.get(code, {})
    return f"{info.get('flag', '')} {info.get('name', code)} ({code})"

def update_data(force=False):
    current_time = time.time()
    if not force and cache["rates"] and cache["gold"]:
        if current_time - cache["last_update"] < UPDATE_INTERVAL:
            return True
    try:
        currency_url = f"https://v6.exchangerate-api.com/v6/{CURRENCY_API_KEY}/latest/USD"
        currency_data = requests.get(currency_url, timeout=15).json()
        if currency_data.get("result") == "success":
            cache["rates"] = currency_data.get("conversion_rates", {})

        gold_url = "https://www.goldapi.io/api/XAU/EGP"
        headers = {"x-access-token": GOLD_API_KEY, "Content-Type": "application/json"}
        gold_data = requests.get(gold_url, headers=headers, timeout=15).json()

        if "price_gram_24k" in gold_data:
            p24 = float(gold_data["price_gram_24k"])
            cache["gold"] = {"24k": round(p24, 2), "21k": round(p24 * 21/24, 2), "18k": round(p24 * 18/24, 2)}

        if cache["rates"]:
            cache["last_update"] = current_time
            cache["last_update_text"] = time.strftime("%Y-%m-%d %H:%M:%S")
            return True
        return False
    except Exception as e:
        print(f"Update error: {e}")
        return False

def get_rate(code):
    if code == "USD": return 1.0
    rate = cache["rates"].get(code)
    if not rate: raise KeyError(f"{code} rate not found")
    return float(rate)

def convert_currency(amount, from_code, to_code):
    if from_code == to_code: return amount
    amount_in_usd = amount / get_rate(from_code)
    return amount_in_usd * get_rate(to_code)

def one_currency_to_egp(code):
    return convert_currency(1, code, "EGP")

def parse_amount_and_currency(text):
    text = text.strip()
    if re.fullmatch(r"\d+(\.\d+)?", text): return float(text), "EGP"
    pattern = r"^\s*(\d+(?:\.\d+)?)\s*([^\d\s]+|[A-Za-z]{2,5}|[\u0600-\u06FF]+)\s*$"
    match = re.match(pattern, text, re.IGNORECASE)
    if not match: raise ValueError("Invalid format")
    amount = float(match.group(1))
    currency_text = match.group(2).strip().upper()
    code = CURRENCY_ALIASES.get(currency_text) or CURRENCY_ALIASES.get(match.group(2).strip())
    if not code: raise ValueError("Unknown currency")
    return amount, code

# =========================
# Handlers
# =========================

@bot.message_handler(commands=["start"])
def start(message):
    update_data()
    welcome_msg = ("أهلًا بيك 👋\n\nاختار من الأزرار تحت أو اكتب مبلغ للتحويل (مثال: 10$ أو 500)")
    bot.reply_to(message, welcome_msg, reply_markup=main_keyboard())

@bot.message_handler(func=lambda m: m.text == "🏆 سعر الذهب في مصر")
def gold_handler(message):
    update_data()
    if not cache["gold"]:
        bot.reply_to(message, "عذرًا، أسعار الذهب غير متاحة حاليًا.")
        return
    msg = (f"✨ *سعر الذهب في مصر* ✨\n\n"
           f"🥇 عيار 24: `{format_number(cache['gold']['24k'])}` جنيه\n"
           f"🥈 عيار 21: `{format_number(cache['gold']['21k'])}` جنيه\n"
           f"🥉 عيار 18: `{format_number(cache['gold']['18k'])}` جنيه\n\n"
           f"🕒 تحديث: `{cache['last_update_text']}`")
    bot.reply_to(message, msg)

@bot.message_handler(func=lambda m: m.text == "💱 أسعار العملات")
def rates_handler(message):
    update_data()
    lines = ["💱 *أسعار العملات مقابل الجنيه*", ""]
    for code in DISPLAY_CODES:
        if code != "EGP":
            val = one_currency_to_egp(code)
            lines.append(f"{get_currency_label(code)} = `{format_number(val)}` ج.م")
    lines.append(f"\n🕒 تحديث: `{cache['last_update_text']}`")
    bot.reply_to(message, "\n".join(lines))

@bot.message_handler(func=lambda message: True)
def handle_all(message):
    try:
        amount, from_code = parse_amount_and_currency(message.text)
        update_data()
        from_label = get_currency_label(from_code)
        lines = [f"💵 *{format_number(amount)} {from_label} يساوي:*", ""]
        
        target_codes = ["EGP", "USD", "SAR", "CAD", "AED"]
        for code in target_codes:
            if code != from_code:
                val = convert_currency(amount, from_code, code)
                lines.append(f"{get_currency_label(code)}: `{format_number(val)}`")
        
        bot.reply_to(message, "\n".join(lines))
    except:
        bot.reply_to(message, "من فضلك ابعت رقم صحيح (مثلاً 55 أو 55$)")

# =========================
# Run Bot
# =========================
if __name__ == "__main__":
    print("Starting bot...")
    keep_alive() # تشغيل سيرفر الـ Flask في الخلفية
    update_data(force=True)
    bot.infinity_polling()