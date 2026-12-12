import csv
import random
from pathlib import Path

HERE = Path(__file__).parent
SEED = 67
TRAIN_SPLIT = 0.8

rows = []
header = None
for name in "abcde":
    with open(HERE / f"{name}.tsv", newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        file_header = next(reader)
        if header is None:
            header = file_header
        rows.extend(reader)

random.Random(SEED).shuffle(rows)
cut = int(len(rows) * TRAIN_SPLIT)
splits = {"train.tsv": rows[:cut], "test.tsv": rows[cut:]}

for fname, data in splits.items():
    with open(HERE / fname, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(header)
        writer.writerows(data)
    print(f"{fname}: {len(data)} rows")