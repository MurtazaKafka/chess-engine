import os
import random

import numpy as np

from run_matches import play as engine_vs_sf
from plot_weights import animate_weights, plot_weights_png
from evaluate import ZERO_WEIGHTS
from tables import HAND_SET
from openings.opening_loader import get_test
from play import opening_board, play_game
from weights.write_weights import load_weights, WEIGHTS_DIR

def piece_vals():
    weights = load_weights(os.path.join(WEIGHTS_DIR, "weights_70000.json"))

    # turn weights into readable arrays by piece
    x = np.array(weights).reshape(6, 8, 4)
    piece_arr = np.concatenate([x, x[:, :, ::-1]], axis=2) # 0:p, 1:n, 2:b, 3:r, 4:q, 5:k

    names = ["Pawn", "Knight", "Bishop", "Rook", "Queen", "King"]
    with open("results.txt", "a") as f:
        f.write("70k piece weight averages\n")
        for i, name in enumerate(names):
            line = f"{name} weight average: {np.mean(piece_arr[i])}"
            print(line)
            f.write(line + "\n")
        f.write("\n")

def play_(weights, label):
    games_played, losses, draws = engine_vs_sf(weights)
    wins = games_played - losses - draws
    score = (wins + 0.5 * draws) / games_played

    with open("results.txt", "a") as f:
        f.write(f"{label} vs Stockfish\n")
        f.write(f"Games played: {games_played}\n")
        f.write(f"Wins: {wins}\n")
        f.write(f"Losses: {losses}\n")
        f.write(f"Draws: {draws}\n")
        f.write(f"Score: {score:.1%}\n\n")

    return wins, losses, draws

def h2h(weights_a, weights_b, a, b):
    openings = get_test()
    a_wins = b_wins = draws = 0

    for i, opening in enumerate(openings):
        board = opening_board(opening["pgn"])
        result, _ = play_game(board, weights_a, weights_b, 2, random.Random(i))
        if result == 0:
            draws += 1
        else:
            if result == 1:
                a_wins += 1
            else:
                b_wins += 1

    games = len(openings)
    score = (a_wins + 0.5 * draws) / games
    with open("results.txt", "a") as f:
        f.write(f"{a} vs {b} (head-to-head, depth {2})\n")
        f.write(f"Games played: {games}\n")
        f.write(f"{a} wins: {a_wins}\n")
        f.write(f"{b} wins: {b_wins}\n")
        f.write(f"Draws: {draws}\n")
        f.write(f"{a} score: {score:.1%}\n\n")
    return a_wins, b_wins, draws

def main():
    animate_weights(WEIGHTS_DIR)
    plot_weights_png(os.path.join(WEIGHTS_DIR, "weights_70000.json"))
    piece_vals()

    for name in ["training_session_1/weights_05000.json",
                 "weights_10000.json",
                 "weights_70000.json"]:
        weights = load_weights(os.path.join(WEIGHTS_DIR, name))
        play_(weights, name)

    play_(HAND_SET, "hand-set")
    play_([0.0] * 192, "material only")

    for name in ["training_session_1/weights_05000.json",
                 "weights_10000.json",
                 "weights_70000.json"]:
        weights = load_weights(os.path.join(WEIGHTS_DIR, name))
        label = f"{int(name[-10:-5]) // 1000}k"  # file name to labe;
        h2h(weights, HAND_SET, f"{label} (White)", "hand-set (Black)")
        h2h(HAND_SET, weights, "hand-set (White)", f"{label} (Black)")

    weights = load_weights(os.path.join(WEIGHTS_DIR, "weights_70000.json"))
    weights_2 = load_weights(os.path.join(WEIGHTS_DIR, "weights_10000.json"))
    h2h(weights, weights_2, f"70k (White)", "10k (Black)")
    h2h(weights_2, weights, "10k (White)", f"70k (Black)")


if __name__ == "__main__":
    main()