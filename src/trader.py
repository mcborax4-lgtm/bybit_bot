import logging
from src.strategy import get_sma, get_signal

def get_balance(exchange, coin_symbol: str):
    balance = exchange.fetch_balance()
    base_currency = coin_symbol.split("/")[0]
    usdt = balance["USDT"]["free"] if "USDT" in balance else 0
    coin = balance[base_currency]["free"] if base_currency in balance else 0
    return usdt, coin

def create_order(exchange, symbol: str, side: str, amount: float):
    if side == "buy":
        return exchange.create_market_buy_order(symbol, amount)
    return exchange.create_market_sell_order(symbol, amount)

def check_coin(exchange, coin: dict):
    symbol = coin["symbol"]
    timeframe = coin["timeframe"]
    sma_period = coin["sma_period"]
    buy_threshold = coin["buy_threshold"]
    sell_threshold = coin["sell_threshold"]
    quantity = coin["quantity"]

    ticker = exchange.fetch_ticker(symbol)
    current_price = ticker["last"]

    sma = get_sma(exchange, symbol, timeframe, sma_period)
    if sma is None:
        return

    usdt, coin_balance = get_balance(exchange, symbol)
    signal = get_signal(current_price, sma, buy_threshold, sell_threshold)

    logging.info(
        f"{symbol}: price={current_price:.4f}, sma={sma:.4f}, usdt={usdt:.2f}, balance={coin_balance:.6f}"
    )

    if signal == "buy" and usdt > quantity * current_price:
        create_order(exchange, symbol, "buy", quantity)
        logging.info(f"BUY {symbol} at {current_price}")

    elif signal == "sell" and coin_balance >= quantity:
        create_order(exchange, symbol, "sell", quantity)
        logging.info(f"SELL {symbol} at {current_price}")