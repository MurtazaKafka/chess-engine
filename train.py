"""Engine plays itself many times to train weights"""
import math
import random

import chess

from live_view import publish

from evaluate import ZERO_WEIGHTS, evaluate, features
from search import search
from openings.opening_loader import get_train
from weights.write_weights import *

NUM_GAMES = 100_000
DEPTH = 2
RAND_MOVE = .01
RAND_OPEN = .05
MAX_MOVES = 200

START_GAMES = 12000 # checkpoint from earlier training session to offset json file names

BETA = .25
LAMBDA = .7
LEARN_RATE = .003

def play_opening(pgn):
    board = chess.Board()
    for move in pgn.split():
        if '.' in move:
            continue
        board.push_san(move)
    return board

def play():
    openings = get_train()
    openings = {opening["pgn"]: opening["name"] for opening in openings}
    # weights = list(ZERO_WEIGHTS)
    weights = load_weights(os.path.join(WEIGHTS_DIR, "training_session_1", "weights_10000.json"))
    for i in range(NUM_GAMES):
        turn_data = []
        #### opening or random move
        if random.random() < RAND_OPEN: # 5% of time make random legal move to start game
            board = chess.Board()
            board.push(random.choice(list(board.legal_moves)))
        else: # else start from a random opening
            pgn, name = random.choice(list(openings.items()))
            print(f"Game {i}: Playing the {name}")
            board = play_opening(pgn)
        #####

        #### Play game
        turn_count = 0
        while not board.is_game_over() and turn_count < MAX_MOVES:
            if random.random() < RAND_MOVE and turn_count < 10:  # 1% of time make random legal move in first 10 turns (relative to opening)
                board.push(random.choice(list(board.legal_moves)))
                publish(board, "train", game=START_GAMES + i)
            else:
                move = search(board, DEPTH, weights)
                leaf = board.copy()
                for m in move.line:
                    leaf.push(m)
                if not leaf.is_game_over():
                    white_score, _ = evaluate(leaf, weights)
                    V = math.tanh(BETA * white_score)
                    turn_data.append((white_score, V, features(leaf)))
                board.push(move.move)
                mover_white = board.turn == chess.BLACK  # the side that just moved
                publish(board, "train", pv=move.line[1:], pv_from="self",
                        game=START_GAMES + i,
                        eval=move.score if mover_white else -move.score)

            turn_count = turn_count + 1
        publish(board, "train", force=True, game=START_GAMES + i)
        ##### game ends

        ########## once game ends calculate weight changes #######
        outcome = board.outcome()
        winner = outcome.winner if outcome else None
        result = 0 if winner is None else (1 if winner == chess.WHITE else -1)
        n = len(turn_data)
        if n == 0: continue

        differences = [0] * n
        for t in range(n):
            _, V_t, _ = turn_data[t]
            if t == n - 1:
                differences[t] = result - V_t
            else:
                _, V_t_prime, _ = turn_data[t + 1]
                differences[t] = V_t_prime - V_t

        errors = [0.0] * n
        errors[n - 1] = differences[n - 1]
        for t in range(n - 2, -1, -1):
            errors[t] = differences[t] + LAMBDA * errors[t + 1]

        changes = [0.0] * 192
        for t in range(n):
            _, V_t, t_features = turn_data[t]
            scale = LEARN_RATE * errors[t] * BETA * (1 - V_t ** 2)
            for w in range(192):
                changes[w] += scale * t_features[w]

        for w in range(192):
            weights[w] = weights[w] + changes[w]
        ####### start next game with new weights ###########

        ###### every 500 games write weights ######
        if (i + 1) % 500 == 0:
            save_weights(weights, i + 1 + START_GAMES)

if __name__ == "__main__":
    play()