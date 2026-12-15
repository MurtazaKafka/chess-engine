# Shatranj: A Chess Engine from Scratch

By Murtaza Nikzad and Tyler Thompson. CSC 370 Machine Reasoning, Davidson College, Fall 2026.

Shatranj (شطرنج) is the ancient game that became chess. Chess is a perfect-information, zero-sum game. We built an engine that searches with negamax, scores positions with 192 weights, and learns those weights with TD learning from self-play.

## Research questions

1. Do TD-learned weights beat hand-set weights, and how long does it take?
2. What patterns appear in the piece weights as training goes on?

## How it works

**Search** (`search.py`)
- Negamax: minimax written as one function.
- Alpha-beta pruning, with captures tried first (most valuable victim, least valuable attacker).
- Capture search at the leaves, so the engine doesn't stop in the middle of a trade (the horizon effect).

**Evaluate** (`evaluate.py`)
- Fixed piece values plus a linear sum: score = material + Σ wᵢ fᵢ.
- 192 weights: one per piece type per square, with the left and right halves of the board sharing weights (6 × 32).

**Train** (`train.py`): TDLeaf(λ), as in KnightCap.
1. Start with all 192 weights at zero.
2. Start each game from a random opening.
3. The engine plays itself at depth 2. For each move, keep the position at the end of its best line (the leaf), and record V = tanh(β × leaf score) from White's side.
4. When the game ends, record the result: +1 for a White win, −1 for a Black win, 0 for a draw.
5. Update the weights with KnightCap's Eq. 11, using the TD(λ) errors and a gradient step. Then play the next game with the new weights.
6. Save the weights every 500 games.

We use β = 0.25, λ = 0.7, and a learning rate of 0.003.

## Results

**Learned weights against hand-set weights.** Depth 2. Each pair plays the 773 test openings twice, once with each color.

| Matchup | Games | Score | W-L-D |
|---|---|---|---|
| 5k games vs hand-set | 1,546 | 53.5% | 390-283-873 |
| 10k games vs hand-set | 1,546 | 55.0% | 419-266-861 |
| 70k games vs hand-set | 1,546 | 55.9% | 451-270-825 |
| 70k games vs 10k games | 1,546 | 54.1% | 456-330-760 |

**Against Stockfish** (skill 3, depth 5). Our engine searches at depth 2.

| Engine | Games | Score |
|---|---|---|
| Material only | 773 | 2.1% |
| Hand-set | 773 | 16.8% |
| 5k games | 773 | 17.2% |
| 10k games | 773 | 18.7% |
| 70k games | 773 | 19.0% |

**What the weights learned.** The piece values are fixed, but the average of a piece's 32 weights shifts its effective value. After 70k games:

| Piece | Fixed value | Average weight | Effective value |
|---|---|---|---|
| Pawn | 1 | −0.13 | 0.87 |
| Knight | 3.2 | −0.24 | 2.96 |
| Rook | 5 | −0.19 | 4.81 |

The heatmaps are in `results/weights_70000.png` and `results/weights_over_training.gif`.

## Run it

You need Python 3.12 or newer, `pip install chess numpy matplotlib`, and `stockfish` on your PATH for the Stockfish matches.

```bash
python3 train.py        # self-play training; saves weights to weights/ every 500 games
python3 run_matches.py  # our engine against Stockfish on the test openings
python3 results.py      # every match above, plus the heatmaps and results/results.txt
python3 live_view.py    # live boards, and a board to play against the engine, at http://localhost:8000
make                    # viewer, training and Stockfish matches together
```

`train.py` continues from a saved checkpoint. To start from zero, use `ZERO_WEIGHTS` on line 37.

## Files

| File | What it does |
|---|---|
| `search.py` | Negamax, alpha-beta, move ordering, capture search |
| `evaluate.py`, `tables.py` | The evaluation and its 192 features; the hand-set tables |
| `play.py` | Plays one game from an opening |
| `train.py` | TD self-play training |
| `run_matches.py` | Matches against Stockfish |
| `results.py`, `plot_weights.py` | Results, heatmaps and the training GIF |
| `live_view.py` | Live viewer and play page |
| `try_search.py`, `try_play.py` | Quick checks with known answers |
| `openings/` | Lichess openings, split into training and test sets |
| `weights/` | Saved weights |
| `results/` | `results.txt`, heatmap and GIF |

## References

- Baxter, Tridgell and Weaver, KnightCap: https://arxiv.org/pdf/cs.LG/9901002
- Lichess openings: https://github.com/lichess-org/chess-openings
- Michniewski, Simplified Evaluation Function, Chess Programming Wiki: https://chessprogramming.org/Simplified_Evaluation_Function

We used Claude to generate the heatmap GIF, the diagram for the evaluation, and the live viewer. All algorithmic work is our own.
