"""Synthetic counties and events for testing and demonstration.

The counties are irregular polygons with wiggly shared borders that do not
line up with the geohash grid, which is the hard case for packing cells into
counties. The events mimic sensitive point events, such as customer visits or
service requests: a few dense towns of
different sizes, a corridor between two of them, and a thin rural
background. Each person has a home and several events near it, so the
per-person cap can be tried.
"""
import numpy as np
import pandas as pd

from .geometry import Region

# Default study area: roughly the size of the Colorado Front Range.
BOUNDS = dict(south=39.5, north=40.3, west=-105.5, east=-104.5)


def synthetic_regions(nx=4, ny=3, bounds=BOUNDS, wiggle=0.25, points_per_edge=6, seed=0):
    """An nx-by-ny tiling of the bounds into irregular 'counties'.

    Column widths and row heights vary, interior corners are jittered, and
    every interior border is a wiggly line shared exactly by its two
    neighbours, so the regions tile the area with no gaps or overlaps.
    """
    rng = np.random.default_rng(seed)
    xs = np.cumsum(np.r_[0, rng.uniform(0.6, 1.4, nx)])
    ys = np.cumsum(np.r_[0, rng.uniform(0.6, 1.4, ny)])
    xs = bounds['west'] + (bounds['east'] - bounds['west']) * xs / xs[-1]
    ys = bounds['south'] + (bounds['north'] - bounds['south']) * ys / ys[-1]
    cw, rh = np.diff(xs).min(), np.diff(ys).min()

    V = np.zeros((nx + 1, ny + 1, 2))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = xs[i], ys[j]
            if 0 < i < nx:
                x += rng.uniform(-0.2, 0.2) * cw
            if 0 < j < ny:
                y += rng.uniform(-0.2, 0.2) * rh
            V[i, j] = (x, y)

    edges = {}

    def edge(a, b):
        """Polyline from vertex a to vertex b (grid indices), shared."""
        key = (a, b) if a < b else (b, a)
        if key not in edges:
            p, q = V[key[0]], V[key[1]]
            on_border = (key[0][0] == key[1][0] and key[0][0] in (0, nx)) or \
                        (key[0][1] == key[1][1] and key[0][1] in (0, ny))
            t = np.linspace(0, 1, points_per_edge + 2)[1:-1]
            mid = p + np.outer(t, q - p)
            if not on_border:
                d = q - p
                normal = np.array([-d[1], d[0]]) / np.hypot(*d)
                amp = wiggle * np.hypot(*d) / points_per_edge
                offs = rng.uniform(-1, 1, len(t)) * amp
                offs = np.convolve(offs, [0.5, 1, 0.5], mode='same')
                mid = mid + np.outer(offs, normal)
            edges[key] = np.vstack([p, mid])  # from key[0], excludes key[1]
        line = edges[key]
        if key == (a, b):
            return line
        full = np.vstack([line, V[key[1]]])
        return full[::-1][:-1]

    regions = []
    for j in range(ny):
        for i in range(nx):
            ring = np.vstack([edge((i, j), (i + 1, j)),
                              edge((i + 1, j), (i + 1, j + 1)),
                              edge((i + 1, j + 1), (i, j + 1)),
                              edge((i, j + 1), (i, j))])
            rid = f"C{j * nx + i + 1:02d}"
            regions.append(Region(rid, [ring], name=f"County {j * nx + i + 1}"))
    return regions


def synthetic_people(n_people=60000, mean_events=3.0, bounds=BOUNDS, seed=1):
    """Events with person ids.

    Homes come from a mix of towns (Gaussian clusters of different sizes),
    a corridor between two towns, and a uniform rural background. Each
    person has 1 + Poisson(mean_events - 1) events scattered near home, so
    a few people have many events.
    """
    rng = np.random.default_rng(seed)
    s, n, w, e = bounds['south'], bounds['north'], bounds['west'], bounds['east']
    towns = [  # (lat frac, lon frac, spread in degrees, weight)
        (0.55, 0.35, 0.035, 0.30), (0.40, 0.62, 0.050, 0.22),
        (0.78, 0.25, 0.020, 0.10), (0.22, 0.30, 0.025, 0.08),
        (0.70, 0.75, 0.015, 0.06), (0.15, 0.80, 0.030, 0.05),
    ]
    w_corridor, w_rural = 0.09, 0.10
    weights = np.array([t[3] for t in towns] + [w_corridor, w_rural])
    weights = weights / weights.sum()
    kind = rng.choice(len(weights), size=n_people, p=weights)

    hlat = np.empty(n_people)
    hlon = np.empty(n_people)
    for t, (fy, fx, sd, _) in enumerate(towns):
        m = kind == t
        hlat[m] = s + fy * (n - s) + rng.normal(0, sd, m.sum())
        hlon[m] = w + fx * (e - w) + rng.normal(0, sd * 1.3, m.sum())
    m = kind == len(towns)  # corridor between the two largest towns
    u = rng.uniform(0, 1, m.sum())
    a, b = towns[0], towns[1]
    hlat[m] = s + (a[0] + u * (b[0] - a[0])) * (n - s) + rng.normal(0, 0.006, m.sum())
    hlon[m] = w + (a[1] + u * (b[1] - a[1])) * (e - w) + rng.normal(0, 0.006, m.sum())
    m = kind == len(towns) + 1
    hlat[m] = rng.uniform(s, n, m.sum())
    hlon[m] = rng.uniform(w, e, m.sum())

    k = 1 + rng.poisson(mean_events - 1, n_people)
    person = np.repeat(np.arange(n_people), k)
    lat = np.repeat(hlat, k) + rng.normal(0, 0.004, k.sum())
    lon = np.repeat(hlon, k) + rng.normal(0, 0.005, k.sum())
    df = pd.DataFrame(dict(person=person, lat=lat, lon=lon))
    inside = (df.lat > s) & (df.lat < n) & (df.lon > w) & (df.lon < e)
    return df.loc[inside].reset_index(drop=True)
