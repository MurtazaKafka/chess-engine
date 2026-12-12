Openings from lichess openings database: https://github.com/lichess-org/chess-openings/tree/master

random 80/20 train/test split across the 4

SEED is 67 to repeat results

a-e are organized based on family

split_script.py writes a new csv with this split

opening_loader.py turns the csv into a dict with opening name and pgn, pgn's are unique so those are the keys