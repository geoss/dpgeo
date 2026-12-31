# dpgeo

**Differentially private adaptive geohashing: release point-event counts by geohash, preserve aggregation to higher level geos (like county or tract), with finer cells where events are dense.**

Geohashes provide a mechanism to rapidly partition space at a fixed scale. That is, one can rapidly aggregate events to
a hash using well understood and widely used algorithms. However, the real world does not operate at a fixed scale. Let's
imagine we want to create a heatmap of violent crimes using a geohash. A six-digit geohash might contain dozens of crimes
in a dense urban area, but in a low-density rural area most hashes would have 0, or maybe 1, event (crime) within them.

This project adjusts the size of each geohash to the number of events in it: small cells where events are dense, large
cells where they are sparse. A minimum number of events per cell makes it hard to pinpoint where a given crime occurred,
but it is not a formal guarantee: exact counts can be compared across releases, and the shape of the cells itself
depends on the data. `dpgeo` makes the release **differentially private**, so it looks almost the same whether or not
any one event is in the data.

Cells are packed inside irregular regions such as counties or census tracts. One release gives:

- a count for every region;
- inside each region, counts for geohash cells at the finest resolution the data supports;
- cells that always add up exactly to their region.

dpgeo is for making event-level geographic data available in a differentially private way. The events can be anything
potentially sensitive that happens at a place: crimes, disease cases, emergency calls, service requests, or the
activity of a company's customers. A government agency, a health system or a company can publish them, or share them
with researchers, without exposing any one event.

**For a guided tour, open [demo.ipynb](demo.ipynb).** It walks through the method one step at a time on about 65,000
real UFO sighting reports packed into US counties, with outputs saved, so it reads on GitHub without running anything.

## Install

Python 3.11 or later, then, from the repository root:

```bash
pip install -r requirements.txt   # numpy, pandas, opendp
python3 -m pytest tests           # optional: run the tests
```

The demo notebook also runs from the repository root and downloads its data into `data/` on first run.

## Quick start

```python
from dpgeo import Config, release, load_geojson, datasets

counties = datasets.us_counties()        # or load_geojson('tracts.geojson', 'GEOID', 'NAME') for your own polygons
events = datasets.ufo_sightings()        # any DataFrame with lat and lon columns (and person, optional)

result = release(events, counties, Config(epsilon=1.0, base_precision=4, max_precision=6,
                                          split_threshold=100, min_count=25))

result.region_counts()    # one released count per county
result.areas              # released areas: county, geohash cells, count
result.nodes_frame()      # every level of every county's tree, for multi-resolution use
result.privacy_summary()  # what is protected and how the budget was spent
```

`dpgeo.synthetic` makes synthetic counties and people instead, which is handy for testing the per-person option.

## How the private release works

The release is built separately for each county, in six steps.

1. **Cap each person's events (optional).** To protect people rather than
   single events, keep at most `max_events_per_person` events per person.
   See *What to protect* below.
2. **Assign events to counties.** Each event goes to the county polygon that
   contains it. County borders are public, so this step reveals nothing.
3. **Lay down a fixed grid.** The county is covered with geohash cells of
   length `base_precision`, clipped to the county border. The grid depends
   only on the county's shape, never on the data.
4. **Decide privately where to split.** Each cell is split into its 32
   children, or not, by PrivTree (explained below). Dense cells are split
   again and again, down to `max_precision` at most; sparse cells stay large.
