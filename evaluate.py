import chess
from chess import WHITE

PIECE_VALUES = {
    1 : 1,   # pawn
    2: 3.2,  # bishop
    3 : 3.3, # knight
    4 : 5,   # rook
    5 : 9,   # queen
    6 : 0    # king
}

ZERO_WEIGHTS = [0] * 192

def get_index(piece, square):
    """
    Gets a piece's index in weights array, board is folded in half vertically
    :param piece: chess piece
    :param square: square of the board piece is on
    :return: index in weights
    """
    rank = chess.square_rank(square)
    file = chess.square_file(square)
    if file >= 4:
        file = 7 - file

    if piece.color == chess.BLACK:
        rank = 7 - rank
    index = (4 * rank) + file + 32 * (piece.piece_type - 1)
    return index

def evaluate(board, weights=ZERO_WEIGHTS):
    """
    Evaluates the score of the current board state
    :param board: current chess board state
    :param weights: weights that score each piece on each index
    :return: total score of board as a tuple: white_score is white's score
             and mover_square is the score of the player to move
    """
    white_score = 0
    for square, piece in board.piece_map().items():
        index = get_index(piece, square)
        white_score +=  ((PIECE_VALUES[piece.piece_type] + weights[index])
                         * ( (-1) ** (piece.color + 1)) )

    mover_score = white_score
    if not board.turn:
        mover_score = -1 * white_score
    return white_score, mover_score

def features(board):
    features = [0] * 192
    for square, piece in board.piece_map().items():
        index = get_index(piece, square)
        features[index] = features[index] + 1 if piece.color == chess.WHITE else features[index] - 1

    return features