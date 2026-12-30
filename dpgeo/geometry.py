"""Just enough polygon geometry to pack geohash cells into regions.

A region is a list of rings. Each ring is an (m, 2) array of (lon, lat)
vertices; the last vertex need not repeat the first. Inside-ness uses the
even-odd rule over all rings, so multipolygons and holes both work.
"""
import numpy as np


class Region:
    """An irregular polygon such as a county."""

    def __init__(self, region_id, rings, name=None):
        self.id = region_id
        self.name = name if name is not None else str(region_id)
        self.rings = [np.asarray(r, dtype=float) for r in rings]
        allpts = np.vstack(self.rings)
        self.west, self.south = allpts.min(axis=0)
        self.east, self.north = allpts.max(axis=0)
        # every edge of every ring, as (x1, y1, x2, y2)
        segs = []
        for r in self.rings:
            nxt = np.roll(r, -1, axis=0)
            segs.append(np.hstack([r, nxt]))
        self.edges = np.vstack(segs)

    def contains(self, lon, lat):
        """Boolean array: which points fall inside the region."""
        lon = np.asarray(lon, dtype=float)
        lat = np.asarray(lat, dtype=float)
        inside = np.zeros(lon.shape, dtype=bool)
        box = (lon >= self.west) & (lon <= self.east) & \
              (lat >= self.south) & (lat <= self.north)
        if not box.any():
            return inside
        x, y = lon[box], lat[box]
        hit = np.zeros(x.shape, dtype=bool)
        for x1, y1, x2, y2 in self.edges:
            crosses = (y1 > y) != (y2 > y)
            if not crosses.any():
                continue
            xint = x1 + (y - y1) * (x2 - x1) / (y2 - y1 + 0.0)
            hit ^= crosses & (x < xint)
        inside[box] = hit
        return inside

    def box_relation(self, south, north, west, east):
        """'inside', 'outside' or 'boundary' for a lat/lon box."""
        if east < self.west or west > self.east or \
           north < self.south or south > self.north:
            return 'outside'
        if _any_segment_hits_box(self.edges, west, east, south, north):
            return 'boundary'
        cx, cy = (west + east) / 2, (south + north) / 2
        return 'inside' if self.contains([cx], [cy])[0] else 'outside'

    def area_km2(self):
        """Approximate area (equirectangular projection at the region's mid-latitude)."""
        k = np.cos(np.radians((self.south + self.north) / 2))
        total = 0.0
        for r in self.rings:
            x, y = r[:, 0] * k * 111.32, r[:, 1] * 110.57
            total += 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        return abs(total)


def _any_segment_hits_box(edges, xmin, xmax, ymin, ymax):
    """Liang-Barsky clipping, vectorized over segments. True if any segment
    passes through or lies inside the box."""
    x0, y0, x1, y1 = edges.T
    dx, dy = x1 - x0, y1 - y0
    t0 = np.zeros(len(edges))
    t1 = np.ones(len(edges))
    ok = np.ones(len(edges), dtype=bool)
    for p, q in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        zero = p == 0
        ok &= ~(zero & (q < 0))
        with np.errstate(divide='ignore', invalid='ignore'):
            t = np.where(zero, 0.0, q / np.where(zero, 1.0, p))
        neg = (p < 0) & ~zero
        pos = (p > 0) & ~zero
        t0 = np.where(neg, np.maximum(t0, t), t0)
        t1 = np.where(pos, np.minimum(t1, t), t1)
    return bool((ok & (t0 <= t1)).any())


def boxes_touch(a, b, tol=1e-12):
    """True if boxes (south, north, west, east) share an edge or overlap.
    Touching only at a corner does not count."""
    lat_overlap = min(a[1], b[1]) - max(a[0], b[0])
    lon_overlap = min(a[3], b[3]) - max(a[2], b[2])
    return (lat_overlap > tol and lon_overlap > -tol) or \
           (lon_overlap > tol and lat_overlap > -tol)


def touching_matrix(boxes, tol=1e-12):
    """n x n boolean matrix of which boxes share an edge (vectorized)."""
    b = np.asarray(boxes, dtype=float)
    s, n, w, e = b[:, 0], b[:, 1], b[:, 2], b[:, 3]
    lat_ov = np.minimum(n[:, None], n[None, :]) - np.maximum(s[:, None], s[None, :])
    lon_ov = np.minimum(e[:, None], e[None, :]) - np.maximum(w[:, None], w[None, :])
    m = ((lat_ov > tol) & (lon_ov > -tol)) | ((lon_ov > tol) & (lat_ov > -tol))
    np.fill_diagonal(m, False)
    return m


def load_geojson(path, id_field, name_field=None):
    """Regions from a GeoJSON FeatureCollection of Polygons or MultiPolygons
    (for example county boundaries from the Census Bureau, converted to
    GeoJSON). id_field is looked up in each feature's properties, then on the
    feature itself (some files keep the id there)."""
    import json
    with open(path) as f:
        data = json.load(f)
    regions = []
    for feat in data['features']:
        g = feat['geometry']
        if g['type'] == 'Polygon':
            polys = [g['coordinates']]
        elif g['type'] == 'MultiPolygon':
            polys = g['coordinates']
        else:
            continue
        rings = [np.asarray(ring)[:-1] if ring[0] == ring[-1] else np.asarray(ring)
                 for poly in polys for ring in poly]
        props = feat.get('properties') or {}
        rid = props[id_field] if id_field in props else feat.get(id_field)
        regions.append(Region(rid, rings, props.get(name_field) if name_field else None))
    return regions
