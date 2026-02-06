"""Lichess Opening Explorer APIs — Masters DB and player DB.

The Masters database is the primary source for opening moves. It contains
millions of moves from OTB master games and provides deep, theoretically
sound opening lines without needing any hardcoded book.

The Lichess player database is a secondary source filtered by rating band,
used when the masters DB has no data (rare positions, off-book play).
"""

import logging
import random
import requests

log = logging.getLogger(__name__)

MASTERS_URL = "https://explorer.lichess.ovh/masters"
LICHESS_URL = "https://explorer.lichess.ovh/lichess"

RATING_BANDS = {
    1000: "1000,1200",
    1400: "1200,1400,1600",
    1800: "1600,1800,2000",
    2000: "1800,2000,2200",
    2200: "2000,2200,2500",
    2400: "2200,2500",
    2600: "2500",
    2800: "2500",
}

# Minimum number of master games for a move to be considered
MIN_MASTERS_GAMES = 5


def query_masters(uci_moves: list[str], level: int) -> dict | None:
    """Query the Lichess Masters database.

    Uses the `play` parameter (comma-separated UCI moves) which is more
    reliable than FEN for following specific move orders.

    Returns a dict with:
      - "uci": chosen move in UCI
      - "san": chosen move in SAN
      - "opening": opening name from the API (or None)
    Or None if no data.
    """
    params = {"speeds": "ultraBullet,bullet,blitz,rapid,classical,correspondence"}
    if uci_moves:
        params["play"] = ",".join(uci_moves)

    try:
        resp = requests.get(MASTERS_URL, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("Masters query failed: %s", e)
        return None

    moves = data.get("moves", [])
    if not moves:
        return None

    # Filter to moves with enough games
    viable = [m for m in moves if _total_games(m) >= MIN_MASTERS_GAMES]
    if not viable:
        # Fall back to all moves if none meet threshold
        viable = moves

    chosen = _weighted_pick(viable, level)

    # Extract opening name if available
    opening_name = None
    opening_obj = data.get("opening")
    if opening_obj:
        opening_name = opening_obj.get("name")

    return {
        "uci": chosen["uci"],
        "san": chosen["san"],
        "opening": opening_name,
    }


def query_opening_name(uci_moves: list[str]) -> str | None:
    """Query the masters DB just to get the opening name for the current position."""
    params = {}
    if uci_moves:
        params["play"] = ",".join(uci_moves)

    try:
        resp = requests.get(MASTERS_URL, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("Opening name query failed: %s", e)
        return None

    opening_obj = data.get("opening")
    if opening_obj:
        return opening_obj.get("name")
    return None


def query_masters_alternatives(uci_moves: list[str], top_n: int = 4) -> list[dict]:
    """Get the top N moves from the masters DB for a position.

    Returns a list of dicts with "san" and "games" keys, sorted by popularity.
    Used to show the user what alternatives existed at their move.
    """
    params = {}
    if uci_moves:
        params["play"] = ",".join(uci_moves)

    try:
        resp = requests.get(MASTERS_URL, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("Masters alternatives query failed: %s", e)
        return []

    moves = data.get("moves", [])
    if not moves:
        return []

    # Sort by total games descending and take top N
    ranked = sorted(moves, key=lambda m: _total_games(m), reverse=True)
    return [
        {"san": m["san"], "games": _total_games(m)}
        for m in ranked[:top_n]
    ]


def query_lichess(fen: str, level: int) -> str | None:
    """Query the Lichess player database and return a move in UCI, or None."""
    ratings = RATING_BANDS.get(level, "1600,1800,2000")
    params = {
        "fen": fen,
        "ratings": ratings,
        "speeds": "blitz,rapid,classical",
    }
    try:
        resp = requests.get(LICHESS_URL, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("Lichess explorer query failed: %s", e)
        return None

    moves = data.get("moves", [])
    if not moves:
        return None

    chosen = _weighted_pick(moves, level)
    return chosen["uci"]


def _total_games(move: dict) -> int:
    return move.get("white", 0) + move.get("draws", 0) + move.get("black", 0)


def _weighted_pick(moves: list[dict], level: int) -> dict:
    """Pick a move weighted by total game count, with strength-based bias.

    Lower levels flatten the weights (more randomness among master moves).
    Higher levels concentrate on the most popular (strongest) moves.
    """
    totals = [max(_total_games(m), 1) for m in moves]

    if level <= 1400:
        weights = [t ** 0.5 for t in totals]
    elif level >= 2400:
        weights = [t ** 1.5 for t in totals]
    else:
        weights = [float(t) for t in totals]

    return random.choices(moves, weights=weights, k=1)[0]
