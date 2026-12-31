"""Differentially private, county-rooted geohash trees.

The release, region by region:

    region (for example a county)
      +- geohash cells of length `base_precision` that overlap the region,
         clipped to it (a fixed grid, so this step looks at no data)
           +- each cell is split into its 32 children, or not, by PrivTree
                +- ... down to `max_precision` at most

Steps:

1. (Optional) cap each person's events at `max_events_per_person`.
2. Put each event in the region that contains it.
3. Grow the tree with PrivTree, which decides privately where to split.
4. Add discrete Laplace noise to the count of every node at every level.
5. Make the counts consistent: whole numbers, never negative, and each
   parent equal to the sum of its children, so cells add up to the region.
6. Merge leaf cells whose released count is below `min_count` with a
   touching neighbour. This uses only released counts, so it costs no
   privacy; `min_count` now guards against unreliable small numbers rather
   than being the privacy protection itself.

Privacy budget: epsilon = epsilon_structure + epsilon_counts, where
epsilon_structure = structure_share * epsilon pays for step 3 and the rest
pays for step 4, split evenly across tree levels. The guarantee covers one
event, or one person when step 1 is used (see README).
"""
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from . import geohash as gh
from .consistency import least_squares, nonnegative_integers
from .mechanisms import discrete_laplace_variance, make_noise
from .merge import merge_small_areas


@dataclass
class Config:
    epsilon: float = 1.0
    structure_share: float = 0.25
    base_precision: int = 5
    max_precision: int = 7
    split_threshold: float = 300.0
    min_count: int = 100
    max_events_per_person: Optional[int] = None
    fanout: int = 32          # beta in the PrivTree paper
    noise: str = 'opendp'     # 'opendp' for real releases, 'numpy' to repeat runs by seed
    seed: Optional[int] = None  # always seeds the per-person sampling; seeds noise only with numpy

    @property
    def epsilon_structure(self):
        return self.epsilon * self.structure_share

    @property
    def epsilon_counts(self):
        return self.epsilon - self.epsilon_structure

    @property
    def n_levels(self):
        """Count levels: the region plus one per geohash length used."""
        return self.max_precision - self.base_precision + 2

    @property
    def sensitivity(self):
        """Most one protected unit (event or person) can change any level."""
        return self.max_events_per_person or 1

    def privtree_params(self):
        """(lambda, delta) from Zhang, Xiao and Xie (2016), Theorem 1,
        scaled by the sensitivity for group privacy."""
        beta = self.fanout
        lam = (2 * beta - 1) / (beta - 1) * self.sensitivity / self.epsilon_structure
        return lam, lam * np.log(beta)


class Tree:
    """Nodes keyed by (region id, geohash); the region root has geohash ''."""

    def __init__(self):
        self.nodes = {}
        self.roots = []

    def add(self, key, parent, level, depth, box, relation):
        self.nodes[key] = dict(parent=parent, children=[], level=level,
                               depth=depth, box=box, relation=relation)
        if parent is None:
            self.roots.append(key)
        else:
            self.nodes[parent]['children'].append(key)

    def postorder(self):
        out = []
        for root in self.roots:
            stack = [(root, False)]
            while stack:
                key, done = stack.pop()
                if done:
                    out.append(key)
                    continue
                stack.append((key, True))
                for c in reversed(self.nodes[key]['children']):
                    stack.append((c, False))
        return out

    def leaves(self, region_id=None):
        return [k for k, n in self.nodes.items()
                if not n['children'] and n['parent'] is not None
                and (region_id is None or k[0] == region_id)]


@dataclass
class Release:
    """What a data holder would publish, plus diagnostics for testing."""
    config: Config
    tree: Tree
    areas: pd.DataFrame
    regions: list
    # Not part of the release: true counts and assignments, kept only so the
    # demo and tests can measure error. Never publish these.
    diagnostics: dict = field(default_factory=dict, repr=False)

    def region_counts(self):
        """Released count for each region (for example county totals)."""
        rows = [(k[0], self.tree.nodes[k]['count']) for k in self.tree.roots]
        return pd.DataFrame(rows, columns=['region', 'count'])

    def nodes_frame(self):
        """Every node of every tree with its released count: the
        multi-resolution release (region, then each geohash level)."""
        rows = []
        for (rid, h), n in self.tree.nodes.items():
            rows.append(dict(region=rid, geohash=h, level=n['level'],
                             leaf=not n['children'], count=n['count']))
        return pd.DataFrame(rows)

    def privacy_summary(self):
        c = self.config
        unit = (f"person (at most {c.max_events_per_person} events each)"
                if c.max_events_per_person else "event")
        out = dict(protected_unit=unit, noise=c.noise, epsilon_total=c.epsilon,
                   epsilon_structure=c.epsilon_structure,
                   epsilon_counts=c.epsilon_counts,
                   epsilon_per_level=c.epsilon_counts / c.n_levels,
                   levels=c.n_levels)
        spent = self.diagnostics.get('opendp_spent')
        if spent:
            # epsilon as reported by OpenDP's own accounting
            out['epsilon_reported_by_opendp'] = round(sum(e for _, e in spent), 12)
        return out


