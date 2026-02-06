"""Per-game state management."""

import chess
from clarice.coach import Coach


class GameSession:
    """Tracks state for a single game."""

    def __init__(self, game_id: str, bot_color: chess.Color):
        self.game_id = game_id
        self.bot_color = bot_color  # chess.WHITE or chess.BLACK
        self.board = chess.Board()
        self.opening: str | None = None  # "kid", "caro", "english"
        self.strength: int = 1400
        self.hints_enabled: bool = False
        self.coach = Coach()
        self.move_list: list[str] = []  # SAN moves in order
        self.uci_moves: list[str] = []  # UCI moves in order (for masters API)
        self._last_variation: str | None = None

    @property
    def is_bot_turn(self) -> bool:
        return self.board.turn == self.bot_color

    def push_move(self, move: chess.Move):
        """Push a move onto the board and update move lists."""
        san = self.board.san(move)
        uci = move.uci()
        self.board.push(move)
        self.move_list.append(san)
        self.uci_moves.append(uci)

    def push_uci(self, uci: str) -> chess.Move:
        """Parse a UCI string, push it, and return the Move."""
        move = chess.Move.from_uci(uci)
        # Validate it's legal (handles promotions etc.)
        if move not in self.board.legal_moves:
            # Try adding queen promotion
            promo_move = chess.Move.from_uci(uci + "q")
            if promo_move in self.board.legal_moves:
                move = promo_move
        self.push_move(move)
        return move
