import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import geohash as legacy_geohash  # noqa: E402
from dpgeo import Config, Region, release, true_area_counts  # noqa: E402
from dpgeo import geohash as gh  # noqa: E402
from dpgeo import synthetic  # noqa: E402
from dpgeo.consistency import project_simplex, round_to_total  # noqa: E402
from dpgeo.geometry import touching_matrix  # noqa: E402
from dpgeo.mechanisms import discrete_laplace, discrete_laplace_variance  # noqa: E402
from dpgeo.tree import assign_regions, bound_contributions  # noqa: E402


@pytest.fixture(scope="module")
def regions():
    return synthetic.synthetic_regions()


@pytest.fixture(scope="module")
def people():
    return synthetic.synthetic_people(n_people=20000, seed=5)


@pytest.fixture(scope="module")
def rel(people, regions):
    return release(people, regions, Config(epsilon=1.0, seed=11))


# ---------- geohash ----------

def test_encode_matches_reference():
    rng = np.random.default_rng(0)
    lat = rng.uniform(-89, 89, 500)
    lon = rng.uniform(-179, 179, 500)
    ours = gh.encode(lat, lon, 8)
    ref = [legacy_geohash.encode(a, b, precision=8) for a, b in zip(lat, lon)]
    assert list(ours) == ref


def test_bbox_contains_point_and_has_cell_size():
    h = gh.encode([40.01], [-105.27], 6)[0]
    s, n, w, e = gh.bbox(h)
    assert s <= 40.01 <= n and w <= -105.27 <= e
    dlat, dlon = gh.cell_size(6)
    assert math.isclose(n - s, dlat) and math.isclose(e - w, dlon)


def test_prefix_count_uses_prefix_not_substring():
    hashes = np.sort(np.array(['9xj5', '9xj6', 'b9xj', 'c9xj']))
    assert gh.prefix_count(hashes, '9xj') == 2
    assert gh.prefix_count(hashes, 'z') == 0


def test_cells_covering_covers_box():
    cells = gh.cells_covering(39.9, 40.1, -105.4, -105.1, 5)
    rng = np.random.default_rng(1)
    lat = rng.uniform(39.9, 40.1, 300)
    lon = rng.uniform(-105.4, -105.1, 300)
    assert set(gh.encode(lat, lon, 5)) <= set(cells)


# ---------- geometry ----------

def test_point_in_concave_polygon():
    # an L shape
    ring = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]
    r = Region('L', [ring])
    inside = r.contains([0.5, 1.5, 1.5, 0.5], [0.5, 0.5, 1.5, 1.5])
    assert list(inside) == [True, True, False, True]


def test_box_relation():
    r = Region('sq', [[(0, 0), (10, 0), (10, 10), (0, 10)]])
    assert r.box_relation(2, 3, 2, 3) == 'inside'      # south, north, west, east
    assert r.box_relation(20, 21, 20, 21) == 'outside'
    assert r.box_relation(-1, 1, -1, 1) == 'boundary'
    assert r.box_relation(-5, 15, -5, 15) == 'boundary'  # polygon inside box


def test_synthetic_regions_tile_the_area(regions):
    rng = np.random.default_rng(2)
    b = synthetic.BOUNDS
    lat = rng.uniform(b['south'] + 1e-6, b['north'] - 1e-6, 5000)
    lon = rng.uniform(b['west'] + 1e-6, b['east'] - 1e-6, 5000)
    hits = np.sum([r.contains(lon, lat) for r in regions], axis=0)
    assert (hits == 1).all()


def test_touching_ignores_corners():
    boxes = [(0, 1, 0, 1), (0, 1, 1, 2), (1, 2, 1, 2), (5, 6, 5, 6)]
    m = touching_matrix(boxes)
    assert m[0, 1] and m[1, 2]
    assert not m[0, 2]  # corner only
    assert not m[0, 3]


# ---------- mechanisms ----------

def test_discrete_laplace_is_integer_centred_with_right_variance():
    rng = np.random.default_rng(3)
    z = discrete_laplace(rng, 0.5, 1, 200000)
    assert z.dtype.kind == 'i'
    assert abs(z.mean()) < 0.05
    assert abs(z.var() / discrete_laplace_variance(0.5, 1) - 1) < 0.03


def test_discrete_laplace_probability_ratio():
    """P(z) / P(z + 1) should be exp(epsilon / sensitivity)."""
    rng = np.random.default_rng(4)
    eps = 1.0
    z = discrete_laplace(rng, eps, 1, 400000)
    p0, p1 = (z == 0).mean(), (z == 1).mean()
    assert abs(p0 / p1 - math.e) < 0.1


# ---------- consistency helpers ----------

def test_project_simplex_and_rounding():
    x = project_simplex([5.0, -2.0, 3.0, 0.5], 7)
    assert (x >= 0).all() and math.isclose(x.sum(), 7)
    ints = round_to_total(x, 7)
    assert ints.sum() == 7 and (ints >= 0).all()
    assert round_to_total([0.4, 0.4, 0.2], 1).tolist() == [1, 0, 0]


# ---------- the release ----------

