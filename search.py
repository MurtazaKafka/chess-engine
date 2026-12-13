
from dataclasses import dataclass
import chess
from evaluate import evaluate

MATE = 1000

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

def search(board, depth, weights):
    nodes = 0
    if depth < 1:
        raise ValueError("depth must be bigger than 1")
    
    def negamax(depth, ply):
        nonlocal nodes

        if not board.legal_moves:
            if board.is_check():
                return -(MATE - ply), []
            else:
                return 0, []

        if depth == 0:
            return evaluate(board, weights)[1], []  # score for the side to move
        best = -float("inf")
        best_line = []

        for move in board.legal_moves:
            board.push(move)
            nodes += 1
            score, line = negamax(depth - 1, ply + 1)
            score = -score
            board.pop() 

            if score > best:
                best = score
                best_line = [move] + line
        return best, best_line
    
    best_score = -float("inf")
    best_move = None
    best_line = []

    for move in board.legal_moves:
        board.push(move)
        nodes += 1
        score, line = negamax(depth - 1, 1)
        score = -score
        board.pop()
        if score > best_score:
            best_score = score
            best_move = move
            best_line = [move] + line

    if best_move is None:
        if board.is_check():
            best_score = -MATE
        else:
            best_score = 0

    return SearchResult(best_move, best_score, best_line, nodes)