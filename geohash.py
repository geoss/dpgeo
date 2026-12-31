"""Geohash helpers used by the original, non-private scripts.

Written for this project from the public description of the geohash
algorithm (http://geohash.org, https://en.wikipedia.org/wiki/Geohash), so
it carries this repository's license. It keeps the function names and
results of the file it replaces: encode, decode, decode_exactly, adjacent,
neighbors and getxyindneighs.

Bits alternate longitude, latitude, starting with longitude; a value
strictly greater than the interval midpoint sets the bit.
"""
from math import log10

BASE32 = '0123456789bcdefghjkmnpqrstuvwxyz'
_INDEX = {c: i for i, c in enumerate(BASE32)}


def _bounds(geohash):
    """(lat_lo, lat_hi, lon_lo, lon_hi) of a geohash cell."""
    lat = [-90.0, 90.0]
    lon = [-180.0, 180.0]
    is_lon = True
    for c in geohash:
        value = _INDEX[c]
        for shift in range(4, -1, -1):
            interval = lon if is_lon else lat
            mid = (interval[0] + interval[1]) / 2
            if (value >> shift) & 1:
                interval[0] = mid
            else:
                interval[1] = mid
            is_lon = not is_lon
    return lat[0], lat[1], lon[0], lon[1]


def decode_exactly(geohash):
    """Centre latitude, centre longitude, and the half-height and half-width
    of the cell (the plus/minus error of each)."""
    s, n, w, e = _bounds(geohash)
    return (s + n) / 2, (w + e) / 2, (n - s) / 2, (e - w) / 2


def decode(geohash):
    """Centre latitude and longitude as strings, keeping only the decimal
    places the cell size supports."""
    lat, lon, lat_err, lon_err = decode_exactly(geohash)
    lat_places = max(1, int(round(-log10(lat_err)))) - 1
    lon_places = max(1, int(round(-log10(lon_err)))) - 1
    lats = f"{lat:.{lat_places}f}"
    lons = f"{lon:.{lon_places}f}"
    if '.' in lats:
        lats = lats.rstrip('0')
    if '.' in lons:
        lons = lons.rstrip('0')
    return lats, lons


def encode(latitude, longitude, precision=12):
    """Geohash of a point, `precision` characters long."""
    lat = [-90.0, 90.0]
    lon = [-180.0, 180.0]
    chars = []
    value, nbits, is_lon = 0, 0, True
    while len(chars) < precision:
        interval, x = (lon, longitude) if is_lon else (lat, latitude)
        mid = (interval[0] + interval[1]) / 2
        bit = 1 if x > mid else 0
        if bit:
            interval[0] = mid
        else:
            interval[1] = mid
        value = (value << 1) | bit
        nbits += 1
        is_lon = not is_lon
        if nbits == 5:
            chars.append(BASE32[value])
            value, nbits = 0, 0
    return ''.join(chars)


def getxyindneighs(ohash, x, y):
    """The cell x cells east (negative: west) and y cells north (negative:
    south) of ohash, at the same precision. Longitude wraps around the
    globe; latitude stops at the poles."""
    lat, lon, dlat, dlon = decode_exactly(ohash)
    lat += 2 * dlat * y
    lon += 2 * dlon * x
    lon = (lon + 180.0) % 360.0 - 180.0
    lat = min(max(lat, -90.0 + dlat), 90.0 - dlat)
    return encode(lat, lon, len(ohash))


def adjacent(geohash, direction):
    """The neighbouring cell in direction 'n', 's', 'e' or 'w'."""
    if not geohash:
        raise ValueError('Invalid geohash')
    steps = {'n': (0, 1), 's': (0, -1), 'e': (1, 0), 'w': (-1, 0)}
    if direction not in steps:
        raise ValueError('Invalid direction')
    return getxyindneighs(geohash, *steps[direction])


def neighbors(geohash, rookorqueen="rook"):
    """Neighbouring cells as a dict keyed by direction: the four edge
    neighbours for 'rook', all eight for 'queen'."""
    rook = {'n': adjacent(geohash, 'n'), 'e': adjacent(geohash, 'e'),
            's': adjacent(geohash, 's'), 'w': adjacent(geohash, 'w')}
    if rookorqueen != "queen":
        return rook
    return {'n': rook['n'], 'ne': getxyindneighs(geohash, 1, 1), 'e': rook['e'],
            'se': getxyindneighs(geohash, 1, -1), 's': rook['s'],
            'sw': getxyindneighs(geohash, -1, -1), 'w': rook['w'],
            'nw': getxyindneighs(geohash, -1, 1)}