5. **Add noise to every count.** Every cell at every level, and the county
   itself, gets a noisy count. The noise is discrete Laplace noise, so counts
   stay whole numbers. All noise, here and in step 4, comes from
   [OpenDP](https://opendp.org). Each event sits in exactly one cell per level, which
   keeps the amount of noise needed small.
6. **Clean up, at no privacy cost.** Anything computed only from noisy
   counts is free in differential privacy, so three clean-up steps follow.
   - **Make the counts agree.** Each parent is set equal to the sum of its
     children by weighted least squares
     ([Hay et al., 2010](https://arxiv.org/abs/0904.0942)). This also makes
     the counts more accurate, because every level's noisy count adds
     information.
   - **Make them whole and non-negative**, keeping every sum exact, as in the
     Census Bureau's
     [TopDown algorithm](https://hdsr.mitpress.mit.edu/pub/7evz361i/release/2).
   - **Merge small cells.** A cell whose released count is below `min_count`
     joins the touching cell with the smallest count.

The privacy budget `epsilon` is split in two. A share (`structure_share`,
25% by default) pays for the split decisions in step 4. The rest pays for
the counts in step 5, divided evenly across the levels of the tree.

**What the minimum count does.** The privacy protection comes from the
noise. `min_count` only keeps released areas large enough that their counts
are reliable. It also sets how fine the map can get: with 180,000 events and a
minimum of 100, there can be at most 1,800 areas.

## What PrivTree is

The adaptive part of this project, deciding which cells to split, is also
the part that can leak information. If a cell is split only when it holds
300 events or more, then whether it was split tells an observer whether it
held 300 events. Add or remove one person and the map itself can change. So
the decision to split has to be made with noise, just like the counts.

The obvious fix is to add noise to each cell's count before comparing it
with the threshold. The trouble is that one event sits in a cell at every
level of the tree, so it influences every split decision along its path.
With that fix the privacy cost grows with the depth of the tree, and a deep
tree needs either a huge budget or so much noise that the splits become
random.

PrivTree ([Zhang, Xiao and Xie, SIGMOD 2016](https://arxiv.org/abs/1601.03229))
solves this with one idea: **lower the count a little more at each level
before testing it.** A cell at depth *d* is tested with

    biased count = max(count − d × δ, θ − δ)
    split if biased count + Laplace noise > θ

Here θ is the split threshold, δ is a fixed amount set by the method, and the
Laplace noise has scale λ. Because the bias grows with depth, a deep cell is
split only if its count is clearly large. The floor at θ − δ stops a cell's
biased count from sitting far below the threshold, which caps how much any
single decision can reveal. Together these make the privacy cost along an
event's path a shrinking series whose total is bounded however deep the tree
grows. The paper proves that λ = (2β − 1) / (β − 1) × 1/ε and δ = λ × ln β
give ε-differential privacy for the whole tree, where β is the number of
children per split (32 for geohashes). `Config.privtree_params()` computes
these values.

In short, PrivTree lets the tree grow as deep as the data justifies, for a
fixed privacy cost.

Further reading:

- [The PrivTree paper on arXiv](https://arxiv.org/abs/1601.03229), with full
  proofs. Section 3 has the main idea.
- [Microsoft Research's project page on PrivTree](https://www.microsoft.com/en-us/research/?p=356072),
  a plain-language overview of using it to blur location data.
- [Hay et al. (2010)](https://arxiv.org/abs/0904.0942), the paper behind the
  consistency step.
- [The Census Bureau's TopDown algorithm](https://hdsr.mitpress.mit.edu/pub/7evz361i/release/2)
  (Abowd et al., 2022), which uses the same pattern: noisy counts on a
  geographic hierarchy, then consistency.

## What to protect: each event or each person

**Per event (the default).** The release hides whether any single event is
in the data. This is the simplest to explain and to run, and it needs no
person ids. Its limit is that a person with many events is protected less:
someone with 10 events is protected as if the budget were 10 times larger.

**Per person.** Set `max_events_per_person` and include a `person` column.
Each person's events are capped at that number, chosen at random, before
anything else happens, and every noise scale is multiplied by the cap. The
release then hides whether any one person is in the data, at the stated
epsilon.

**A person whose events fall in several cells.** Each event is counted in its
own cell, as usual. That person may change several cells by one each, or one
cell by several. Either way they change the counts at any one level by at
most the cap in total, and the noise is sized for exactly that. Nothing
special is needed at the cell level; the cap does the work.

**Choosing the cap.** A small cap means less noise but drops more events,
and dropped events push counts down. In the synthetic data, where people have
three events on average, a cap of 3 drops 18% of events and a cap of 6 drops
under 1%. The synthetic experiment below compares both. Look at how many events per person your
data has before choosing.

An alternative, not built here, is to count people instead of events: each
person counts once in each cell where they have events. The same cap, applied
to the number of cells per person, gives the same guarantee.

## Settings

| Setting | Default | What it does |
|---|---|---|
| `epsilon` | 1.0 | Total privacy budget. Smaller is more private and noisier. |
| `structure_share` | 0.25 | Share of epsilon spent on split decisions. |
| `base_precision` | 5 | Geohash length of the fixed starting grid (about 5 by 5 km). |
| `max_precision` | 7 | Finest geohash length allowed (about 150 by 150 m). |
| `split_threshold` | 300 | PrivTree's θ: a cell splits when its biased noisy count is above this. |
| `min_count` | 100 | Released areas below this are merged with a neighbour. |
| `max_events_per_person` | None | Set it to protect people instead of events. |
| `noise` | `'opendp'` | Source of noise: `'opendp'` for real releases, `'numpy'` for runs that repeat by seed. |
| `seed` | None | Seeds the per-person sampling, and the noise when `noise='numpy'`. |

The defaults suit a metropolitan area with a few hundred thousand events. For sparser or national data, start coarser and
lower the thresholds; the demo notebook uses `base_precision=4`, `max_precision=6`, `split_threshold=100` and
`min_count=25` for 65,000 reports across the US.

## Results on synthetic data

This section uses synthetic data, where people and their events are known,
so it can also test the per-person cap. The notebook shows real data.
`experiments/run_demo.py` builds 12 irregular counties over an area the size
of the Colorado Front Range, and about 180,000 events from 60,000 synthetic
people who live in towns of different sizes, along a corridor and in the
countryside. Full numbers are in [docs/results.md](docs/results.md).

What the run shows:

- **Per event, at epsilon = 1:** county totals are off by about 4 events on
  average (0.04%), and half of the released areas are within 3.9% of their
  true count. The release has about 1,100 areas with a median size of about
  1 square km.
- **Error roughly halves each time epsilon doubles.**
- **Per person costs more accuracy.** With a cap of 6, half the areas are
  within 23% at epsilon = 1 and within 6% at epsilon = 4. With a cap of 3,
  area error never falls below about 18%, because the cap throws away 18% of
  the events.

![True and released counts on the same areas](docs/figures/truth_vs_release.svg)

![Error against the privacy budget](docs/figures/accuracy_vs_epsilon.svg)

![Detail at three budgets](docs/figures/detail_by_epsilon.svg)

## Limits

- **Noise sampling.** By default all noise comes from
  [OpenDP](https://opendp.org), whose samplers avoid the floating-point
  attacks that naive samplers are open to
  ([Mironov, 2012](https://www.microsoft.com/en-us/research/wp-content/uploads/2012/10/lsbs.pdf)),
  and the release checks its epsilon against OpenDP's own accounting.
  OpenDP uses secure randomness, so runs cannot be repeated by seed. For
  experiments that must repeat exactly, pass `noise='numpy'` with a `seed`;
  that source is not hardened for a real release. PrivTree's split rule
  itself is implemented here rather than in OpenDP, which has no PrivTree
  component, so its proof rests on the paper.
- **The count budget is split evenly across levels**, including levels with
  few cells. A smarter split would improve accuracy.
- **Edge cells are clipped boxes.** Densities in the figures divide by the
  whole box, so densities in cells on a county border read slightly low.
- **Events outside every region are dropped.** Pass regions that cover the
  whole study area.
- **Coordinates set the finest useful detail.** Cells finer than the accuracy
  of the coordinates add noise without adding information. The UFO reports in
  the demo are geocoded to towns, for example, so their detail below county
  level mostly picks out towns.

## Repository contents

| Path | What it is |
|---|---|
| `demo.ipynb` | Step-by-step walk-through on real data |
| `dpgeo/` | The differentially private method |
| `dpgeo/datasets.py` | Downloads the demo's data: UFO sightings and US counties |
| `experiments/run_demo.py` | The synthetic experiment behind `docs/results.md` and `docs/figures/` |
| `tests/` | Tests for the private method and the baselines |
| `topdown.py`, `aggregate.py`, `geohash.py`, `get_test_data*.py`, `plot_areas.ipynb` | Non-private baseline methods |
| `CHANGELOG.md` | What each commit changed |

## Non-private baselines

The repository also includes three simpler methods that only enforce a minimum number of events per hash, without
differential privacy. They are useful for comparison:

1. **Hash pruning** (`aggregate.py`): drops precision until all hashes meet a user-specified minimum.
2. **Hash filling** (`get_test_data_bottomup.py`): keeps precision fixed and merges adjacent hashes until the minimum
   is reached.
3. **Top-down** (`topdown.py`, run by `get_test_data_topdown.py`): starts with large hashes and splits those that can
   hold two areas of the minimum size.

`geohash_polygon.py` turns lists of geohashes into shapes for plotting and needs
[shapely](https://shapely.readthedocs.io), which the private method does not.

## License and citation

The code is released under the [MIT License](LICENSE). Code and data from
other projects are listed, with their licenses, in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). To cite this work, use the
details in [CITATION.cff](CITATION.cff); GitHub also shows them under
"Cite this repository".
