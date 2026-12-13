"""Tests our engine by playing many matches against stockfish"""
import chess
import shutil
import chess.engine
import os

from evaluate import ZERO_WEIGHTS
from search import search
from openings.opening_loader import get_test
from weights.write_weights import load_weights, WEIGHTS_DIR


def make_stockfish(skill=None, elo=None):
    sf = chess.engine.SimpleEngine.popen_uci(shutil.which("stockfish"))
    if elo is not None:
        sf.configure({"UCI_LimitStrength": True, "UCI_Elo": elo})
    elif skill is not None:
        sf.configure({"Skill Level": skill})
    return sf

def play_opening(pgn):
    board = chess.Board()
    for move in pgn.split():
        if '.' in move:
            continue
        board.push_san(move)
    return board

def play():
    engine_wins = 0
    draws = 0
    games_played = 0

    openings = get_test()
    openings = {opening["pgn"]: opening["name"] for opening in openings}

    weights = load_weights(os.path.join(WEIGHTS_DIR, "weights_00500.json"))

    sf = make_stockfish(skill=0) # skill on a 0-20 scale, 0 is weaker
    for i, (pgn, name) in enumerate(openings.items()):
        engine_color = i % 2
        print(f"Playing the {name}\nEngine is playing as {"Black" if engine_color == 0 else "White"}")
        board = play_opening(pgn)

        while not board.is_game_over():
            if engine_color == board.turn:
                move = search(board, 2, weights)
                board.push(move.move)
            else:
                result = sf.play(board, chess.engine.Limit(depth=5)) # change depth if want
                board.push(result.move)

        games_played = games_played + 1
        outcome = board.outcome()
        if outcome.winner is None:
            print(f"Game {i}: Draw")
            draws = draws + 1
        elif outcome.winner == engine_color:
            print(f"Game {i}: Engine won")
            engine_wins = engine_wins + 1
        else:
            print(f"Game {i}: Engine lost")

    print(f"Games Played: {games_played}\nWins: {engine_wins}\nLosses: {games_played - engine_wins - draws}\nDraws: {draws}\n")
    return games_played, games_played - engine_wins - draws, draws

if __name__ == "__main__":
    play()