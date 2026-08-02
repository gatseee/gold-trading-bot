import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import ccxt
import time
import pandas as pd
from datetime import datetime

# 1. سيرفر وهمي لإرضاء منصة Render
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Paper Trading Bot is Running!")

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), SimpleHandler)
    server.serve_forever()

threading.Thread(target=run_health_server, daemon=True).start()

# 2. إعداد المحفظة الوهمية والمنصة
exchange = ccxt.kraken()
symbol = 'PAXG/USD'

# محفظة افتراضية لغرض الاختبار
wallet = {'USD': 10000.0}
position = None  # لحفظ معلومات الصفقة المفتوحة

def get_indicators(symbol):
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe='1m', limit=100)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        
        # 1. حساب RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean().replace(0, 0.00001)
        rsi = 100 - (100 / (1 + (gain / loss)))
        
        # 2. حساب Bollinger Bands
        sma = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        lower_band = sma - (std * 2)
        upper_band = sma + (std * 2)
        
        return float(rsi.iloc[-1]), float(lower_band.iloc[-1]), float(upper_band.iloc[-1])
    except Exception as e:
        return 50.0, 0.0, 0.0

print("🚀 تم تشغيل نظام التداول الوهمي (Paper Trading) بنجاح!")

# 3. حلقة التداول المستمرة
while True:
    try:
        rsi, lower, upper = get_indicators(symbol)
        ticker = exchange.fetch_ticker(symbol)
        current_price = ticker['last']
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # حالة 1: البحث عن فرصة شراء (لا توجد صفقة مفتوحة)
        if position is None:
            # شرط الشراء: RSI أقل من 35 والسعر قريب أو تحت الحد الأدنى لـ Bollinger
            if rsi < 35 and current_price <= lower * 1.001:
                trade_amount = wallet['USD']  # دخول بكامل الرصيد الوهمي
                entry_price = current_price
                stop_loss = entry_price * 0.995   # وقف خسارة 0.5%
                target_price = entry_price * 1.01 # هدف ربح 1%

                position = {
                    'entry': entry_price,
                    'stop': stop_loss,
                    'target': target_price,
                    'highest_price': entry_price,
                    'amount': trade_amount
                }
                print(f"\n🟢 [{now}] 🛒 تم فتح صفقة شراء وهمية!")
                print(f"📍 سعر الدخول: ${entry_price:.2f} | الهدف: ${target_price:.2f} | الوقف: ${stop_loss:.2f}\n")
            else:
                print(f"[{now}] ⏳ مراقبة السوق | السعر: ${current_price:.2f} | RSI: {rsi:.1f}")

        # حالة 2: إدارة الصفقة المفتوحة
        else:
            # تحديث أعلى سعر وصلته الصفقة لتفعيل وقف الخسارة المتحرك (Trailing Stop)
            if current_price > position['highest_price']:
                position['highest_price'] = current_price
                new_stop = current_price * 0.997 # رفع الوقف ليكون تحت السعر الحالي بـ 0.3%
                if new_stop > position['stop']:
                    position['stop'] = new_stop

            pnl = (current_price - position['entry']) * (position['amount'] / position['entry'])
            
            print(f"[{now}] 📈 صفقة مفتوحة | السعر: ${current_price:.2f} | الربح/الخسارة الحالية: ${pnl:+.2f}")

            # شرط الخروج: الوصول للهدف أو ضرب وقف الخسارة
            if current_price >= position['target'] or current_price <= position['stop']:
                wallet['USD'] += pnl
                status = "🎯 تم تحقيق الهدف بنجاح!" if current_price >= position['target'] else "🛑 تم إغلاق الصفقة لحماية الأرباح/إيقاف الخسارة"
                
                print(f"\n🔴 [{now}] {status}")
                print(f"💰 النتيجة الحالية: ${pnl:+.2f} | الرصيد المتاح الجديد: ${wallet['USD']:.2f}\n")
                
                position = None # إعادة ضبط البوت للبحث عن صفقة جديدة

    except Exception as e:
        print(f"حدث خطأ أثناء الاتصال: {e}")

    time.sleep(10)
