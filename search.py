
from dataclasses import dataclass
import chess

@dataclass
class SearchConfig:
    alpha_beta: bool = True
    order_moves: bool = True
    quiescence: bool = True
    exact_root: bool = False

@dataclass
class SearchResult:
    move: chess.Move | None
    score: float
    line: list
    nodes: int
    capture_nodes: int
    seconds: float
    root_scores: dict

