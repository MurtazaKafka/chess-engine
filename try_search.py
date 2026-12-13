import chess
from evaluate import ZERO_WEIGHTS
from search import search
from evaluate import evaluate
from tables import HAND_SET

for depth in (1, 2, 3):
    print(search(chess.Board(), depth, ZERO_WEIGHTS).nodes)

r = search(chess.Board("4k3/8/8/3q4/8/8/8/3QK3 w - - 0 1"), 1, ZERO_WEIGHTS)
print(r.move, r.score)

mate1 = chess.Board("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
r = search(mate1, 1, ZERO_WEIGHTS); print(r.move, r.score)
r = search(mate1, 3, ZERO_WEIGHTS); print(r.move, r.score)

mate2 = chess.Board("7k/8/8/8/8/8/R7/1R4K1 w - - 0 1")
r = search(mate2, 3, ZERO_WEIGHTS); print(r.move, r.score)

stalemate = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
r = search(stalemate, 2, ZERO_WEIGHTS); print(r.move, r.score)

r = search(mate2, 3, ZERO_WEIGHTS)
print(*r.line)

r = search(chess.Board(), 3, HAND_SET)
print(*r.line, round(r.score, 3))
leaf = chess.Board()
for move in r.line:
    leaf.push(move)
print(round(evaluate(leaf, HAND_SET)[0], 3))
