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
maxhashaggregation = 1000
print(f'hashcount length: {len(hashcount)}')
print(f'hashcount sum: {sum(hashcount.values())}')
print(f'number of too small hashes: {len(aggregate.gettoosmallhashes(hashcount, size))}')


mergedareaslookup = {}
mergedareasexport = {}
while len(aggregate.gettoosmallhashes(hashcount, size)) > 0:
    origingeohash = aggregate.gettoosmallhashes(hashcount, size)[0]
    mergelist = [origingeohash]
    mergedsize = hashcount[origingeohash]
    hashcount.pop(origingeohash)
    focalhash = str(origingeohash)
    nsize = 0
    #x,y, and dx are for the spiral shaped search from the origin.
    x = y = 0
    dx = 0
    dy = -1

    while mergedsize < size:
        #see if we already aggregated too many places
        if len(mergelist) > maxhashaggregation:
            break

        #update indices for spiral search
        if x == y or (x < 0 and x == -y) or (x > 0 and x == 1-y):
            dx, dy = -dy, dx
        x, y = x+dx, y+dy

        #get next hash in the sprial.
        focalhash = geohash.getxyindneighs(origingeohash, x, y)

        #add it to the merge list
        mergelist.append(focalhash)

        #if it has people add them to mergedsize and remove the area from hashcount
        try:
            nsize = hashcount[focalhash]
            hashcount.pop(focalhash)

        #if it is upopulated see if focal area is in mergelist.
        #if not add the people in the aggregate area and update mergelist
        except:
            try:
                if focalhash not in mergelist:
                    nsize = mergedareaslookup[focalhash]['size']
                    for i in mergedareaslookup[focalhash]['mergedareas']:
                        mergelist.append(i)
            except:
                pass
        #if the focal area is not populated and not part of an existing merge update the lookup table.
        for i in mergelist:
            mergedareaslookup.update({i: {'size': mergedsize + nsize, 'mergedareas': mergelist}})
        mergedsize = mergedsize + nsize
        nsize = 0
    mergedareasexport.update({repr(mergelist): mergedsize})
    checkval = sum(mergedareasexport.values()) + sum(hashcount.values())
    print(f'number of people {checkval}')


