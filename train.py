"""Build the Reel item-item model and measure it honestly.

Split, in two steps:
  1. For every user, the most recent 20% of their ratings is held out.
  2. Users are split in half by parity: the dev half picks the model variant,
     the test half reports the number on the card. Nothing is tuned on the half
     that reports.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent


def build(train, like_threshold, shrink, users_keep):
    users = sorted(users_keep)
    items = sorted(train.movieId.unique())
    uidx = {u: i for i, u in enumerate(users)}
    iidx = {m: i for i, m in enumerate(items)}
    R = np.zeros((len(users), len(items)), dtype=np.float32)
    for u, m, r in train[["userId", "movieId", "rating"]].itertuples(index=False):
        if u in uidx and m in iidx:
            R[uidx[u], iidx[m]] = r
    rated = R > 0
    likes = (R >= like_threshold).astype(np.float32) * rated
    norms = np.linalg.norm(likes, axis=0)
    norms[norms == 0] = 1.0
    sim = (likes.T @ likes) / np.outer(norms, norms)
    pop = likes.sum(0)
    sim = sim / (1.0 + shrink * pop[None, :])
    np.fill_diagonal(sim, 0.0)
    return users, items, uidx, iidx, R, rated, likes, sim, pop


def score_variant(train, test, threshold, shrink, dev_users):
    users, items, uidx, iidx, R, rated, likes, sim, pop = build(train, threshold, shrink, train.userId.unique())
    hits = 0.0
    total = 0
    n = 0
    for u, g in test.groupby("userId"):
        if u not in uidx or (u % 2 == 0) != dev_users:
            continue
        row = uidx[u]
        want = {iidx[m] for m in g.movieId if m in iidx}
        if not want:
            continue
        scores = likes[row] @ sim
        scores[rated[row]] = -np.inf
        top = np.argpartition(-scores, 10)[:10]
        hits += len(set(top.tolist()) & want)
        total += len(want)
        n += 1
    pop_order = np.argsort(-pop)
    pop_hits = 0
    for u, g in test.groupby("userId"):
        if u not in uidx or (u % 2 == 0) != dev_users:
            continue
        row = uidx[u]
        want = {iidx[m] for m in g.movieId if m in iidx}
        if not want:
            continue
        picks = [i for i in pop_order if not rated[row, i]][:10]
        pop_hits += len(set(picks) & want)
    return {
        "precision": 100 * hits / (10 * max(1, n)),
        "recall": 100 * hits / max(1, total),
        "pop_precision": 100 * pop_hits / (10 * max(1, n)),
        "pop_recall": 100 * pop_hits / max(1, total),
        "users": n,
    }


def main():
    ratings = pd.read_csv(ROOT / "ratings.csv")
    movies = pd.read_csv(ROOT / "movies.csv")
    ratings = ratings[ratings.movieId.isin(movies.movieId)]

    train_rows, test_rows = [], []
    for _, g in ratings.sort_values("timestamp").groupby("userId"):
        cut = max(1, int(len(g) * 0.8))
        train_rows.append(g.iloc[:cut])
        if len(g) - cut >= 5:
            test_rows.append(g.iloc[cut:])
    train = pd.concat(train_rows)
    test = pd.concat(test_rows)

    variants = [(t, s) for t in (3.5, 4.0) for s in (0.0, 0.02, 0.1)]
    dev = []
    for t, s in variants:
        r = score_variant(train, test, t, s, dev_users=True)
        dev.append({"like_threshold": t, "shrink": s, **{k: round(v, 2) for k, v in r.items()}})
    best = max(dev, key=lambda d: d["precision"])
    test_score = score_variant(train, test, best["like_threshold"], best["shrink"], dev_users=False)

    results = {
        "ratings": int(len(ratings)),
        "users": int(ratings.userId.nunique()),
        "movies": int(len(movies)),
        "train_ratings": int(len(train)),
        "test_ratings": int(len(test)),
        "chosen": {"like_threshold": best["like_threshold"], "shrink": best["shrink"]},
        "dev": dev,
        "test_users": test_score["users"],
        "precision_at_10": round(test_score["precision"], 1),
        "recall_at_10": round(test_score["recall"], 1),
        "popularity_precision_at_10": round(test_score["pop_precision"], 1),
        "popularity_recall_at_10": round(test_score["pop_recall"], 1),
    }
    (ROOT / "results.json").write_text(json.dumps(results, indent=2) + "\n")

    users, items, uidx, iidx, R, rated, likes, sim, pop = build(
        train, best["like_threshold"], best["shrink"], train.userId.unique())
    keep = np.argsort(-pop)[:2500]
    np.savez_compressed(
        ROOT / "model.npz",
        sim=sim[keep][:, keep].astype(np.float32),
        items=np.array(items)[keep],
        pop=pop[keep].astype(np.float32),
        likes=likes[:, keep].astype(np.float32),
        rated=rated[:, keep],
        users=np.array(users),
    )
    print(json.dumps({k: v for k, v in results.items() if k != "dev"}, indent=2))
    for d in dev:
        print("dev", d["like_threshold"], d["shrink"], d["precision"], d["recall"], d["pop_precision"])


if __name__ == "__main__":
    main()
