import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import ccxt
import time
import pandas as pd
from datetime import datetime

# سيرفر وهمي لإرضاء منصة Render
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
        
        # 2. Bollinger Bands
        sma = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        lower_band = sma - (std * 2)
        upper_band = sma + (std * 2)
        
        return float(rsi.iloc[-1]), float(lower_band.iloc[-1]), float(upper_band.iloc[-1])
    except Exception as e:
        return 50.0, 0.0, 0.0