'''
mergedareaslookup = {}
mergedareasexport = {}
while len(aggregate.gettoosmallhashes(hashcount, size)) > 0:
    smallhash = aggregate.gettoosmallhashes(hashcount, size)[0]
    print(f'number of too small hashes: {len(aggregate.gettoosmallhashes(hashcount, size))}')
    mergedsize = hashcount[smallhash]
    mergelist = [smallhash]
    focalhash = smallhash
    while mergedsize < size:
        theneighbors = geohash.neighbors(focalhash, rookorqueen="queen")
        for dir, nhash in theneighbors.items():
            nsize = 0
            mergelist.append(nhash)
            try:
                nsize = hashcount[geohash.adjacent(focalhash, dir)]
                hashcount.pop(geohash.adjacent(focalhash, dir))
            except:
                pass
            try:
                nsize = mergedareaslookup[nhash]['size']
                mergelist.append(mergedareaslookup[nhash]['mergedareas'])
                mergedareaslookup.update({nhash: {'size': mergedsize + nsize, 'mergedareas': mergelist}})
            except:
                pass
            mergedareaslookup.update({focalhash: {'size': mergedsize + nsize, 'mergedareas': mergelist}})
            mergedareaslookup.update({nhash: {'size': mergedsize + nsize, 'mergedareas': mergelist}})
            mergedsize = mergedsize + nsize
        focalhash = geohash.adjacent(focalhash, 'n')
    try:
        hashcount.pop(smallhash)
    except:
        pass
    mergedareasexport.update({repr(mergelist): mergedsize})


##This approach over aggregates
# hashindexer = -1
# while aggregate.checkhashcount(hashcount, size):
#     toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
#     biggerhashes = list(aggregate.getbiggerhashes(toosmallhashes))
#     mergedhashsum = [aggregate.getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
#     bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
#     aggregate.deletesubhashes(biggerhashes, hashcount)
#     hashcount.update(bignewhashdict)
#     hashindexer = hashindexer - 1
#     if sum(hashcount.values()) != len(ghashes):
#         print("shit")
#         break
#
# #A different approach that maintains constant size hashes adn merges them.
# mergelist = []
# while aggregate.checkhashcount(hashcount, size):
#     toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
#     for asmallhash in toosmallhashes:
#         theneighbors = geohash.neighbors(asmallhash, 'queen')
#         neighborsize = {}
#         for i in list(theneighbors.values()):
#             try:
#                 neighborsize.update({i: hashcount[i]})
#             except KeyError:
#                 pass
#         if size <= max(neighborsize.values()) + hashcount[asmallhash]: #does largest neighbor get us over size threshold
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: [maxhash]})
#             hashcount[asmallhash] = 0
#             hashcount[maxhash] =  toosmallhashes[asmallhash] + hashcount[maxhash]
#         elif size <= sum(neighborsize.values()) + hashcount[asmallhash] <= size * 1.5: #do all neighbors get us over the size threshold without gettin too big (150% of size)
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: list(neighborsize.keys())})
#             hashcount[asmallhash] = 0
#             hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values()) #assign all n'hood pop to the biggest hash
#             for k in neighborsize.keys():
#                 hashcount[k] = 0
#         else:
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: list(neighborsize.keys())})
#             hashcount[asmallhash] = 0
#             sumofhashes = toosmallhashes[asmallhash] + sum(neighborsize.values())
#             for k in neighborsize.keys():
#                 hashcount[k] = 0
#             while sumofhashes < size:
#                 for dirh, nhash in theneighbors:
#                     neighborset = set(geohash.neighbors(nhash, 'queen').values(), theneighbors.values()) #neighbors of neighbors
#                 neighborsize = {}
#                 for i in list(neighborset):
#                     try:
#                         neighborsize.update({i: hashcount[i]})
#                     except KeyError:
#                         pass
#                 maxhash = max(neighborsize, key=neighborsize.get)
#
#                     mergelist.update({asmallhash: list(neighborsize.keys())})
#                     hashcount[asmallhash] = 0
#                     hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values())
#                     for k in neighborsize.keys():
#                         hashcount[k] = 0
##This approach over aggregates
# hashindexer = -1
# while aggregate.checkhashcount(hashcount, size):
#     toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
#     biggerhashes = list(aggregate.getbiggerhashes(toosmallhashes))
#     mergedhashsum = [aggregate.getmergedhashsum(abiggerhash, hashcount) for abiggerhash in biggerhashes]
#     bignewhashdict = dict(zip(biggerhashes, mergedhashsum))
#     aggregate.deletesubhashes(biggerhashes, hashcount)
#     hashcount.update(bignewhashdict)
#     hashindexer = hashindexer - 1
#     if sum(hashcount.values()) != len(ghashes):
#         print("shit")
#         break
#
# #A different approach that maintains constant size hashes adn merges them.
# mergelist = []
# while aggregate.checkhashcount(hashcount, size):
#     toosmallhashes = aggregate.gettoosmallhashes(hashcount, size)
#     for asmallhash in toosmallhashes:
#         theneighbors = geohash.neighbors(asmallhash, 'queen')
#         neighborsize = {}
#         for i in list(theneighbors.values()):
#             try:
#                 neighborsize.update({i: hashcount[i]})
#             except KeyError:
#                 pass
#         if size <= max(neighborsize.values()) + hashcount[asmallhash]: #does largest neighbor get us over size threshold
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: [maxhash]})
#             hashcount[asmallhash] = 0
#             hashcount[maxhash] =  toosmallhashes[asmallhash] + hashcount[maxhash]
#         elif size <= sum(neighborsize.values()) + hashcount[asmallhash] <= size * 1.5: #do all neighbors get us over the size threshold without gettin too big (150% of size)
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: list(neighborsize.keys())})
#             hashcount[asmallhash] = 0
#             hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values()) #assign all n'hood pop to the biggest hash
#             for k in neighborsize.keys():
#                 hashcount[k] = 0
#         else:
#             maxhash = max(neighborsize, key=neighborsize.get)
#             mergelist.update({asmallhash: list(neighborsize.keys())})
#             hashcount[asmallhash] = 0
#             sumofhashes = toosmallhashes[asmallhash] + sum(neighborsize.values())
#             for k in neighborsize.keys():
#                 hashcount[k] = 0
#             while sumofhashes < size:
#                 for dirh, nhash in theneighbors:
#                     neighborset = set(geohash.neighbors(nhash, 'queen').values(), theneighbors.values()) #neighbors of neighbors
#                 neighborsize = {}
#                 for i in list(neighborset):
#                     try:
#                         neighborsize.update({i: hashcount[i]})
#                     except KeyError:
#                         pass
#                 maxhash = max(neighborsize, key=neighborsize.get)
#
#                     mergelist.update({asmallhash: list(neighborsize.keys())})
#                     hashcount[asmallhash] = 0
#                     hashcount[maxhash] = toosmallhashes[asmallhash] + sum(neighborsize.values())
#                     for k in neighborsize.keys():
#                         hashcount[k] = 0






newsmalllist = []
smallarearemovelist = []
hashcountremovelist = []
for akey in toosmallhashes:
    if type(akey) is not dict:
        mergedneighborlist, bigenough, tsrml, ghrml, newsmallarea = aggregate.mergeneighbor(akey, size, hashcount, toosmallhashes)

        smallarearemovelist.append(tsrml)
        hashcountremovelist.append(ghrml)


        if bigenough:
            amergelist.append(mergedneighborlist)
            print(f'Successful neighbor merge: {akey}')
            print(f'hashcount length: {len(hashcount)}')
            print(f'hashcount sum: {sum(hashcount.values())}')
            print(f'number of too small hashes: {len(toosmallhashes)}')

        else:
            newsmalllist.append(newsmallarea)
            print("need to find more people")
flat_smallarearemovelist = set([item for sublist in smallarearemovelist for item in sublist])
flat_hashcountremovelist = set([item for sublist in hashcountremovelist for item in sublist])
for i in flat_hashcountremovelist:
    hashcount.pop(i)

sdict = {}
for i in newsmalllist:
    sdict.update({repr(i[0]['hashes']): i[0]['size']})

#data about mergelist
mpopsum = 0
for q in amergelist:
    mpopsum = mpopsum + q['size']
print(mpopsum)
print(mpopsum + sum(hashcount.values()))
'''