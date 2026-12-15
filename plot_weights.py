"""
This file was created by Claude.
No algorithmic work central to the project is performed, it is solely utilized
as a visualizer to animate weight changes over time
"""

import glob
import json
import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

# results/ next to this file, so the GIF lands in the same place wherever you run from
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def animate_weights(weights_dir, out=os.path.join(RESULTS_DIR, "weights_over_training.gif"), fps=8,
                    first_run="training_session_1", switch_at=10000, show=True):
    """Animate the learned piece-square weights across every saved checkpoint.

    Takes checkpoints from weights_dir/first_run up to switch_at games, then the
    checkpoints directly in weights_dir after that (the run that restarted from
    switch_at), so the two runs' overlapping checkpoints don't get mixed.
    """
    names = ["Pawn", "Knight", "Bishop", "Rook", "Queen", "King"]

    def load_folder(folder, keep):
        found = []
        for path in glob.glob(os.path.join(folder, "weights_*.json")):
            with open(path) as f:
                data = json.load(f)
            if keep(data["games"]):
                found.append((data["games"], np.array(data["weights"])))
        return found

    def unfold(w):
        x = w.reshape(6, 8, 4)                                # [piece][rank][file a-d]
        return x, np.concatenate([x, x[:, :, ::-1]], axis=2)  # mirror to files a-h

    frames = [(0, np.zeros(192))]  # start from material only
    frames += load_folder(os.path.join(weights_dir, first_run), lambda g: g <= switch_at)
    frames += load_folder(weights_dir, lambda g: g > switch_at)
    frames.sort(key=lambda fr: fr[0])

    m = max(np.abs(w).max() for _, w in frames) or 1.0  # one color scale for every frame

    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5), constrained_layout=True)
    _, full0 = unfold(frames[0][1])
    ims = []
    for p, ax in enumerate(axes.flat):
        ims.append(ax.imshow(full0[p], cmap="RdBu_r", vmin=-m, vmax=m, origin="lower"))
        ax.set_xticks(range(8), list("abcdefgh"))
        ax.set_yticks(range(8), range(1, 9))
    fig.colorbar(ims[0], ax=axes, shrink=0.8, label="bonus (pawns)")
    title = fig.suptitle("")

    def update(i):
        games, w = frames[i]
        x, full = unfold(w)
        for p, ax in enumerate(axes.flat):
            ims[p].set_data(full[p])
            ax.set_title(f"{names[p]}   avg {x[p].mean():+.2f}")
        title.set_text(f"Learned piece-square weights after {games:,} games")
        return ims

    anim = FuncAnimation(fig, update, frames=len(frames), interval=1000 / fps)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    anim.save(out, writer=PillowWriter(fps=fps))
    print(f"saved {out} ({len(frames)} frames)")
    if show:
        plt.show()
    else:
        plt.close(fig)
    return anim


def plot_weights_png(weights_file, out=None, vmax=None, show=False):
    """Save one checkpoint's piece-square weights as a heatmap PNG, with each value printed.

    out defaults to results/weights_<games>.png. Pass vmax to use a fixed color scale
    (for example the same one as another checkpoint, so the two images compare fairly).
    """
    names = ["Pawn", "Knight", "Bishop", "Rook", "Queen", "King"]
    with open(weights_file) as f:
        data = json.load(f)
    games = data.get("games")
    x = np.array(data["weights"]).reshape(6, 8, 4)          # [piece][rank][file a-d]
    full = np.concatenate([x, x[:, :, ::-1]], axis=2)       # mirror to files a-h
    m = vmax or (np.abs(full).max() or 1.0)

    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5), constrained_layout=True)
    for p, ax in enumerate(axes.flat):
        im = ax.imshow(full[p], cmap="RdBu_r", vmin=-m, vmax=m, origin="lower")
        ax.set_title(f"{names[p]}   avg {x[p].mean():+.2f}")
        ax.set_xticks(range(8), list("abcdefgh"))
        ax.set_yticks(range(8), range(1, 9))
        for r in range(8):
            for c in range(8):
                v = full[p, r, c]
                ax.text(c, r, f"{v:+.2f}", ha="center", va="center", fontsize=7,
                        color="white" if abs(v) > m / 2 else "black")
    fig.colorbar(im, ax=axes, shrink=0.8, label="bonus (pawns)")
    fig.suptitle(f"Learned piece-square weights after {games:,} games" if games is not None
                 else "Piece-square weights")

    if out is None:
        out = os.path.join(RESULTS_DIR, f"weights_{games:05d}.png" if games is not None else "weights.png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"saved {out}")
    if show:
        plt.show()
    else:
        plt.close(fig)
    return out