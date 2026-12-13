"""Engine plays itself many times to train weights"""
import random
import chess

from openings.opening_loader import get_test

NUM_GAMES = 100_000
RAND_MOVE = .05

def play_opening(pgn):
    board = chess.Board()
    for move in pgn.split():
        if '.' in move:
            continue
        board.push(move)
    return board

def play():
    openings = get_test()
    openings = {opening["pgn"]: opening["name"] for opening in openings}
    for i in range(NUM_GAMES):
        if random.random() < RAND_MOVE: # 5% of time make random legal move to start game
            board = chess.Board()
            board.push(random.choice(list(board.legal_moves)))
        else: # else start from a random opening
            pgn, name = random.choice(list(openings.items()))
            print(f"Game {i}: Playing the {name}")
            board = play_opening(pgn)

        while not board.is_game_over():
            # board.push(move)
            pass