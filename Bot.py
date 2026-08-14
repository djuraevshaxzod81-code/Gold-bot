import json
import time
import urllib.request
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

# Настройки
TELEGRAM_TOKEN = "8950539178:AAG5CbbK8UBjXqYCNuE5N8zroolNDFqYnn4"
CHAT_ID = "7313017207"
SYMBOL = "BTCUSDT"

# --- Блок для работы 24/7 (чтобы Render не засыпал) ---
class HealthCheck(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheck)
    server.serve_forever()

threading.Thread(target=run_server, daemon=True).start()
# -----------------------------------------------------

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Ошибка отправки: {e}")

def get_klines(symbol, interval="5", limit=100):
    url = f"https://api.bybit.com/v5/market/kline?category=spot&symbol={symbol}&interval={interval}&limit={limit}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req)
        data = json.loads(response.read().decode('utf-8'))
        raw_candles = data['result']['list']
        closes = [float(candle[4]) for candle in reversed(raw_candles)]
        highs = [float(candle[2]) for candle in reversed(raw_candles)]
        lows = [float(candle[3]) for candle in reversed(raw_candles)]
        return closes, highs, lows
    except: return None, None, None

def calculate_ema(data, period):
    weights = [2 / (period + 1) * (1 - 2 / (period + 1)) ** i for i in range(period)]
    weights.reverse()
    return sum(d * w for d, w in zip(data[-period:], weights)) / sum(weights)

print("🚀 Бот 24/7 запущен...")
send_telegram_message("🟢 *Бот запущен в облаке и работает круглосуточно!*")

last_signal = None
while True:
    closes, highs, lows = get_klines(SYMBOL)
    if closes and len(closes) > 50:
        current_price = closes[-1]
        ema_fast = calculate_ema(closes, 9)
        ema_slow = calculate_ema(closes, 21)
        recent_range = sum([highs[i] - lows[i] for i in range(-10, 0)]) / 10
        
        if ema_fast > ema_slow and last_signal != "BUY":
            last_signal = "BUY"
            send_telegram_message(f"🟢 *BUY*\nEntry: `{current_price}`")
        elif ema_fast < ema_slow and last_signal != "SELL":
            last_signal = "SELL"
            send_telegram_message(f"🔴 *SELL*\nEntry: `{current_price}`")
    time.sleep(60)
  
