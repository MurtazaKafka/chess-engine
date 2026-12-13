import chess
from evaluate import ZERO_WEIGHTS
from search import search

for depth in (1, 2, 3):
    print(search(chess.Board(), depth, ZERO_WEIGHTS).nodes)

r = search(chess.Board("4k3/8/8/3q4/8/8/8/3QK3 w - - 0 1"), 1, ZERO_WEIGHTS)
print(r.move, r.score)