"""Stockfish wrapper with UCI_LimitStrength per level."""

import random
import chess
import chess.engine

STRENGTH_LEVELS = {
    1000: {"uci_elo": 1000, "move_time_range": (0.5, 2.0)},
    1400: {"uci_elo": 1400, "move_time_range": (0.5, 2.0)},
    1800: {"uci_elo": 1800, "move_time_range": (0.3, 1.5)},
    2000: {"uci_elo": 2000, "move_time_range": (0.3, 1.5)},
    2200: {"uci_elo": 2200, "move_time_range": (0.2, 1.0)},
    2400: {"uci_elo": 2400, "move_time_range": (0.2, 1.0)},
    2600: {"uci_elo": 2600, "move_time_range": (0.1, 0.8)},
    2800: {"uci_elo": 2800, "move_time_range": (0.1, 0.5)},
}

VALID_LEVELS = sorted(STRENGTH_LEVELS.keys())


class Engine:
    """Manages a Stockfish process with configurable strength."""

    def __init__(self, stockfish_path: str):
        self.path = stockfish_path
        self._engine = None

    def start(self):
        if self._engine is None:
            self._engine = chess.engine.SimpleEngine.popen_uci(self.path)

    def quit(self):
        if self._engine is not None:
            try:
                self._engine.quit()
            except chess.engine.EngineTerminatedError:
                pass
            self._engine = None

    def _configure_strength(self, level: int):
        """Set UCI_LimitStrength and UCI_Elo."""
        cfg = STRENGTH_LEVELS.get(level, STRENGTH_LEVELS[1400])
        self._engine.configure({
            "UCI_LimitStrength": True,
            "UCI_Elo": cfg["uci_elo"],
        })

    def get_move(self, board: chess.Board, level: int) -> chess.Move:
        """Get a move from Stockfish at the given strength level."""
        self.start()
        self._configure_strength(level)
        cfg = STRENGTH_LEVELS.get(level, STRENGTH_LEVELS[1400])
        lo, hi = cfg["move_time_range"]
        move_time = random.uniform(lo, hi)
        result = self._engine.play(board, chess.engine.Limit(time=move_time))
        return result.move

    def get_best_move(self, board: chess.Board, time_limit: float = 0.5) -> chess.Move:
        """Get the best move at full strength (for hints)."""
        self.start()
        self._engine.configure({
            "UCI_LimitStrength": False,
        })
        result = self._engine.play(board, chess.engine.Limit(time=time_limit))
        return result.move
