import os

import chess

from weights.write_weights import load_weights, WEIGHTS_DIR

from evaluate import ZERO_WEIGHTS
from tables import HAND_SET
from openings.opening_loader import get_train
from play import opening_board, play_game
import random

openings = get_train()
draws = 0
white_wins = 0
black_wins = 0
games_played = 0

for i, opening in enumerate(openings[:250]):
    board = opening_board(opening["pgn"])
    white_weights = load_weights(os.path.join(WEIGHTS_DIR, "weights_70000.json"))
    black_weights = HAND_SET
    result, _ = play_game(board, white_weights, black_weights, 2, random.Random(i))
    games_played+=1
    if result == 0:
        draws += 1
        print(f"Game {games_played}: Draw")
    else:
        if result == 1:
            white_wins += 1
            print(f"Game {games_played}: White won")
        else:
            black_wins += 1
            print(f"Game {games_played}: Black won")

    record = f"White {white_wins} - Black {black_wins} - Draws {draws}"
    print(f"Current Record: {record}")

print(f"Games Played: {games_played}\nWhite wins: {white_wins}\nBlack wins: {black_wins}\nDraws: {draws}\n")
