import time
import logging

from src.config import CHECK_INTERVAL, COINS
from src.exchange_client import get_exchange
from src.logger_config import setup_logger
from src.trader import check_coin

def main():
    setup_logger()
    exchange = get_exchange()

    logging.info("Trading bot started")
    print("Trading bot started")

    while True:
        try:
            enabled_coins = [coin for coin in COINS if coin["enabled"]]

            for coin in enabled_coins:
                check_coin(exchange, coin)
                time.sleep(1)

            sleep_time = max(1, CHECK_INTERVAL - len(enabled_coins))
            time.sleep(sleep_time)

        except KeyboardInterrupt:
            logging.info("Bot stopped manually")
            print("Bot stopped")
            break
        except Exception as e:
            logging.error(f"Unhandled error: {e}")
            time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()