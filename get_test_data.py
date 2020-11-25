import pandas as pd
import geohash
import random
import aggregate

cities = pd.read_json('geohash_city_mapping.json', orient='index')
alat, along = geohash.decode(cities.index[random.choice(range(len(cities)))])

locations = []
for i in range(100000):
    locations.append([int(alat) + random.gauss(0, .001), int(along) + random.gauss(0, .001),])

ghashes = []
for loc in locations:
    ghashes.append(geohash.encode(loc[0], loc[1],precision=7))

hashcount = aggregate.gethashcount(ghashes)

size = 100

while aggregate.checkhashcount(hashcount, size):
    toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
    biggerhashes = aggregate.getbiggerhashes(toosmallhashes)
    mergedhashsum = [aggregate.getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
    bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
    fixmejunklist = [hashcount.pop(key) for key in toosmallhashes]
    del fixmejunklist
    hashcount.update(bignewhashdict)