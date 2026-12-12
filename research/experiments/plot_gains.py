"""Plot per-user Log-Loss gains from held-out predictions and print their values."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research.baseline.eval_utils import mean_log_loss, subject_cluster_bootstrap_ci


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    groups = defaultdict(lambda: defaultdict(list))
    with args.predictions.open(newline="") as stream:
        for row in csv.DictReader(stream):
            y = [int(row["label"])]
            baseline = mean_log_loss(y, [float(row["baseline"])])
            candidate = mean_log_loss(y, [float(row["candidate"])])
            groups[row["target"]][row["user_id"]].append(baseline - candidate)
    if not groups:
        parser.error("No held-out predictions")
    plt.rcParams["pdf.fonttype"] = 42
    fig, axes = plt.subplots(len(groups), 1, squeeze=False, layout="constrained")
    for ax, (target, users) in zip(axes[:, 0], sorted(groups.items()), strict=True):
        gains = {user: mean(values) for user, values in sorted(users.items())}
        point, low, high = subject_cluster_bootstrap_ci(users)
        print(target, gains)
        print(f"{target}: {sum(x > 0 for x in gains.values())}/{len(gains)} improved; "
              f"mean per day {point:.4f}, 95% CI [{low:.4f}, {high:.4f}]")
        ax.bar(gains.keys(), gains.values())
        ax.axhline(0, color="0.5", linewidth=0.7)
        ax.set(title=target, ylabel="Log-loss gain")
    fig.savefig(args.figure)
    plt.close(fig)


if __name__ == "__main__":
    main()