def bound_contributions(points, person_col, cap, rng):
    """Keep at most `cap` randomly chosen events per person."""
    shuffled = points.iloc[rng.permutation(len(points))]
    keep = shuffled.groupby(person_col, sort=False).cumcount() < cap
    return shuffled.loc[keep.values].sort_index()


def assign_regions(lat, lon, regions):
    """Index of the containing region for each point, or -1 for none."""
    idx = np.full(len(lat), -1, dtype=np.int64)
    for r, region in enumerate(regions):
        free = idx == -1
        if not free.any():
            break
        inside = np.zeros(len(lat), dtype=bool)
        inside[free] = region.contains(lon[free], lat[free])
        idx[inside] = r
    return idx


def release(points, regions, config=None, person_col='person'):
    """Build a differentially private release.

    :param points: DataFrame with 'lat' and 'lon' columns, one row per event,
        and a person id column if `config.max_events_per_person` is set
    :param regions: list of geometry.Region (counties or any polygons)
    :param config: Config
    :return: Release
    """
    config = config or Config()
    if not 0 < config.structure_share < 1:
        raise ValueError("structure_share must be between 0 and 1")
    if config.max_precision < config.base_precision:
        raise ValueError("max_precision must be at least base_precision")
    rng = np.random.default_rng(config.seed)
    noise = make_noise(config.noise, rng)

    pts = points
    if config.max_events_per_person:
        if person_col not in pts.columns:
            raise ValueError(f"max_events_per_person needs a '{person_col}' column")
        pts = bound_contributions(pts, person_col, config.max_events_per_person, rng)

    lat = pts['lat'].to_numpy(float)
    lon = pts['lon'].to_numpy(float)
    ridx = assign_regions(lat, lon, regions)
    hashes = gh.encode(lat, lon, config.max_precision)

    tree = Tree()
    lam, delta = config.privtree_params()
    theta = config.split_threshold
    if config.noise == 'opendp':
        noise.record_privtree(lam, config.sensitivity, config.fanout)
    sorted_by_region = {}
    for r, region in enumerate(regions):
        rh = np.sort(hashes[ridx == r])
        sorted_by_region[region.id] = rh
        root = (region.id, '')
        tree.add(root, None, 0, None,
                 (region.south, region.north, region.west, region.east), 'region')
        tree.nodes[root]['true'] = len(rh)

        # fixed starting grid: no data involved
        queue = []
        for h in gh.cells_covering(region.south, region.north, region.west,
                                   region.east, config.base_precision):
            box = gh.bbox(h)
            rel = region.box_relation(*box)
            if rel == 'outside':
                continue
            tree.add((region.id, h), root, 1, 0, box, rel)
            queue.append((region.id, h))

        # PrivTree: split a cell when its biased, noisy count is above theta
        while queue:
            key = queue.pop()
            node = tree.nodes[key]
            h, d = key[1], node['depth']
            count = gh.prefix_count(rh, h)
            node['true'] = count
            if len(h) >= config.max_precision:
                continue
            biased = max(count - d * delta, theta - delta)
            if noise.add_laplace(biased, lam) <= theta:
                continue
            for c in gh.children(h):
                box = gh.bbox(c)
                rel = 'inside' if node['relation'] == 'inside' else region.box_relation(*box)
                if rel == 'outside':
                    continue
                tree.add((region.id, c), key, node['level'] + 1, d + 1, box, rel)
                queue.append((region.id, c))

    # noisy counts for every node; one event or person is in at most one
    # node per level, so each level's counts have this sensitivity
    eps_level = config.epsilon_counts / config.n_levels
    var = discrete_laplace_variance(eps_level, config.sensitivity)
    keys = list(tree.nodes)
    by_level = {}
    for key in keys:
        by_level.setdefault(tree.nodes[key]['level'], []).append(key)
    for level in range(config.n_levels):
        lk = by_level.get(level, [])
        if not lk:
            continue
        noisy = noise.add_discrete_laplace([tree.nodes[k]['true'] for k in lk],
                                           eps_level, config.sensitivity)
        for k, v in zip(lk, noisy):
            tree.nodes[k]['noisy'] = int(v)
            tree.nodes[k]['var'] = var

    least_squares(tree)
    nonnegative_integers(tree)

    areas = pd.concat([merge_small_areas(tree, region.id, config.min_count)
                       for region in regions], ignore_index=True)

    diagnostics = dict(region_index=ridx, hashes=hashes,
                       sorted_by_region=sorted_by_region,
                       outside_all_regions=int((ridx == -1).sum()),
                       opendp_spent=noise.spent,
                       events_used=len(pts))
    return Release(config, tree, areas, regions, diagnostics)


def true_area_counts(rel):
    """True counts for each released area. For evaluation only."""
    out = []
    for _, row in rel.areas.iterrows():
        rh = rel.diagnostics['sorted_by_region'][row['region']]
        out.append(sum(gh.prefix_count(rh, h) for h in row['cells']))
    return np.array(out)
