
from dataclasses import dataclass
import chess
from evaluate import evaluate

MATE = 1000

@dataclass(frozen=True)
class SearchConfig:
    alpha_beta: bool = True
    order_moves: bool = True
    quiescence: bool = True

@dataclass
class SearchResult:
    move: chess.Move | None
    score: float
    line: list
    nodes: int

def order(board, moves):
    def key(move):
        if not board.is_capture(move): return 0
        victim = board.piece_type_at(move.to_square) or chess.PAWN
        attacker = board.piece_type_at(move.from_square)
        return 10 * victim - attacker

    return sorted(moves, key=key, reverse=True)

    # key(move):
        # if move is not a captur: return 0
        # victim = type of the piece on the target sqaure
        # attacker = type of the piece that moves
        # return 10 * victim - attacker
    # return the moves sorted by key, biggest first
    pass

def search(board, depth, weights, config=SearchConfig()):
    nodes = 0
    if depth < 1:
        raise ValueError("depth must be bigger than 1")
    
    def negamax(depth, ply, alpha, beta):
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
        moves = order(board, board.legal_moves) if config.order_moves else board.legal_moves

        for move in moves:
            board.push(move)
            nodes += 1
            score, line = negamax(depth - 1, ply + 1, -beta, -alpha)
            score = -score
            board.pop() 

            if score > best:
                best = score
                best_line = [move] + line
                alpha = max(alpha, score)
                if config.alpha_beta and alpha >= beta:
                    break
        return best, best_line
    
    score, line = negamax(depth, 0, -float("inf"), float("inf"))
    move = line[0] if line else None
    return SearchResult(move, score, line, nodes)