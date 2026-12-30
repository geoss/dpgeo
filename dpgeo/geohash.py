"""Vectorized geohash helpers (numpy only).

The encoding matches the repo's geohash.py (and the common Geohash library):
bits alternate longitude, latitude, starting with longitude, and a value
strictly greater than the interval midpoint sets the bit.
"""
import numpy as np

BASE32 = '0123456789bcdefghjkmnpqrstuvwxyz'
_DECODE = {c: i for i, c in enumerate(BASE32)}
_CHARS = np.array(list(BASE32))
# A character that sorts after every geohash character, so that the strings
# that start with prefix h are exactly those in [h, h + END).
END = '{'


def encode(lat, lon, precision):
    """Geohash strings for arrays of latitude and longitude."""
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    n = lat.shape[0]
    lat_lo, lat_hi = np.full(n, -90.0), np.full(n, 90.0)
    lon_lo, lon_hi = np.full(n, -180.0), np.full(n, 180.0)
    codes = np.zeros((n, precision), dtype=np.int64)
    even = True
    for bit in range(5 * precision):
        if even:
            mid = (lon_lo + lon_hi) / 2
            b = lon > mid
            lon_lo = np.where(b, mid, lon_lo)
            lon_hi = np.where(b, lon_hi, mid)
        else:
            mid = (lat_lo + lat_hi) / 2
            b = lat > mid
            lat_lo = np.where(b, mid, lat_lo)
            lat_hi = np.where(b, lat_hi, mid)
        codes[:, bit // 5] |= b.astype(np.int64) << (4 - bit % 5)
        even = not even
    chars = _CHARS[codes]
    return np.array([''.join(row) for row in chars])


def bbox(h):
    """(south, north, west, east) of a geohash cell."""
    lat_lo, lat_hi, lon_lo, lon_hi = -90.0, 90.0, -180.0, 180.0
    even = True
    for c in h:
        cd = _DECODE[c]
        for mask in (16, 8, 4, 2, 1):
            if even:
                mid = (lon_lo + lon_hi) / 2
                if cd & mask:
                    lon_lo = mid
                else:
                    lon_hi = mid
            else:
                mid = (lat_lo + lat_hi) / 2
                if cd & mask:
                    lat_lo = mid
                else:
                    lat_hi = mid
            even = not even
    return lat_lo, lat_hi, lon_lo, lon_hi


def cell_size(precision):
    """(height in degrees latitude, width in degrees longitude) of a cell."""
    bits = 5 * precision
    lon_bits = (bits + 1) // 2
    lat_bits = bits // 2
    return 180.0 / 2 ** lat_bits, 360.0 / 2 ** lon_bits


def children(h):
    return [h + c for c in BASE32]


def cells_covering(south, north, west, east, precision):
    """Every geohash cell of the given precision that overlaps the box."""
    dlat, dlon = cell_size(precision)
    i0 = int(np.floor((south + 90.0) / dlat))
    i1 = int(np.floor((north + 90.0) / dlat))
    j0 = int(np.floor((west + 180.0) / dlon))
    j1 = int(np.floor((east + 180.0) / dlon))
    ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
    lat = -90.0 + (ii.ravel() + 0.5) * dlat
    lon = -180.0 + (jj.ravel() + 0.5) * dlon
    return sorted(set(encode(lat, lon, precision)))


def prefix_count(sorted_hashes, prefix):
    """How many strings in a sorted array start with prefix."""
    lo = np.searchsorted(sorted_hashes, prefix, side='left')
    hi = np.searchsorted(sorted_hashes, prefix + END, side='left')
    return int(hi - lo)
