import geohash
import aggregate
import make_fake_data as mf

locations = mf.syntheticLocations()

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

exampleoutputfile = dict(hashcount, **mergedareasexport)
fout = "exampleoutputfile.txt"
fo = open(fout, "w")
for k, v in exampleoutputfile.items():
    fo.write(str(k) + ' >>> '+ str(v) + '\n\n')
fo.close()
