"""Tests our engine by playing many matches against opponent engine"""
import chess

from openings.opening_loader import get_test

def play_opening(pgn):
    board = chess.Board()
    for move in pgn.split():
        if '.' in move:
            continue
        board.push(move)
    return board

def play():
    engine_wins = 0
    draws = 0
    games_played = 0

    openings = get_test()
    openings = {opening["pgn"]: opening["name"] for opening in openings}
    for i, (pgn, name) in enumerate(openings.items()):
        engine_color = i % 2
        print(f"Playing the {name}\nEngine is playing as {"Black" if engine_color == 0 else "White"}")
        board = play_opening(pgn)

        while not board.is_game_over():
            if engine_color == board.turn:
                # board.push(engine(board))  calls engine with current board state
                pass
            else:
                # board.push(opponent(board)) calls opponent engine with current board state
                pass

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
