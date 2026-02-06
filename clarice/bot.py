"""Lichess event loop, challenge handling, and game threads."""

import logging
import threading
import time
import chess
import berserk

from clarice.engine import Engine
from clarice.explorer import query_masters_alternatives, query_opening_name
from clarice.game_session import GameSession
from clarice.move_picker import MovePicker
from clarice.coach import parse_command

log = logging.getLogger(__name__)

CHAT_DELAY = 1.0  # seconds between sequential chat messages


class ClariceBot:
    """Main bot that streams Lichess events and manages games."""

    def __init__(self, token: str, stockfish_path: str):
        session = berserk.TokenSession(token)
        self.client = berserk.Client(session)
        self.engine = Engine(stockfish_path)
        self.move_picker = MovePicker(self.engine)
        self.games: dict[str, GameSession] = {}
        self._bot_id: str | None = None

    def start(self):
        """Connect to Lichess and start streaming events."""
        account = self.client.account.get()
        self._bot_id = account["id"]
        log.info("Logged in as %s", self._bot_id)

        self.engine.start()

        log.info("Streaming events...")
        for event in self.client.bots.stream_incoming_events():
            etype = event.get("type")
            if etype == "challenge":
                self._handle_challenge(event["challenge"])
            elif etype == "gameStart":
                game_id = event["game"]["gameId"]
                t = threading.Thread(
                    target=self._play_game, args=(game_id,), daemon=True
                )
                t.start()
            elif etype == "gameFinish":
                game_id = event["game"]["gameId"]
                self.games.pop(game_id, None)

    def _handle_challenge(self, challenge: dict):
        """Accept or decline incoming challenges."""
        cid = challenge["id"]
        variant = challenge.get("variant", {}).get("key", "")
        if variant != "standard":
            log.info("Declining challenge %s: variant %s", cid, variant)
            self.client.bots.decline_challenge(cid, reason="standard")
            return
        log.info("Accepting challenge %s", cid)
        try:
            self.client.bots.accept_challenge(cid)
        except berserk.exceptions.ResponseError as e:
            log.warning("Could not accept challenge %s: %s", cid, e)

    def _play_game(self, game_id: str):
        """Run a single game in its own thread."""
        log.info("Starting game %s", game_id)
        session = None

        try:
            for event in self.client.bots.stream_game_state(game_id):
                etype = event.get("type")

                if etype == "gameFull":
                    # Initialize session
                    white_id = event.get("white", {}).get("id", "")
                    bot_color = chess.WHITE if white_id == self._bot_id else chess.BLACK
                    session = GameSession(game_id, bot_color)
                    self.games[game_id] = session

                    # Send color-aware intro
                    bot_is_white = bot_color == chess.WHITE
                    for msg in session.coach.intro_messages(bot_is_white, session.strength):
                        self._send_chat(game_id, msg)
                        time.sleep(CHAT_DELAY)

                    # Replay existing moves (for reconnection)
                    state = event.get("state", {})
                    moves_uci = state.get("moves", "").split()
                    for uci in moves_uci:
                        if uci:
                            session.push_uci(uci)

                    # Only move if opening is already set (e.g. reconnection)
                    if session.opening and session.is_bot_turn and not session.board.is_game_over():
                        self._make_move(session)

                elif etype == "gameState":
                    if session is None:
                        continue
                    status = event.get("status", "started")
                    if status != "started":
                        log.info("Game %s ended: %s", game_id, status)
                        break

                    # Sync board state from the full move list
                    moves_uci = event.get("moves", "").split()
                    old_count = len(session.move_list)
                    self._sync_board(session, moves_uci)
                    new_count = len(session.move_list)

                    if session.board.is_game_over():
                        continue

                    # After any new move, check if we've entered a named variation
                    if new_count > old_count:
                        self._announce_variation(session)

                    if session.is_bot_turn:
                        # Opponent just moved — show alternatives for their move
                        if new_count > old_count:
                            self._send_alternatives(session)

                        if not session.opening:
                            # Remind them to pick an opening
                            self._send_chat(session.game_id,
                                            "Pick an opening first! Type 'kid', 'caro', or 'english' in chat.")
                        else:
                            self._make_move(session)

                elif etype == "chatLine":
                    if session is None:
                        continue
                    username = event.get("username", "")
                    if username == self._bot_id:
                        continue  # Ignore our own messages
                    text = event.get("text", "")
                    self._handle_chat(session, text)

        except Exception as e:
            log.error("Error in game %s: %s", game_id, e, exc_info=True)
        finally:
            self.games.pop(game_id, None)
            log.info("Game thread %s finished", game_id)

    def _sync_board(self, session: GameSession, moves_uci: list[str]):
        """Sync the session board to match the server's move list."""
        current_count = len(session.move_list)
        if len(moves_uci) > current_count:
            for uci in moves_uci[current_count:]:
                session.push_uci(uci)

    def _make_move(self, session: GameSession):
        """Pick and play a move."""
        move, opening_name = self.move_picker.pick_move(session)
        uci_str = move.uci()
        session.push_move(move)
        try:
            self.client.bots.make_move(session.game_id, uci_str)
        except berserk.exceptions.ResponseError as e:
            log.error("Failed to make move %s in game %s: %s",
                      uci_str, session.game_id, e)
            return
        # Check if our move entered a new named variation
        self._announce_variation(session)
        # After our move, send a hint for the opponent
        self._send_hint_after_our_move(session)

    def _handle_chat(self, session: GameSession, text: str):
        """Process a chat command and respond."""
        action = parse_command(text)

        if action.kind == "opening":
            session.opening = action.value
            msg = session.coach.opening_set_message(action.value, session.strength)
            self._send_chat(session.game_id, msg)
            # Now that opening is set, make a move if it's our turn
            if session.is_bot_turn and not session.board.is_game_over():
                self._make_move(session)

        elif action.kind == "strength":
            session.strength = action.value
            msg = session.coach.strength_set_message(action.value)
            self._send_chat(session.game_id, msg)

        elif action.kind == "hints":
            session.hints_enabled = action.value
            msg = session.coach.hints_toggle_message(action.value)
            self._send_chat(session.game_id, msg)

        elif action.kind == "help":
            msg = session.coach.help_message()
            self._send_chat(session.game_id, msg)

    def _announce_variation(self, session: GameSession):
        """Query masters DB for the current opening name and announce if new."""
        if not session.uci_moves:
            return
        name = query_opening_name(session.uci_moves)
        if name:
            msg = session.coach.variation_message(name)
            if msg:
                self._send_chat(session.game_id, msg)

    def _send_alternatives(self, session: GameSession):
        """After the opponent moves, show what masters played in that position."""
        if session.board.is_game_over():
            return
        # We want alternatives for the position BEFORE the opponent's last move
        # i.e. what could they have played instead?
        # The uci_moves list includes their move already, so use all moves up
        # to but not including the last one to query what was available.
        if len(session.uci_moves) < 1:
            return
        uci_before = session.uci_moves[:-1]
        user_san = session.move_list[-1]  # The move the user just played

        alts = query_masters_alternatives(uci_before, top_n=4)
        if alts:
            msg = session.coach.alternatives_message(user_san, alts)
            if msg:
                self._send_chat(session.game_id, msg)

    def _send_hint_after_our_move(self, session: GameSession):
        """After the bot moves, analyze and hint what the opponent should consider."""
        if not session.hints_enabled:
            return
        if session.board.is_game_over():
            return
        try:
            best = self.engine.get_best_move(session.board, time_limit=0.5)
            san = session.board.san(best)
            msg = session.coach.hint_message(san)
            if msg:
                self._send_chat(session.game_id, msg)
        except Exception as e:
            log.warning("Hint generation failed: %s", e)

    def _send_chat(self, game_id: str, message: str):
        """Send a chat message in a game."""
        try:
            self.client.bots.post_message(game_id, message)
        except berserk.exceptions.ResponseError as e:
            log.warning("Failed to send chat in game %s: %s", game_id, e)
