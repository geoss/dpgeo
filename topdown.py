"""
Top-down geohash aggregation to a minimum count (the non-private method).

This is the algorithm from get_test_data_topdown.py, moved into a function so
it can be tested, with three fixes:

1. Small cells no longer swallow their large siblings. Before, a cell under
   the threshold grew by spiralling through its siblings and absorbing every
   cell it met, empty or populated, so large siblings were merged away and
   never split further. In test runs one area could end up holding 30% to
   100% of all points. Now a small cell absorbs only small siblings. If its
   small siblings together still fall short, it is set aside and, at the end,
   joins the touching output area that has the fewest points. Large cells
   therefore keep splitting.
2. Empty cells are left out of areas. They hold no points, so including them
   only made areas bigger without changing any count.
3. Cells that are still large at the finest precision are now exported.
   Before, they stayed in the working table and were never written out.
4. Counts are conserved and checked: every input point ends up in exactly one
   output area.

The differentially private method lives in the dpgeo package; this module is
kept as the baseline it is compared against.
"""
import pandas as pd

import geohash

# Enough spiral steps to visit every sibling inside a parent cell. A parent
# holds 32 children laid out 8x4 or 4x8, so a spiral of radius 8 covers them.
_SPIRAL_STEPS = 17 * 17


def _spiral_offsets(steps=_SPIRAL_STEPS):
    """Offsets (x, y) of a square spiral around the origin, origin excluded."""
    x = y = 0
    dx, dy = 0, -1
    out = []
    for _ in range(steps):
        if x == y or (x < 0 and x == -y) or (x > 0 and x == 1 - y):
            dx, dy = -dy, dx
        x, y = x + dx, y + dy
        out.append((x, y))
    return out


_OFFSETS = _spiral_offsets()


def _siblings_in_spiral_order(originhash):
    """Siblings of originhash (same parent), nearest first, no duplicates."""
    parent = originhash[:-1]
    seen = {originhash}
    order = []
    for x, y in _OFFSETS:
        h = geohash.getxyindneighs(originhash, x, y)
        if h[:-1] != parent or h in seen:
            continue
        seen.add(h)
        order.append(h)
    return order


def _box(h):
    lat, lon, dlat, dlon = geohash.decode_exactly(h)
    return lat - dlat, lat + dlat, lon - dlon, lon + dlon


def _touch(a, b, tol=1e-12):
    """True if two boxes share an edge or overlap (corners alone do not count)."""
    s1, n1, w1, e1 = a
    s2, n2, w2, e2 = b
    lat_overlap = min(n1, n2) - max(s1, s2)
    lon_overlap = min(e1, e2) - max(w1, w2)
    return (lat_overlap > tol and lon_overlap > -tol) or \
           (lon_overlap > tol and lat_overlap > -tol)


def _smallest_touching_area(hashes, hashexport):
    """Key of the output area that touches `hashes` and has the fewest points.
    Falls back to the nearest area by box centre if none touches."""
    boxes = [_box(h) for h in hashes]
    best, bestkey = None, None
    nearest, nearestkey = None, None
    cy = sum((b[0] + b[1]) / 2 for b in boxes) / len(boxes)
    cx = sum((b[2] + b[3]) / 2 for b in boxes) / len(boxes)
    for key, count in hashexport.items():
        areaboxes = [_box(h) for h in eval(key)]
        if any(_touch(a, b) for a in boxes for b in areaboxes):
            if best is None or count < best:
                best, bestkey = count, key
        d = min(((ab[0] + ab[1]) / 2 - cy) ** 2 + ((ab[2] + ab[3]) / 2 - cx) ** 2
                for ab in areaboxes)
        if nearest is None or d < nearest:
            nearest, nearestkey = d, key
    return bestkey if bestkey is not None else nearestkey


def topdown_aggregate(locations, size=100, startprecision=3, stopprecision=8):
    """
    Partition points into geohash areas that each hold at least `size` points.

    :param locations: DataFrame with columns 'lat' and 'lon'
    :param size: minimum number of points per output area
    :param startprecision: coarsest geohash length; every cell at this length
        must already hold at least `size` points
    :param stopprecision: finest geohash length
    :return: dict mapping repr(list of geohashes) -> point count
    """
    locations = locations[['lat', 'lon']].copy()
    n = len(locations)
    top = 'hash' + str(stopprecision)
    locations[top] = [geohash.encode(a, b, precision=stopprecision)
                      for a, b in zip(locations.lat, locations.lon)]
    for p in range(stopprecision, startprecision, -1):
        locations['hash' + str(p - 1)] = locations['hash' + str(p)].str[:-1]
    smallest = locations.groupby('hash' + str(startprecision)).size().min()
    if smallest < size:
        raise ValueError(f"at least one geohash below minimum size ({smallest})")

    hashexport = {}
    orphans = []  # (hashes, count) groups that never reached `size`
    for p in range(startprecision, stopprecision):
        col, nextcol = 'hash' + str(p), 'hash' + str(p + 1)

        # current-level cells that cannot be split into two areas of `size`
        countscurrent = locations.groupby(col).size()
        movetoexport = countscurrent.loc[countscurrent < (size * 2)]
        hashexport.update({repr([g]): int(c) for g, c in movetoexport.items()})
        locations = locations.loc[~locations[col].isin(movetoexport.index)]

        # next-level cells too small to be their own area, smallest first
        countsnext = locations.groupby(nextcol).size()
        toosmall = countsnext.loc[countsnext < size].sort_values()

        merged = {}  # geohash -> the merge list it belongs to
        for originhash, originsize in toosmall.items():
            if originhash in merged:
                continue
            mergelist = [originhash]
            mergedsize = int(originsize)
            siblings = _siblings_in_spiral_order(originhash)

            # take small siblings that are not yet merged, nearest first
            for h in siblings:
                if mergedsize >= size:
                    break
                if h in merged:
                    continue
                c = int(countsnext.get(h, 0))
                if 0 < c < size:
                    mergelist.append(h)
                    mergedsize += c

            mergelist = sorted(set(mergelist))
            for h in mergelist:
                merged[h] = mergelist
            if mergedsize >= size:
                hashexport[repr(mergelist)] = mergedsize
            else:
                # not enough small siblings: set aside, attach at the end
                orphans.append((mergelist, mergedsize))

        used = set(merged)
        locations = locations.loc[~locations[nextcol].isin(used)]

    # cells still large at the finest precision become their own areas
    for g, c in locations.groupby(top).size().items():
        hashexport[repr([g])] = int(c)

    # each leftover group joins the touching area with the fewest points
    for hashes, c in orphans:
        target = _smallest_touching_area(hashes, hashexport)
        hashexport[repr(sorted(set(eval(target) + hashes)))] = hashexport.pop(target) + c

    # an area made of all 32 children is just the parent cell
    for key in list(hashexport):
        hashes = eval(key)
        if len(hashes) == 32 and len({h[:-1] for h in hashes}) == 1:
            hashexport[repr([hashes[0][:-1]])] = hashexport.pop(key)

    total = sum(hashexport.values())
    if total != n:
        raise AssertionError(f"lost points: {total} of {n} in output")
    return hashexport
