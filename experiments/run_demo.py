"""Demonstrate the private release on synthetic counties and customers.

Writes figures to docs/figures and a results table to docs/results.md.
Uses numpy noise so that the runs repeat exactly by seed.
Run from the repo root:  python3 experiments/run_demo.py
"""
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dpgeo import Config, release  # noqa: E402
from dpgeo import geohash as gh  # noqa: E402
from dpgeo import synthetic, viz  # noqa: E402
from dpgeo.tree import assign_regions  # noqa: E402

FIG = os.path.join(ROOT, 'docs', 'figures')
EPSILONS = [0.1, 0.25, 0.5, 1.0, 2.0, 4.0]
SEEDS = range(10)
CAPS = (3, 6)  # per-person caps to compare


def truth_lookup(points, regions, precision):
    """Sorted geohashes of all (uncapped) events per region, to measure error
    against what a researcher actually wants: counts of every event."""
    ridx = assign_regions(points.lat.to_numpy(), points.lon.to_numpy(), regions)
    hashes = gh.encode(points.lat.to_numpy(), points.lon.to_numpy(), precision)
    return {r.id: np.sort(hashes[ridx == i]) for i, r in enumerate(regions)}


def true_counts(areas, lookup):
    return np.array([sum(gh.prefix_count(lookup[rid], h) for h in cells)
                     for rid, cells in zip(areas['region'], areas['cells'])])


def main():
    os.makedirs(FIG, exist_ok=True)
    regions = synthetic.synthetic_regions()
    points = synthetic.synthetic_people()
    base = Config()
    lookup = truth_lookup(points, regions, base.max_precision)
    county_truth = {rid: len(v) for rid, v in lookup.items()}
    print(f"{len(points):,} events from {points.person.nunique():,} people in "
          f"{len(regions)} counties")

    rows = []
    t0 = time.time()
    for unit, cap in [('Per event', None)] + [(f'Per person, cap {c}', c) for c in CAPS]:
        for eps in EPSILONS:
            for seed in SEEDS:
                rel = release(points, regions, Config(epsilon=eps, seed=seed, noise='numpy',
                                                      max_events_per_person=cap))
                a = rel.areas
                tc = true_counts(a, lookup)
                rc = rel.region_counts()
                cerr = np.abs(rc['count'].to_numpy() -
                              np.array([county_truth[r] for r in rc['region']]))
                aerr = np.abs(a['count'].to_numpy() - tc) / np.maximum(tc, 1)
                rows.append(dict(unit=unit, epsilon=eps, seed=seed,
                                 county_mae=cerr.mean(),
                                 county_rel=np.median(cerr / np.array(
                                     [county_truth[r] for r in rc['region']])),
                                 area_median_rel=np.median(aerr),
                                 area_p90_rel=np.percentile(aerr, 90),
                                 n_areas=len(a),
                                 median_area_km2=np.median(
                                     [sum(viz.cell_area_km2(h) for h in c) for c in a['cells']]),
                                 finest=max(len(h) for c in a['cells'] for h in c)))
    print(f"{len(rows)} releases in {time.time() - t0:.0f}s")
    res = pd.DataFrame(rows)
    summ = res.groupby(['unit', 'epsilon'], sort=False).agg(
        county_mae=('county_mae', 'mean'), county_rel=('county_rel', 'mean'),
        area_median_rel=('area_median_rel', 'mean'), area_p90_rel=('area_p90_rel', 'mean'),
        n_areas=('n_areas', 'mean'), median_area_km2=('median_area_km2', 'mean')).reset_index()
    print(summ.to_string(index=False))

    # accuracy and resolution against epsilon
    units = list(dict.fromkeys(res.unit))

    def series(col, scale=1.0):
        return [(u, (summ.loc[summ.unit == u, col] * scale).tolist()) for u in units]
    viz.line_panels([
        dict(title='County totals', ylabel='Mean absolute error (events)',
             x=EPSILONS, series=series('county_mae'), yfmt=lambda v: f"{v:,.0f}"),
        dict(title='Released areas', ylabel='Median relative error (%)',
             x=EPSILONS, series=series('area_median_rel', 100), yfmt=lambda v: f"{v:g}%"),
        dict(title='Detail', ylabel='Number of released areas',
             x=EPSILONS, series=series('n_areas'), yfmt=lambda v: f"{v:,.0f}"),
    ], os.path.join(FIG, 'accuracy_vs_epsilon.svg'),
        title='Error falls as the privacy budget (epsilon) grows',
        note=f"Synthetic data, {len(points):,} events in 12 counties, mean of 10 runs per point. "
             f"Per-person error includes events dropped by the cap.")

    # side-by-side: truth vs release at epsilon = 1
    rel = release(points, regions, Config(epsilon=1.0, seed=0, noise='numpy'))
    tc = true_counts(rel.areas, lookup)
    viz.density_maps([
        ('True counts (not private)', rel.areas, tc),
        ('Released counts, epsilon = 1', rel.areas, rel.areas['count'].to_numpy()),
    ], regions, os.path.join(FIG, 'truth_vs_release.svg'),
        title='The release keeps the geography: same areas, true vs released counts',
        note='Areas come from the private release. Dark lines are county borders.')

    # how detail adapts to the budget
    panels = []
    for eps in (0.25, 1.0, 4.0):
        r = release(points, regions, Config(epsilon=eps, seed=0, noise='numpy'))
        panels.append((f"epsilon = {eps:g}: {len(r.areas):,} areas", r.areas,
                       r.areas['count'].to_numpy()))
    viz.density_maps(panels, regions, os.path.join(FIG, 'detail_by_epsilon.svg'), width=300,
                     title='Cells stay small where events are dense; low budgets add patchy noise in sparse areas',
                     note='Released counts per square km. Each area holds at least 100 released events.')

    with open(os.path.join(ROOT, 'docs', 'results.md'), 'w') as f:
        f.write("# Results on synthetic data\n\n")
        f.write(f"{len(points):,} events from {points.person.nunique():,} synthetic people in "
                f"12 irregular counties; mean of {len(SEEDS)} runs per row. Defaults: "
                f"base precision {base.base_precision}, max precision {base.max_precision}, "
                f"split threshold {base.split_threshold:g}, minimum area count {base.min_count}, "
                f"{base.structure_share:.0%} of epsilon for the tree shape. Errors are against "
                f"all events, so the per-person rows include events dropped by the cap.\n\n")
        f.write("| Protects | epsilon | County error (events) | County error (%) | "
                "Area error, median | Area error, 90th pct | Areas | Median area (km²) |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for _, r in summ.iterrows():
            f.write(f"| {r.unit} | {r.epsilon:g} | {r.county_mae:.1f} | {100 * r.county_rel:.2f}% "
                    f"| {100 * r.area_median_rel:.1f}% | {100 * r.area_p90_rel:.1f}% "
                    f"| {r.n_areas:,.0f} | {r.median_area_km2:.1f} |\n")
    print("wrote figures and docs/results.md")


if __name__ == '__main__':
    main()
