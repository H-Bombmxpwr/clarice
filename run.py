"""Entry point for Clarice - Lichess Opening Training Bot."""

import logging
import os
import shutil
import sys

from dotenv import load_dotenv

from clarice.bot import ClariceBot

# Stockfish search paths in priority order
STOCKFISH_SEARCH = [
    "stockfish/stockfish/stockfish-windows-x86-64-avx2.exe",  # local Windows
    "/usr/games/stockfish",                                     # apt package (Railway/Linux)
]


def _find_stockfish() -> str | None:
    """Find Stockfish from env var, search paths, or PATH."""
    # 1. Explicit env var
    env_path = os.getenv("STOCKFISH_PATH")
    if env_path:
        abspath = os.path.abspath(env_path)
        if os.path.isfile(abspath):
            return abspath

    # 2. Known locations
    for p in STOCKFISH_SEARCH:
        abspath = os.path.abspath(p)
        if os.path.isfile(abspath):
            return abspath

    # 3. On PATH (e.g. Railway apt install)
    found = shutil.which("stockfish")
    if found:
        return found

    return None


def main():
    load_dotenv()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    token = os.getenv("LICHESS_BOT_TOKEN")
    if not token:
        print("Error: LICHESS_BOT_TOKEN not set.")
        print("Set it as an environment variable or in a .env file.")
        sys.exit(1)

    stockfish_path = _find_stockfish()
    if not stockfish_path:
        print("Error: Stockfish not found.")
        print("Install it via apt (Linux) or download from https://stockfishchess.org/download/")
        sys.exit(1)

    logging.info("Using Stockfish at %s", stockfish_path)

    bot = ClariceBot(token, stockfish_path)
    try:
        bot.start()
    except KeyboardInterrupt:
        logging.info("Shutting down...")
    finally:
        bot.engine.quit()


if __name__ == "__main__":
    main()
