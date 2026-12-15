# Openings

Opening positions come from the [Lichess chess-openings dataset](https://github.com/lichess-org/chess-openings/tree/master).

## Source files

`a.tsv` through `e.tsv` are the original Lichess files, organized by opening family (ECO codes A to E).

## Train/test split

All openings from the five files are shuffled together and split at random:

| Split | Openings | Share |
|---|---|---|
| `train.tsv` | 3,092 | 80% |
| `test.tsv` | 773 | 20% |

- **Training** (`train.py`) only uses `train.tsv`.
- **Evaluation** (`run_matches.py`, `results.py`) only uses `test.tsv`, so the engine is never tested on openings it trained on.
- The split uses `SEED = 67`, so running the script again gives the same split.

## Files

| File | Purpose |
|---|---|
| `split_script.py` | Combines `a.tsv`–`e.tsv`, shuffles with `SEED = 67`, and writes `train.tsv` and `test.tsv` |
| `opening_loader.py` | Loads the split files. `get_train()` and `get_test()` return each opening's name and PGN. |

PGNs are unique, so they're used as dictionary keys (`{pgn: name}`) when a script needs to look openings up.