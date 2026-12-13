import chess
from evaluate import ZERO_WEIGHTS
from search import search
from evaluate import evaluate
from tables import HAND_SET
from search import SearchConfig
from search import order


NO_CAPTURES = SearchConfig(quiescence=False)
MINIMAX = SearchConfig(alpha_beta=False, quiescence=False)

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

for depth in (1, 2, 3):
    a = search(chess.Board(), depth, HAND_SET, MINIMAX)
    b = search(chess.Board(), depth, HAND_SET)
    print(depth, a.move, round(a.score, 3), a.nodes, "|", b.move, round(b.score, 3), b.nodes)

b = chess.Board("4k3/8/8/1p1q4/4P3/2N5/8/3QK3 w - - 0 1")
print(*order(b, b.legal_moves)[:4])

kiwi = chess.Board("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1")
for config in (SearchConfig(alpha_beta=False, order_moves=False, quiescence=False), SearchConfig(order_moves=False, quiescence=False), SearchConfig()):
    r = search(kiwi, 3, HAND_SET, config)
    print(r.move, round(r.score, 3), r.nodes)



trade = chess.Board("4k3/8/4p3/3p4/8/8/8/3QK3 w - - 0 1")
for config in (NO_CAPTURES, SearchConfig()):
    r = search(trade, 1, ZERO_WEIGHTS, config)
    print(r.move, r.score)
for config in (NO_CAPTURES, SearchConfig()):
    r = search(kiwi, 3, HAND_SET, config)
    print(r.move, round(r.score, 3), *r.line)