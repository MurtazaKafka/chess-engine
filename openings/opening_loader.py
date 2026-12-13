import csv
from pathlib import Path

_DIR = Path(__file__).parent


def _load(fname):
    with open(_DIR / fname, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def get_train():
    """List of {"eco", "name", "pgn"} dicts from train.tsv."""
    return _load("train.tsv")


def get_test():
    """List of {"eco", "name", "pgn"} dicts from test.tsv."""
    return _load("test.tsv")