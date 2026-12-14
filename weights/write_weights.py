import json
import os

WEIGHTS_DIR = os.path.dirname(os.path.abspath(__file__))

def save_weights(weights, games):
    path = os.path.join(WEIGHTS_DIR, f"weights_{games:05d}.json")
    with open(path, "w") as f:
        json.dump({"games": games, "weights": weights}, f, indent=2)

def load_weights(path):
    with open(path) as f:
        data = json.load(f)
    assert len(data["weights"]) == 192
    return data["weights"]