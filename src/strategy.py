import pandas as pd

def get_sma(exchange, symbol: str, timeframe: str, period: int):
    candles = exchange.fetch_ohlcv(symbol, timeframe, limit=period + 1)
    df = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["sma"] = df["close"].rolling(window=period).mean()
    return df["sma"].iloc[-1]

def get_signal(current_price: float, sma: float, buy_threshold: float, sell_threshold: float) -> str | None:
    diff = (current_price - sma) / sma

    if diff <= -buy_threshold:
        return "buy"
    if diff >= sell_threshold:
        return "sell"
    return None