"""Chat command parser and coaching message generator."""

import time
from dataclasses import dataclass

from clarice.engine import VALID_LEVELS

MAX_MSG_LEN = 140
MIN_MSG_INTERVAL = 1.5  # seconds between messages


@dataclass
class ChatAction:
    """Result of parsing a chat command."""
    kind: str  # "opening", "strength", "hints", "help", "unknown"
    value: object = None  # opening name, level int, bool, etc.


def parse_command(text: str) -> ChatAction:
    """Parse a chat message into an action."""
    t = text.strip().lower()

    # Opening commands
    if t in ("kid", "kings indian", "king's indian", "kings-indian"):
        return ChatAction("opening", "kid")
    if t in ("caro", "caro-kann", "caro kann", "carokann"):
        return ChatAction("opening", "caro")
    if t in ("english",):
        return ChatAction("opening", "english")

    # Strength
    try:
        level = int(t)
        if level in VALID_LEVELS:
            return ChatAction("strength", level)
    except ValueError:
        pass

    # Hints
    if t in ("hints", "hints on", "hint", "hint on"):
        return ChatAction("hints", True)
    if t in ("hints off", "hint off", "no hints"):
        return ChatAction("hints", False)

    # Help
    if t in ("help", "commands", "?"):
        return ChatAction("help", None)

    return ChatAction("unknown", t)


class Coach:
    """Generates coaching chat messages with rate limiting."""

    def __init__(self):
        self._last_msg_time: float = 0.0
        self._announced_variations: set[str] = set()

    def _truncate(self, msg: str) -> str:
        if len(msg) <= MAX_MSG_LEN:
            return msg
        return msg[:MAX_MSG_LEN - 3] + "..."

    def _can_send(self) -> bool:
        return (time.time() - self._last_msg_time) >= MIN_MSG_INTERVAL

    def _mark_sent(self):
        self._last_msg_time = time.time()

    def intro_messages(self, bot_is_white: bool, strength: int) -> list[str]:
        """Return a list of intro messages tailored to bot color."""
        self._mark_sent()
        color = "White" if bot_is_white else "Black"
        msgs = [f"Hi! I'm Clarice. I'm playing {color}. Current rating: {strength}."]
        if bot_is_white:
            msgs.append(
                "What opening do you want me to play? "
                "'kid' (King's Indian) or 'caro' (Caro-Kann)"
            )
        else:
            msgs.append(
                "What defense do you want me to play? "
                "'english' (English Opening)"
            )
        msgs.append("Set my rating: 1000, 1400, 1800, 2000, 2200, 2400, 2600, or 2800")
        msgs.append("Other commands: 'hints on', 'hints off', 'help'")
        msgs.append("I won't move until you pick an opening. Just type it in chat!")
        return [self._truncate(m) for m in msgs]

    def help_message(self) -> str:
        self._mark_sent()
        return self._truncate(
            "Openings: kid, caro, english | "
            "Strength: 1000/1400/1800/2000/2200/2400/2600/2800 | "
            "hints on/off | help"
        )

    def opening_set_message(self, opening: str, strength: int) -> str:
        self._mark_sent()
        msgs = {
            "kid": f"King's Indian selected (rating {strength}). Let's go!",
            "caro": f"Caro-Kann selected (rating {strength}). Let's go!",
            "english": f"English selected (rating {strength}). Let's go!",
        }
        return self._truncate(msgs.get(opening, f"Opening set to {opening}."))

    def strength_set_message(self, level: int) -> str:
        self._mark_sent()
        return self._truncate(f"Rating set to {level}.")

    def hints_toggle_message(self, enabled: bool) -> str:
        self._mark_sent()
        state = "ON - I'll suggest your best move after I play" if enabled else "OFF"
        return self._truncate(f"Hints {state}.")

    def variation_message(self, variation_name: str) -> str | None:
        """Announce a variation if not already announced. Returns msg or None."""
        if variation_name in self._announced_variations:
            return None
        if not self._can_send():
            return None
        self._announced_variations.add(variation_name)
        self._mark_sent()
        return self._truncate(variation_name)

    def hint_message(self, move_san: str) -> str | None:
        """Generate a hint message if rate limit allows."""
        if not self._can_send():
            return None
        self._mark_sent()
        return self._truncate(f"Hint: consider {move_san}")

    def alternatives_message(self, user_san: str, alternatives: list[dict]) -> str | None:
        """Show what masters played in this position as alternatives.

        alternatives is a list of {"san": str, "games": int}.
        """
        if not alternatives:
            return None
        if not self._can_send():
            return None
        self._mark_sent()
        # Build a compact list: "Alternatives: Nf6 (12k), d5 (8k), e5 (3k)"
        parts = []
        for alt in alternatives:
            games = alt["games"]
            if games >= 1000:
                g = f"{games // 1000}k"
            else:
                g = str(games)
            parts.append(f"{alt['san']}({g})")
        alts_str = ", ".join(parts)
        msg = f"After your {user_san} - masters played: {alts_str}"
        return self._truncate(msg)
