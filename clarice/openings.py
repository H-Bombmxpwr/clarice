"""Opening definitions — steering moves and metadata.

The actual opening theory comes from the Lichess Masters database.
This module only defines:
  - Which first moves to force (to enter the desired opening)
  - Bot color
  - A display name
"""


OPENINGS = {
    "kid": {
        "name": "King's Indian Defense",
        "bot_color": "white",
        # Steering: force 1.d4, then 2.c4, then 3.Nc3 to enter KID territory.
        # Keys are SAN move-list tuples, values are the forced move (SAN).
        # Only used when there's a specific move the bot MUST play to stay in
        # the opening. After these, the masters DB takes over.
        "steering": {
            (): "d4",           # 1.d4
            ("d4", "Nf6"): "c4",  # 2.c4
            ("d4", "d6"): "c4",
            ("d4", "g6"): "c4",
        },
    },
    "caro": {
        "name": "Caro-Kann Defense",
        "bot_color": "white",
        "steering": {
            (): "e4",           # 1.e4
        },
    },
    "english": {
        "name": "English Opening",
        "bot_color": "black",
        "steering": {},         # No forced moves — we respond to 1.c4
    },
}


def get_steering_move(opening_name: str, move_list: list[str]) -> str | None:
    """Return a forced steering move (SAN) if one exists, else None."""
    opening = OPENINGS.get(opening_name)
    if opening is None:
        return None
    return opening["steering"].get(tuple(move_list))
