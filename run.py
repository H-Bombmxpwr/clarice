"""Entry point for Clarice - Lichess Opening Training Bot."""

import logging
import os
import sys

from dotenv import load_dotenv

from clarice.bot import ClariceBot


def main():
    load_dotenv()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    token = os.getenv("LICHESS_BOT_TOKEN")
    if not token:
        print("Error: LICHESS_BOT_TOKEN not set. Copy .env.example to .env and fill it in.")
        sys.exit(1)

    stockfish_path = os.getenv(
        "STOCKFISH_PATH",
        "stockfish/stockfish/stockfish-windows-x86-64-avx2.exe",
    )
    stockfish_path = os.path.abspath(stockfish_path)
    if not os.path.isfile(stockfish_path):
        print(f"Error: Stockfish not found at {stockfish_path}")
        print("Download from https://stockfishchess.org/download/ and place in stockfish/")
        sys.exit(1)

    bot = ClariceBot(token, stockfish_path)
    try:
        bot.start()
    except KeyboardInterrupt:
        logging.info("Shutting down...")
    finally:
        bot.engine.quit()


if __name__ == "__main__":
    main()
