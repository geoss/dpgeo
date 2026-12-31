# Changelog

Every commit to `main`, newest first, grouped by day. Each entry starts with
the commit's short hash. Entries without a name were written by Claude, an AI
assistant, at Seth Spielman's request.

## 2026-12-31

- **13b604a** (Seth Spielman): Reworded the README subtitle to say that counts
  are released by geohash and still add up to larger geographies such as
  counties or tracts.
- **06b169e** (Seth Spielman): Merged pull request #9, the public-release
  changes below.
- **ae1e22e**: Retitled the README "dpgeo" with a one-line subtitle, and
  pointed CITATION.cff at the repository's new address.
- **a602d23**: Prepared the repository for public release. Added an MIT
  LICENSE, THIRD_PARTY_NOTICES.md and CITATION.cff. Replaced `geohash.py`,
  which had been adapted from an AGPL-licensed project, with a new
  implementation that gives the same results. Credited polygon-geohasher's
  MIT license in `geohash_polygon.py`. Removed committed Python bytecode.
  Made `aggregate.gethashcount` return plain strings and integers so the
  baseline scripts run under numpy 2.
- **66cf0ed** (Seth Spielman): Merged pull request #8, the demo notebook
  changes of 2026-12-30.

## 2026-12-30

- **d6919aa**: Rebuilt `demo.ipynb` on real data: about 65,000 UFO sighting
  reports in the 3,109 contiguous US counties, with a national map, a
  Washington State zoom, error by county size and a short budget sweep.
  Added `dpgeo/datasets.py` to download and cache the data. Maps now clip
  counties made of several parts correctly.
- **aa8d2bc**: Switched all noise to OpenDP by default and checked the
  release's epsilon against OpenDP's own accounting. Kept seeded numpy noise
  as an option for repeatable experiments. Added `requirements.txt`.
- **a126176**: Added `demo.ipynb`, a step-by-step walk-through of the method
  on synthetic data, and linked it from the README.
- **bfcd581** (Seth Spielman): Merged pull request #7, the changes of
  2026-12-29.

## 2026-12-29

- **f91e2ae**: Added `experiments/run_demo.py`, three figures, a results table
  and README sections on the method, PrivTree, and protecting events or
  people.
- **0941de1**: Added the `dpgeo` package: a differentially private release
  with one tree per region, PrivTree split decisions, noisy counts at every
  level, consistency so cells add up to their region, merging of small cells,
  and an optional cap on events per person. Added tests.
- **0551b6f**: Fixed the baseline methods. Pruning matched hashes by
  substring rather than by prefix. The top-down method let a small cell
  absorb its large siblings, so one area could hold most of the points, and
  it skipped cells that were still large at the finest precision. Moved
  top-down into `topdown.py` so it can be tested.

## 2020-12-16

- **d763f09** (Seth Spielman): Expanded the README: the motivation, the three
  aggregation methods, and plans for noise injection.
- **3add4b1** (Seth Spielman): Merged pull request #6 from David Folch.
- **7b9837e** (David C. Folch): Added plotting to the bottom-up and top-down
  scripts.
- **1f19740** (David C. Folch): The bottom-up method now builds from the
  smallest hash to the largest. Added `geohash_polygon.py` and
  `plot_areas.ipynb` for drawing areas.
- **4df1a09** (Seth Spielman): Merged pull request #5 from David Folch.
- **f80de78** (David C. Folch): Fixed the cap on how many hashes one area can
  merge in the bottom-up method.
- **19b1467** (David C. Folch): Rewrote the bottom-up method as
  `get_test_data_bottomup.py`.

## 2020-12-15

- **abfed66** (David C. Folch): Added the top-down method,
  `get_test_data_topdown.py`.
- **4218f99** (David C. Folch): Brought in Seth's changes from upstream.

## 2020-12-06

- **ba10380** (Seth Spielman): Improved the example output file.
- **e39d977** (Seth Spielman): Cleaned up the code, moved fake-data
  generation into `make_fake_data.py`, and added example output.
- **e79b226** (Seth Spielman): Replaced the merge search with a spiral,
  flood-fill style search that reaches the size threshold consistently for
  every area.

## 2020-12-05

- **81a002b** (Seth Spielman): Added recursive aggregation within a geohash
  level.

## 2020-11-25

- **fa2e692** (David C. Folch): Fixed double counting, added a range of
  precisions, and changed the spatial spread of the test points.

## 2020-11-24

- **5337586** (Seth Spielman): First code: hash pruning in `aggregate.py`,
  geohash helpers, a city-to-geohash lookup and a test script.
- **7ec042d** (Seth Spielman): Created the repository.
