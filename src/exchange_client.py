import ccxt
from src.config import API_KEY, API_SECRET

def get_exchange():
    return ccxt.bybit({
        "apiKey": API_KEY,
        "secret": API_SECRET,
        "enableRateLimit": True,
        "options": {
            "defaultType": "spot"
        }
    })
