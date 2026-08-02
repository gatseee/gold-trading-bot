 import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

# سيرفر وهمي لإعلام Render أن الخدمة تعمل بنجاح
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
import ccxt
import time
import pandas as pd
from datetime import datetime

exchange = ccxt.kraken()
symbol = 'PAXG/USD'
wallet = {'USD': 10000.0}
position = None

def get_indicators(symbol):
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe='1m', limit=100)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
 
        # 1. RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean().replace(0, 0.00001)
        rsi = 100 - (100 / (1 + (gain / loss)))
        
        # 2. Bollinger Bands (نطاقات بولينجر للتأكد من القاع)
        sma = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        lower_band = sma - (std * 2)
        upper_band = sma + (std * 2)
        
        return float(rsi.iloc[-1]), float(lower_band.iloc[-1]), float(upper_band.iloc[-1])
    except Exception as e:
        return 50.0, 0.0, 0.0

print(f"🛡️ تم تشغيل بوت الذهب الذكي (مع ملاحق الأرباح) | الرصيد: ${wallet['USD']:.2f}\n" + "="*65)

try:
    while True:
        ticker = exchange.fetch_ticker(symbol)
        current_price = ticker['last']
        rsi, lower_band, upper_band = get_indicators(symbol)
        now = datetime.now().strftime("%H:%M:%S")
        
        # 1. حالة البحث عن فرصة دخول ممتازة (RSI قاع + السعر لامس الحد السفلي لبولينجر)
        if position is None:
            is_oversold = rsi < 42 or current_price <= lower_band
            print(f"🔍 [{now}] الذهب: ${current_price:.2f} | RSI: {rsi:.1f} | الحد السفلي: ${lower_band:.1f}")
            
            if is_oversold:
                entry_price = current_price
                target = entry_price * 1.0025    # هدف +0.25%
                stop_loss = entry_price * 0.9985  # وقف أولي -0.15%
                trade_amount = 3000.0
                
                position = {
                    'entry': entry_price,
                    'target': target,
                    'stop': stop_loss,
                    'highest_price': entry_price, # لتتبع أعلى سعر وصل له البوت
                    'amount': trade_amount
                }
                print(f"\n🔥 [{now}] تم دخول صفقة شراء محصنة!")
                print(f"🟢 السعر: ${entry_price:.2f} | الهدف: ${target:.2f} | الوقف الأولي: ${stop_loss:.2f}\n" + "-"*45)
        
        # 2. إدارة الصفقة الحالية وملاحقة الأرباح (Trailing Stop)
        else:
            # إذا ارتفع السعر لأعلى من السابق، نرفع الوقف معه لحماية الأرباح!
            if current_price > position['highest_price']:
                position['highest_price'] = current_price
                # الوقف الجديد يتحرك خلف السعر بفاصل 0.1% فقط
                new_stop = current_price * 0.9990
                if new_stop > position['stop']:
                    position['stop'] = new_stop
                    print(f"📈 [{now}] السعر ارتفع إلى ${current_price:.2f}! تم رفع الوقف تلقائياً لحماية الأرباح إلى: ${position['stop']:.2f}")

            pnl = (current_price - position['entry']) * (position['amount'] / position['entry'])
            total_balance = wallet['USD'] + pnl
            
            print(f"📊 [{now}] السعر: ${current_price:.2f} | RSI: {rsi:.1f} | الأرباح: ${pnl:+.2f} | الرصيد: ${total_balance:.2f}")
            
            # الخروج عند ضرب الوقف المتحرك أو الهدف
            if current_price >= position['target'] or current_price <= position['stop']:
                wallet['USD'] += pnl
                status = "🎉 تم تحقيق الهدف بنجاح!" if current_price >= position['target'] else "🛡️ خروج ملاحق الأرباح (صفقة محصنة)"
                print(f"\n{status} | النتيجة: ${pnl:+.2f} | الرصيد الجديد: ${wallet['USD']:.2f}\n" + "="*65)
                position = None

        time.sleep(5)

except KeyboardInterrupt:
    print(f"\n🛑 تم إيقاف البوت | الرصيد النهائي: ${wallet['USD']:.2f}")
