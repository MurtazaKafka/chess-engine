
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

def search(board, depth, weights, config=SearchConfig(), rng=None):
    nodes = 0
    if depth < 1:
        raise ValueError("depth must be at least 1")
    
    def negamax(depth, ply, alpha, beta):
        nonlocal nodes

        if not board.legal_moves:
            if board.is_check():
                return -(MATE - ply), []
            else:
                return 0, []

        best = -float("inf")
        best_line = []
        moves = board.legal_moves
        
        if depth == 0:
            best = evaluate(board, weights)[1]
            if not config.quiescence:
                return best, []
            alpha = max(alpha, best)
            if config.alpha_beta and alpha >= beta:
                return best, []
            moves = board.generate_legal_captures()

        if rng and ply == 0:
            moves = list(moves)
            rng.shuffle(moves)

        if config.order_moves:
            moves = order(board, moves)
       
        for move in moves:
            board.push(move)
            nodes += 1
            score, line = negamax(max(depth - 1, 0), ply + 1, -beta, -alpha)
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