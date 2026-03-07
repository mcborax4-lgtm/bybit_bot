import ccxt
import pandas as pd
import time
import logging
import os
import re
from dotenv import load_dotenv
from datetime import datetime

# Загружаем ключи из .env файла
load_dotenv()
API_KEY = os.getenv('BYBIT_API_KEY')
API_SECRET = os.getenv('BYBIT_API_SECRET')

# Настройки для каждой монеты
COINS = [
    {
        'symbol': 'SOL/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.01,    # 1%
        'sell_threshold': 0.01,    # 1%
        'quantity': 0.05,          # количество SOL для сделки
        'enabled': True
    },
    {
        'symbol': 'DOGE/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.015,    # 1.5% (DOGE волатильнее)
        'sell_threshold': 0.015,   # 1.5%
        'quantity': 50,             # количество DOGE для сделки
        'enabled': True
    },
    {
        'symbol': 'ETH/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.008,    # 0.8% (ETH стабильнее)
        'sell_threshold': 0.008,
        'quantity': 0.001,          # количество ETH для сделки
        'enabled': True
    },
    {
        'symbol': 'ADA/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.012,    # 1.2%
        'sell_threshold': 0.012,
        'quantity': 10,             # количество ADA (подстрой под баланс)
        'enabled': True
    },
    {
        'symbol': 'AVAX/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.015,    # 1.5% (AVAX прыгучий)
        'sell_threshold': 0.015,
        'quantity': 0.2,            # количество AVAX
        'enabled': True
    },
    {
        'symbol': 'TON/USDT',
        'timeframe': '1h',
        'sma_period': 20,
        'buy_threshold': 0.012,    # 1.2%
        'sell_threshold': 0.012,
        'quantity': 1,              # количество TON (у тебя ~2.9, можно по 1)
        'enabled': True
    }
]

CHECK_INTERVAL = 10  # проверять каждые 10 секунд (для всех монет)

# Настройка логирования
logging.basicConfig(
    filename=f'logs/multi_bot_{datetime.now().strftime("%Y%m%d")}.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# Инициализация биржи Bybit
exchange = ccxt.bybit({
    'apiKey': API_KEY,
    'secret': API_SECRET,
    'enableRateLimit': True,
    'options': {
        'defaultType': 'spot'
    }
})

# После инициализации exchange
try:
    server_time = exchange.fetch_time()
    local_time = int(time.time() * 1000)
    diff = server_time - local_time
    print(f"🕒 Расхождение времени с биржей: {diff} мс")
    if abs(diff) > 5000:
        print("⚠️ Расхождение больше 5 секунд! Синхронизируй часы Windows.")
except Exception as e:
    logging.error(f"Time sync error: {e}")


def get_sma(symbol, timeframe, period):
    """Получает исторические свечи и рассчитывает SMA для конкретной монеты"""
    try:
        candles = exchange.fetch_ohlcv(symbol, timeframe, limit=period + 1)
        df = pd.DataFrame(candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['sma'] = df['close'].rolling(window=period).mean()
        sma = df['sma'].iloc[-1]
        return sma
    except Exception as e:
        logging.error(f"Ошибка получения SMA для {symbol}: {e}")
        return None


def get_balance(coin_symbol):
    """Получает баланс USDT и конкретной монеты"""
    try:
        balance = exchange.fetch_balance()
        base_currency = coin_symbol.split('/')[0]  # Например, SOL из SOL/USDT
        usdt = balance['USDT']['free'] if 'USDT' in balance else 0
        coin = balance[base_currency]['free'] if base_currency in balance else 0
        return usdt, coin
    except Exception as e:
        logging.error(f"Ошибка получения баланса: {e}")
        return 0, 0


def create_order(symbol, side, amount):
    """Создаёт рыночный ордер на покупку/продажу"""
    try:
        if side == 'buy':
            order = exchange.create_market_buy_order(symbol, amount)
        elif side == 'sell':
            order = exchange.create_market_sell_order(symbol, amount)
        logging.info(f"Ордер {side} {amount} {symbol} выполнен: {order}")
        print(f"✅ {side.upper()} {amount} {symbol} по рыночной цене")
    except Exception as e:
        logging.error(f"Ошибка создания ордера {side} для {symbol}: {e}")


def check_coin(coin):
    """Проверяет условия для одной монеты и торгует если надо"""
    symbol = coin['symbol']
    timeframe = coin['timeframe']
    sma_period = coin['sma_period']
    buy_threshold = coin['buy_threshold']
    sell_threshold = coin['sell_threshold']
    quantity = coin['quantity']

    try:
        # 1. Получаем текущую цену
        ticker = exchange.fetch_ticker(symbol)
        current_price = ticker['last']

        # 2. Получаем SMA
        sma = get_sma(symbol, timeframe, sma_period)
        if sma is None:
            return

        # 3. Получаем баланс
        usdt, coin_balance = get_balance(symbol)

        # 4. Рассчитываем отклонение
        diff = (current_price - sma) / sma

        logging.info(
            f"{symbol}: Цена: {current_price:.4f}, SMA: {sma:.4f}, Откл: {diff:.4f}, USDT: {usdt:.2f}, {symbol[:3]}: {coin_balance:.4f}")

        # 5. Проверяем условия
        if diff <= -buy_threshold and usdt > quantity * current_price:
            create_order(symbol, 'buy', quantity)
            logging.info(f"🔥 ПОКУПКА {symbol} по цене {current_price}")

        elif diff >= sell_threshold and coin_balance >= quantity:
            create_order(symbol, 'sell', quantity)
            logging.info(f"💰 ПРОДАЖА {symbol} по цене {current_price}")

    except Exception as e:
        logging.error(f"Ошибка при проверке {symbol}: {e}")


def main():
    logging.info("Мульти-бот запущен")
    print("🚀 Мульти-бот запущен, следим за монетами:")
    for coin in COINS:
        if coin['enabled']:
            print(f"   - {coin['symbol']} (порог {coin['buy_threshold'] * 100}%)")

    while True:
        try:
            # Проходим по всем включенным монетам
            for coin in COINS:
                if coin['enabled']:
                    check_coin(coin)
                    time.sleep(1)  # небольшая пауза между монетами чтоб не забанили

            # Ждём до следующего цикла
            sleep_time = max(1, CHECK_INTERVAL - len([c for c in COINS if c['enabled']]))
            time.sleep(sleep_time)

        except KeyboardInterrupt:
            logging.info("Бот остановлен вручную")
            print("\n🛑 Бот остановлен")
            break
        except Exception as e:
            logging.error(f"Необработанная ошибка: {e}")
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
