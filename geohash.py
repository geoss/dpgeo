from math import log10

#  from: https://github.com/vinsci/geohash/blob/master/Geohash/geohash.py
#  Note: the alphabet in geohash differs from the common base32
#  alphabet described in IETF's RFC 4648
#  (http://tools.ietf.org/html/rfc4648)
__base32 = '0123456789bcdefghjkmnpqrstuvwxyz'
__decodemap = { }
for i in range(len(__base32)):
    __decodemap[__base32[i]] = i
del i

def decode_exactly(geohash):
    """
    Decode the geohash to its exact values, including the error
    margins of the result.  Returns four float values: latitude,
    longitude, the plus/minus error for latitude (as a positive
    number) and the plus/minus error for longitude (as a positive
    number).
    """
    lat_interval, lon_interval = (-90.0, 90.0), (-180.0, 180.0)
    lat_err, lon_err = 90.0, 180.0
    is_even = True
    for c in geohash:
        cd = __decodemap[c]
        for mask in [16, 8, 4, 2, 1]:
            if is_even: # adds longitude info
                lon_err /= 2
                if cd & mask:
                    lon_interval = ((lon_interval[0]+lon_interval[1])/2, lon_interval[1])
                else:
                    lon_interval = (lon_interval[0], (lon_interval[0]+lon_interval[1])/2)
            else:      # adds latitude info
                lat_err /= 2
                if cd & mask:
                    lat_interval = ((lat_interval[0]+lat_interval[1])/2, lat_interval[1])
                else:
                    lat_interval = (lat_interval[0], (lat_interval[0]+lat_interval[1])/2)
            is_even = not is_even
    lat = (lat_interval[0] + lat_interval[1]) / 2
    lon = (lon_interval[0] + lon_interval[1]) / 2
    return lat, lon, lat_err, lon_err

def decode(geohash):
    """
    Decode geohash, returning two strings with latitude and longitude
    containing only relevant digits and with trailing zeroes removed.
    """
    lat, lon, lat_err, lon_err = decode_exactly(geohash)
    # Format to the number of decimals that are known
    lats = "%.*f" % (max(1, int(round(-log10(lat_err)))) - 1, lat)
    lons = "%.*f" % (max(1, int(round(-log10(lon_err)))) - 1, lon)
    if '.' in lats: lats = lats.rstrip('0')
    if '.' in lons: lons = lons.rstrip('0')
    return lats, lons

def encode(latitude, longitude, precision=12):
    """
    Encode a position given in float arguments latitude, longitude to
    a geohash which will have the character count precision.
    """
    lat_interval, lon_interval = (-90.0, 90.0), (-180.0, 180.0)
    geohash = []
    bits = [ 16, 8, 4, 2, 1 ]
    bit = 0
    ch = 0
    even = True
    while len(geohash) < precision:
        if even:
            mid = (lon_interval[0] + lon_interval[1]) / 2
            if longitude > mid:
                ch |= bits[bit]
                lon_interval = (mid, lon_interval[1])
            else:
                lon_interval = (lon_interval[0], mid)
        else:
            mid = (lat_interval[0] + lat_interval[1]) / 2
            if latitude > mid:
                ch |= bits[bit]
                lat_interval = (mid, lat_interval[1])
            else:
                lat_interval = (lat_interval[0], mid)
        even = not even
        if bit < 4:
            bit += 1
        else:
            geohash += __base32[ch]
            bit = 0
            ch = 0
    return ''.join(geohash)

def adjacent(geohash, direction):
    """
    Determines adjacent cell in given direction.
    :param geohash: cell to which adjacent cell is required
    :param direction: direction from geohash, string, one of n, s, e, w
    :returns: geohash of adjacent cell
    >>> geohash.adjacent('gcpuyph', 'n')
    >>> gcpuypk
    """
    if not geohash:
        raise ValueError('Invalid geohash')
    if direction not in ('nsew'):
        raise ValueError('Invalid direction')

    neighbour = {
        'n': ['p0r21436x8zb9dcf5h7kjnmqesgutwvy',
              'bc01fg45238967deuvhjyznpkmstqrwx'],
        's': ['14365h7k9dcfesgujnmqp0r2twvyx8zb',
              '238967debc01fg45kmstqrwxuvhjyznp'],
        'e': ['bc01fg45238967deuvhjyznpkmstqrwx',
              'p0r21436x8zb9dcf5h7kjnmqesgutwvy'],
        'w': ['238967debc01fg45kmstqrwxuvhjyznp',
              '14365h7k9dcfesgujnmqp0r2twvyx8zb'],
    }

    border = {
        'n': ['prxz',     'bcfguvyz'],
        's': ['028b',     '0145hjnp'],
        'e': ['bcfguvyz', 'prxz'],
        'w': ['0145hjnp', '028b'],
    }

    last_char = geohash[-1]
    parent = geohash[:-1]  # parent is hash without last char

    typ = len(geohash) % 2

    # check for edge-cases which don't share common prefix
    if last_char in border[direction][typ] and parent:
        parent = adjacent(parent, direction)

    index = neighbour[direction][typ].index(last_char)
    return parent + __base32[index]


def neighbors(geohash, rookorqueen = "rook"):
    """
    Returns all 8 adjacent cells to specified geohash::
        | nw | n | ne |
        |  w | * | e  |
        | sw | s | se |
    :param geohash: string, geohash neighbors are required of
    :returns: neighbors as dict of geohashes with properties n,ne,e,se,s,sw,w,nw
    >>> neighbors = geohash.neighbors('gcpuyph')
    >>> neighbors
    >>> ('gcpuypk', 'gcpuypm', 'gcpuypj', 'gcpuynv', 'gcpuynu', 'gcpuyng', 'gcpuyp5', 'gcpuyp7')
    >>> neighbors.ne
    >>> gcpuypm
    """
    n = adjacent(geohash, 'n')
    ne = adjacent(n, 'e')
    e = adjacent(geohash, 'e')
    s = adjacent(geohash, 's')
    se = adjacent(s, 'e')
    w = adjacent(geohash, 'w')
    sw = adjacent(s, 'w')
    nw = adjacent(n, 'w')
    if rookorqueen == "rook":
        return {'n':n, 'e':e, 's':s, 'w':w}
    if rookorqueen == "queen":
        return {'n':n, 'ne':ne, 'e':e, 'se':se, 's':s, 'sw':sw,  'w':w,  'nw':nw}

def getxyindneighs(ohash, x, y):
    '''

    :param ohash: origin point
    :param x: number fo hashes east(+) or west(-)
    :param y: number of hashes north(+) or south(-)
    :return: a geohash x, y hashes away from origin
    '''
    focalhash = ohash
    if x == 0:
        if y == 0:
            return focalhash
        if y > 0: #north
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "n")
            return focalhash
        if y < 0: #south
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "s")
            return focalhash
    if x > 0: #east
        for i in range(abs(x)):
            focalhash = adjacent(focalhash, "e")
        if y == 0:
            return focalhash
        if y > 0:  # north
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "n")
            return focalhash
        if y < 0: #south
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "s")
            return focalhash
    if x < 0:  # west
        for i in range(abs(x)):
            focalhash = adjacent(focalhash, "w")
        if y == 0:
            return focalhash
        if y > 0:  # north
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "n")
            return focalhash
        if y < 0:  # south
            for i in range(abs(y)):
                focalhash = adjacent(focalhash, "s")
            return focalhash