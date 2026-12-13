
from dataclasses import dataclass
import chess
from evaluate import evaluate

@dataclass(frozen=True)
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

def search(board, depth, weights, config=SearchConfig()):
    nodes = 0
    if depth < 1:
        raise ValueError("depth must be bigger than 1")
    
    def negamax(depth):
        nonlocal nodes
        if depth == 0:
            return evaluate(board, weights)[1]  # score for the side to move
        best = -float("inf")

        for move in board.legal_moves:
            board.push(move)
            nodes += 1
            score = -negamax(depth - 1)
            board.pop() 
            best = max(best, score)
        return best
    
    best_score = -float("inf")
    best_move = None

    for move in board.legal_moves:
        board.push(move)
        nodes += 1
        score = -negamax(depth - 1)
        board.pop()
        if score > best_score:
            best_score = score
            best_move = move

    return SearchResult(best_move, best_score, [], nodes)