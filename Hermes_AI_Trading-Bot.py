import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import ccxt
import time
import pandas as pd
from datetime import datetime

# 1. سيرفر وهمي لإرضاء منصة Render ومنع إيقاف الخدمة
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), SimpleHandler)
    server.serve_forever()

threading.Thread(target=run_health_server, daemon=True).start()

# 2. إعدادات المنصة والبوت
exchange = ccxt.kraken()
symbol = 'PAXG/USD'
wallet = {'USD': 10000.0}
position = None

def get_indicators(symbol):
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe='1m', limit=100)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        # حساب RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean().replace(0, 0.00001)
        rsi = 100 - (100 / (1 + (gain / loss)))
        
        # حساب Bollinger Bands
        sma = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        lower_band = sma - (std * 2)
        upper_band = sma + (std * 2)
        
        return float(rsi.iloc[-1]), float(lower_band.iloc[-1]), float(upper_band.iloc[-1])
    except Exception as e:
        return 50.0, 0.0, 0.0

# 3. حلقة التشغيل المستمرة 24/7
print("🚀 تم تشغيل البوت بنجاح! جاري فحص الأسواق...")

while True:
    try:
        rsi, lower, upper = get_indicators(symbol)
        ticker = exchange.fetch_ticker(symbol)
        current_price = ticker['last']
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"[{now}] السعر الحالي لـ {symbol}: ${current_price:.2f} | RSI: {rsi:.1f}")

    except Exception as e:
        print(f"حدث خطأ أثناء الاتصال: {e}")

    # الفحص كل 10 ثوانٍ
    time.sleep(10)
