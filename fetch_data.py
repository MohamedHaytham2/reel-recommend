"""Download the MovieLens small ratings and movies files used by train.py."""
import sys
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/robertcv/pyrec/master/data/MovieLens/ml-latest-small/"
MOVIES = "https://raw.githubusercontent.com/Chinmayrane16/DeepRecommender/master/ml-latest-small/movies.csv"
ROOT = Path(__file__).resolve().parent


def main():
    for name, url in (("ratings.csv", BASE + "ratings.csv"), ("movies.csv", MOVIES)):
        out = ROOT / name
        if out.exists() and out.stat().st_size > 10_000:
            print(f"{name} already here")
            continue
        print(f"downloading {name} ...")
        urllib.request.urlretrieve(url, out)
        print(f"wrote {name}, {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    sys.exit(main())
