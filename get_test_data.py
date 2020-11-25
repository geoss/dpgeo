import numpy as np
import pandas as pd
import geohash
import random
import aggregate


random.seed(333)

cities = pd.read_json('geohash_city_mapping.json', orient='index')
alat, along = geohash.decode(cities.index[random.choice(range(len(cities)))])

locations = []
for i in range(100000):
    locations.append([int(alat) + random.uniform(0, .1), int(along) + random.gauss(0, .1),])

startprecision = 7
stopprecision = 5
currentprecision = startprecision

ghashes = []
for loc in locations:
    ghashes.append(geohash.encode(loc[0], loc[1],precision=startprecision))

hashcount = aggregate.gethashcount(ghashes)
print(currentprecision, len(hashcount), sum(hashcount.values()))

size = 100

#while aggregate.checkhashcount(hashcount, size): # without precision limit
while aggregate.checkhashcount(hashcount, size) and currentprecision>stopprecision:
    toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
    print('\t',len(toosmallhashes))
    biggerhashes = aggregate.getbiggerhashes(toosmallhashes)
    mergedhashresults = [aggregate.getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
    mergedhashsum = [amergedhashresult[0] for amergedhashresult in mergedhashresults]
    bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
    hashestoremove = [ahash for amergedhashresult in mergedhashresults for ahash in amergedhashresult[1]]
    fixmejunklist = [hashcount.pop(key) for key in hashestoremove]
    del fixmejunklist
    hashcount.update(bignewhashdict)
    currentprecision = len(next(iter(biggerhashes)))
    print(currentprecision, len(hashcount), sum(hashcount.values()))

hashlengths = [len(ahash) for ahash in hashcount.keys()]
print('\n')
print(pd.Series(hashlengths).value_counts())
print('\n')
print([count for count in hashcount.values() if count<size]) 
