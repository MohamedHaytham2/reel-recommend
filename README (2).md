# Reel: ten films that fit the ones you liked

Pick a few films you loved and get ten that sit next to them in the ratings of 610 people,
with the score for each. English by default, with an العربية switch that flips the page to
RTL.

## What it does

* Search the 2,500-film catalogue and add films you liked as chips.
* Returns ten ranked films, each with a match score and its genres, skipping anything you
  already picked.
* With nothing picked it falls back to the most-rated films, and says so by leaving the
  score blank.

## How to run

```bash
pip install -r requirements.txt
python fetch_data.py   # downloads ratings.csv and movies.csv, about 3 MB
python train.py        # rebuilds model.npz and results.json, about 30 seconds
python app.py          # http://127.0.0.1:8097
python -m unittest test_app -q
```

`model.npz`, `catalog.json` and `results.json` are committed, so `python app.py` runs
without the data.

In this repository the page files sit at the top level (`index.html`, `app.js`,
`style.css` and the two font files) rather than in a `static/` folder. `app.py`
looks in `static/` first and then the top level, so both layouts work.

## The data and the split

MovieLens small: 100,836 ratings from 610 users on 9,742 films.

Two splits, in this order:
1. For every user, the newest 20% of their ratings by timestamp is held out: 80,419
   ratings to build from, 20,361 held out.
2. Users are split by parity into a dev half and a test half. Six model variants are scored
   on dev, the best one is chosen, and only then is it scored once on the test half.

## Measured result (test half, 297 users)

| | Reel | Popularity baseline |
| --- | --- | --- |
| Hit rate in the top ten | 11.2% | 7.5% |
| Share of held-out films recovered | 4.0% | 2.7% |

The variant chosen on dev: likes are ratings of 4 or more, item-item cosine on that binary
matrix, no popularity shrinkage. Shrinkage hurt badly in every setting tried (11.1% down to
5.2% and 1.3% on dev), which is worth knowing before reaching for it.

## Limitations

* The first version of this model, using raw centred ratings instead of likes, scored 4.7%
  against popularity's 7.6%. It was worse than doing nothing clever. The binary-likes model
  is what fixed it, and the numbers above are the honest comparison.
* One holdout, one split. 11.2% against 7.5% is a real gap on 297 users, but a different
  split would move both numbers by a point or two.
* Cold start: a film with very few ratings has almost no neighbours, so it will not surface.
* The catalogue is capped at the 2,500 most-rated films, so the long tail is not there.
* Ratings are explicit and sparse: 100,836 of a possible 5.9 million user-film pairs.

## In plain language

The model does not know what a film is about. It knows who liked it. If the people who
liked the films you picked also liked something else, that something else scores high.

Concretely: it builds one row per film, saying which users rated it 4 or more, compares
those rows to each other, and adds up the similarity to everything you picked. The ten
highest sums are the list.

Measured against what those users actually watched next, it puts a film they went on to rate
in the top ten 11.2% of the time, against 7.5% for simply recommending the most popular
films. That is a modest edge, and it is the honest size of it.

## Files

```
app.py            the page, the API and the scoring, numpy only
train.py          the split, the variants, the evaluation, the saved matrix
test_app.py       seven checks: shapes, ten results, no repeats, fallback, ordering
fetch_data.py     downloads ratings.csv and movies.csv
catalog.json      the 2,500 films the model knows, with genres
static/           index.html, app.js, style.css
fonts/            IBM Plex Sans Arabic, Regular and Bold, SIL Open Font License
results.json      the measured numbers and every dev variant
model.npz         the similarity matrix and the like matrix
```

## Licence

Code MIT. Data: MovieLens latest small, GroupLens Research. Font: IBM Plex Sans Arabic,
SIL OFL 1.1.
