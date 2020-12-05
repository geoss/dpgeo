import pandas as pd
import geohash
import random
import aggregate

cities = pd.read_json('geohash_city_mapping.json', orient='index')
alat, along = geohash.decode(cities.index[random.choice(range(len(cities)))])

locations = []
for i in range(1000000):
    locations.append([int(alat) + random.gauss(0, .001), int(along) + random.gauss(0, .001),])

ghashes = []
for loc in locations:
    ghashes.append(geohash.encode(loc[0], loc[1],precision=8))

hashcount = aggregate.gethashcount(ghashes)

size = 100

##This approach over aggregates
hashindexer = -1
while aggregate.checkhashcount(hashcount, size):
    toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
    biggerhashes = list(aggregate.getbiggerhashes(toosmallhashes))
    mergedhashsum = [aggregate.getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
    bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
    aggregate.deletesubhashes(biggerhashes, hashcount)
    hashcount.update(bignewhashdict)
    hashindexer = hashindexer - 1
    if sum(hashcount.values()) != len(ghashes):
        print("shit")
        break
'''
#A different approach that maintains constant size hashes adn merges them.
mergelist = []
while aggregate.checkhashcount(hashcount, size):
    toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
    for asmallhash in toosmallhashes:
        theneighbors = geohash.neighbours(asmallhash, 'queen')
        neighborsize = {}
        for i in list(theneighbors.values()):
            try:
                neighborsize.update({i: hashcount[i]})
            except KeyError:
                pass
        if size <= max(neighborsize.values()) + hashcount[asmallhash]: #does largest neighbor get us over size threshold
            maxhash = max(neighborsize, key=neighborsize.get)
            mergelist.update({asmallhash: [maxhash]})
            hashcount[asmallhash] = 0
            hashcount[maxhash] =  toosmallhashes[asmallhash] + hashcount[maxhash]
        elif size <= sum(neighborsize.values()) + hashcount[asmallhash] <= size * 1.5: #do all neighbors get us over the size threshold without gettin too big (150% of size)
            maxhash = max(neighborsize, key=neighborsize.get)
            mergelist.update({asmallhash: list(neighborsize.keys())})
            hashcount[asmallhash] = 0
            hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values()) #assign all n'hood pop to the biggest hash
            for k in neighborsize.keys():
                hashcount[k] = 0
        else:
            maxhash = max(neighborsize, key=neighborsize.get)
            mergelist.update({asmallhash: list(neighborsize.keys())})
            hashcount[asmallhash] = 0
            sumofhashes = toosmallhashes[asmallhash] + sum(neighborsize.values())
            for k in neighborsize.keys():
                hashcount[k] = 0
            while sumofhashes < size:
                for dirh, nhash in theneighbors:
                    neighborset = set(geohash.neighbours(nhash, 'queen').values(), theneighbors.values()) #neighbors of neighbors
                neighborsize = {}
                for i in list(neighborset):
                    try:
                        neighborsize.update({i: hashcount[i]})
                    except KeyError:
                        pass
                maxhash = max(neighborsize, key=neighborsize.get)

                    mergelist.update({asmallhash: list(neighborsize.keys())})
                    hashcount[asmallhash] = 0
                    hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values())
                    for k in neighborsize.keys():
                        hashcount[k] = 0
'''




toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
amergelist = []
while len(toosmallhashes) > 0:
    print(len(toosmallhashes))
    for akey in toosmallhashes:
        amergelist.append(aggregate.mergeneighbor(akey, size, hashcount, toosmallhashes))