def test_children_sum_to_parent_and_nonnegative(rel):
    for key, node in rel.tree.nodes.items():
        assert node['count'] >= 0
        assert isinstance(node['count'], int)
        if node['children']:
            assert sum(rel.tree.nodes[c]['count'] for c in node['children']) == node['count']


def test_areas_sum_to_county(rel):
    by_region = rel.areas.groupby('region')['count'].sum()
    for rid, total in rel.region_counts().itertuples(index=False):
        assert by_region[rid] == total


def test_areas_tile_each_region_exactly_once(rel):
    for rid in rel.areas.region.unique():
        cells = [c for cs in rel.areas.loc[rel.areas.region == rid, 'cells'] for c in cs]
        assert len(cells) == len(set(cells))
        assert set(cells) == {k[1] for k in rel.tree.leaves(rid)}


def test_areas_meet_min_count(rel):
    small = rel.areas.loc[rel.areas['count'] < rel.config.min_count]
    # an area below the minimum can only be a whole region that is itself small
    for _, row in small.iterrows():
        assert len(rel.areas.loc[rel.areas.region == row['region']]) == 1


def test_every_event_is_counted_in_some_leaf(rel, people):
    total_true_leaves = sum(true_area_counts(rel))
    assert total_true_leaves == len(people) - rel.diagnostics['outside_all_regions']


def test_cells_reach_finer_precision_in_dense_areas(rel):
    lengths = [len(k[1]) for k in rel.tree.leaves()]
    assert max(lengths) > rel.config.base_precision
    assert min(lengths) == rel.config.base_precision


def test_seed_makes_release_reproducible(people, regions):
    a = release(people, regions, Config(epsilon=1.0, seed=7, noise='numpy')).areas
    b = release(people, regions, Config(epsilon=1.0, seed=7, noise='numpy')).areas
    pd.testing.assert_frame_equal(a, b)


def test_more_epsilon_means_less_error(people, regions):
    def mae(eps):
        errs = []
        for s in range(3):
            r = release(people, regions, Config(epsilon=eps, seed=s, noise='numpy'))
            errs.append(np.abs(r.areas['count'].values - true_area_counts(r)).mean())
        return np.mean(errs)
    assert mae(4.0) < mae(1.0) < mae(0.25)


def test_privacy_summary_adds_up(rel):
    p = rel.privacy_summary()
    assert math.isclose(p['epsilon_structure'] + p['epsilon_counts'], p['epsilon_total'])
    assert math.isclose(p['epsilon_per_level'] * p['levels'], p['epsilon_counts'])
    assert p['protected_unit'] == 'event'


def test_privtree_parameters_follow_the_paper():
    c = Config(epsilon=1.0, structure_share=0.5, fanout=32)
    lam, delta = c.privtree_params()
    assert math.isclose(lam, (2 * 32 - 1) / 31 / 0.5)
    assert math.isclose(delta, lam * math.log(32))


# ---------- per-person cap ----------

def test_bound_contributions_caps_each_person(people):
    capped = bound_contributions(people, 'person', 2, np.random.default_rng(0))
    assert capped.groupby('person').size().max() <= 2
    # people with few events keep all of them
    sizes = people.groupby('person').size()
    small = sizes[sizes <= 2].index
    assert (capped.groupby('person').size()[small] == sizes[small]).all()


def test_person_cap_scales_noise_and_is_reported(people, regions):
    c = Config(epsilon=1.0, max_events_per_person=3, seed=1)
    assert c.sensitivity == 3
    r = release(people, regions, c)
    assert r.privacy_summary()['protected_unit'].startswith('person')
    assert r.diagnostics['events_used'] < len(people)


def test_person_cap_needs_person_column(regions):
    df = pd.DataFrame(dict(lat=[39.9], lon=[-105.0]))
    with pytest.raises(ValueError):
        release(df, regions, Config(max_events_per_person=2))


def test_assign_regions_marks_outside_points(regions):
    idx = assign_regions(np.array([0.0, 39.9]), np.array([0.0, -105.0]), regions)
    assert idx[0] == -1 and idx[1] >= 0


# ---------- OpenDP ----------

def test_default_noise_is_opendp_and_its_accounting_matches(rel):
    p = rel.privacy_summary()
    assert p['noise'] == 'opendp'
    assert math.isclose(p['epsilon_reported_by_opendp'], p['epsilon_total'], rel_tol=1e-6)


def test_opendp_discrete_laplace_has_right_variance():
    from dpgeo.mechanisms import OpenDPNoise
    z = OpenDPNoise().add_discrete_laplace([0] * 100000, 0.5, 1)
    assert z.dtype.kind == 'i'
    assert abs(z.var() / discrete_laplace_variance(0.5, 1) - 1) < 0.05


def test_opendp_and_numpy_give_similar_accuracy(people, regions):
    errs = {}
    for kind in ('opendp', 'numpy'):
        r = release(people, regions, Config(epsilon=1.0, seed=2, noise=kind))
        errs[kind] = np.median(np.abs(r.areas['count'].values - true_area_counts(r)))
    assert 0.5 < errs['opendp'] / max(errs['numpy'], 1e-9) < 2


def test_unknown_noise_is_rejected(people, regions):
    with pytest.raises(ValueError):
        release(people, regions, Config(noise='bogus'))
