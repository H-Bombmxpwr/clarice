"""Move selection pipeline:
   steering move -> masters DB -> lichess player DB -> engine -> random.
"""

import logging
import random
import chess

from clarice.engine import Engine
from clarice.explorer import query_masters, query_lichess
from clarice.openings import get_steering_move
from clarice.game_session import GameSession

log = logging.getLogger(__name__)


class MovePicker:
    """Selects moves for the bot using a priority pipeline."""

    def __init__(self, engine: Engine):
        self.engine = engine

    def pick_move(self, session: GameSession) -> tuple[chess.Move, str | None]:
        """Pick a move. Returns (move, opening_name_or_None).

        The opening_name comes from the masters DB when available,
        so the coach can announce variations dynamically.
        """
        board = session.board

        # 1. Steering move — forced first moves to enter the opening
        move = self._steering_move(session)
        if move:
            log.info("Game %s: steering move %s", session.game_id, move)
            return move, None

        # 2. Lichess Masters database — deep opening theory
        result = self._masters_move(session)
        if result:
            move, opening_name = result
            log.info("Game %s: masters move %s (%s)",
                     session.game_id, move, opening_name or "?")
            return move, opening_name

        # 3. Lichess player database — for positions masters don't reach
        move = self._lichess_move(session)
        if move:
            log.info("Game %s: lichess explorer move %s", session.game_id, move)
            return move, None

        # 4. Stockfish engine
        move = self._engine_move(session)
        if move:
            log.info("Game %s: engine move %s", session.game_id, move)
            return move, None

        # 5. Random legal move (absolute fallback)
        move = random.choice(list(board.legal_moves))
        log.info("Game %s: random fallback move %s", session.game_id, move)
        return move, None

    def _steering_move(self, session: GameSession) -> chess.Move | None:
        """Check if the opening requires a forced steering move."""
        if session.opening is None:
            return None
        san = get_steering_move(session.opening, session.move_list)
        if san is None:
            return None
        try:
            move = session.board.parse_san(san)
            if move in session.board.legal_moves:
                return move
        except (chess.InvalidMoveError, chess.IllegalMoveError):
            pass
        return None

    def _masters_move(self, session: GameSession) -> tuple[chess.Move, str | None] | None:
        """Query the Lichess Masters database."""
        result = query_masters(session.uci_moves, session.strength)
        if result is None:
            return None
        try:
            move = chess.Move.from_uci(result["uci"])
            if move in session.board.legal_moves:
                return move, result.get("opening")
        except (chess.InvalidMoveError, ValueError):
            pass
        return None

    def _lichess_move(self, session: GameSession) -> chess.Move | None:
        """Query the Lichess player database."""
        fen = session.board.fen()
        uci_str = query_lichess(fen, session.strength)
        if uci_str is None:
            return None
        try:
            move = chess.Move.from_uci(uci_str)
            if move in session.board.legal_moves:
                return move
        except (chess.InvalidMoveError, ValueError):
            pass
        return None

    def _engine_move(self, session: GameSession) -> chess.Move | None:
        """Get a move from Stockfish."""
        try:
            return self.engine.get_move(session.board, session.strength)
        except Exception as e:
            log.error("Engine error: %s", e)
            return None
