import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")

CHECK_INTERVAL = 10

COINS = [
    {
        "symbol": "BTC/USDT",
        "timeframe": "1m",
        "sma_period": 20,
        "buy_threshold": 0.01,
        "sell_threshold": 0.01,
        "quantity": 0.001,
        "enabled": True,
    },
]
