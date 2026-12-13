import chess
from search import search
from evaluate import evaluate, ZERO_WEIGHTS

def opening_board(pgn):
    board = chess.Board()
    for word in pgn.split():
        if word[-1] == ".":
            pass
        else: 
            board.push_san(word)
    return board

def play_game(board, white, black, depth, rng=None):
    leaves = []
    while(not board.is_game_over(claim_draw=True) and board.ply() < 200):
        weights = white if board.turn == chess.WHITE else black
        r = search(board, depth, weights, rng=rng)
        leaf = board.copy(stack=False)
        for move in r.line:
            leaf.push(move)
        white_score = r.score if board.turn == chess.WHITE else -r.score
        leaves.append((white_score, leaf))
        board.push(r.move)
    return game_result(board), leaves

def game_result(board):
    outcome = board.outcome(claim_draw=True)
    if outcome:
        if outcome.winner == chess.WHITE:
            return +1
        if outcome.winner == chess.BLACK:
            return -1
        else:
            return 0
    material = evaluate(board, ZERO_WEIGHTS)[0]

    if material >= 3:
        return +1
    elif material <= -3:
        return -1
    else:
        return 0