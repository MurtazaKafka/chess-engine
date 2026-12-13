from evaluate import ZERO_WEIGHTS
from tables import HAND_SET
from openings.opening_loader import get_train
from play import opening_board, play_game
import random

openings = get_train()

for i, opening in enumerate(openings[:5]):
    board = opening_board(opening["pgn"])
    result = play_game(board, ZERO_WEIGHTS, ZERO_WEIGHTS, 2, random.Random(i))
    print(result, board.ply())
