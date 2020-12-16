import pandas as pd
import geohash
import aggregate
import make_fake_data as mf

#import random
#random.seed(1111)


n = 100000
locations = mf.syntheticLocations(n, dist='mixed', scale=0.01)
#locations = mf.syntheticLocations()

ghashes = []
for loc in locations:
    ghashes.append(geohash.encode(loc[0], loc[1],precision=8))

hashcount = aggregate.gethashcount(ghashes)
size = 100
print(f'hashcount length: {len(hashcount)}')
print(f'hashcount sum: {sum(hashcount.values())}')
print(f'number of too small hashes: {len(aggregate.gettoosmallhashes(hashcount, size))}')


mergedareaslookup = {}
mergedareasexport = {}
checkval = sum(hashcount.values())
maxhashcatcher = []
troublehash = None
maxhashaggregation = 1000
while len(aggregate.gettoosmallhashes(hashcount, size)) > 0:

    origingeohash = pd.Series(hashcount).sort_values().index[0] # get smallest hash
    mergelist = [origingeohash]
    mergedsize = hashcount[origingeohash]
    hashcountcollector = {origingeohash:hashcount[origingeohash]}
    hashcount.pop(origingeohash)
    #focalhash = str(origingeohash)  # xxxx what is this line for?
    nsize = 0
    #x,y, and dx are for the spiral shaped search from the origin.
    x = y = 0
    dx = 0
    dy = -1

    lowerthanmaxhash = True
    while mergedsize < size:
        #see if we already aggregated too many places
        if len(mergelist) > maxhashaggregation:   
            #print(origingeohash, mergedsize, len(hashcount), maxhashaggregation)
            #remove all used hashes from the lookup object
            for ghash in mergelist:
                mergedareaslookup.pop(ghash)
            #return all populated hashes to the source object
            hashcount.update(hashcountcollector)
            #set flag to not let this too small area get into the export object
            lowerthanmaxhash = False
            #sometimes there truly is a spatial outlier; bump up the threshold in this case
            #note: this only handles the case of one spatial outlier (could go into endless loop if more than 1)
            maxhashcatcher.append(origingeohash)
            # if a geohash origin has failed too many times, bump up the threshold
            if maxhashcatcher.count(origingeohash) > 30:
                maxhashaggregation += 500
                troublehash = origingeohash
            break

        #update indices for spiral search
        if x == y or (x < 0 and x == -y) or (x > 0 and x == 1-y):
            dx, dy = -dy, dx
        x, y = x+dx, y+dy

        #get next hash in the spiral.
        focalhash = geohash.getxyindneighs(origingeohash, x, y)


        #check if we have already used focalhash in a previous merge 
        if focalhash in mergedareaslookup:
            oldmergedareaslist = mergedareaslookup[focalhash]['mergedareas']
            #if the focalhash was also in a finalized area, then remove that area
            if repr(oldmergedareaslist) in mergedareasexport:
                mergedareasexport.pop(repr(oldmergedareaslist))
            #merge in all those previous hashes and their size
            mergedsize += mergedareaslookup[focalhash]['size']
            mergelist.extend(oldmergedareaslist)
        else:
            #if focalhash has not been used before and is populated then add in those units
            if focalhash in hashcount:
                mergedsize += hashcount[focalhash]
                hashcountcollector.update({focalhash:hashcount[focalhash]})
                hashcount.pop(focalhash)            
            #whether populated or not, include focalhash in the working list
            mergelist.append(focalhash)
        #update the lookup object with current status
        mergelist.sort()
        for ghash in mergelist:
            mergedareaslookup.update({ghash:{'mergedareas':mergelist,
                                             'size':mergedsize}})


    if lowerthanmaxhash:
        mergedareasexport.update({repr(mergelist): mergedsize})
        checkval = sum(mergedareasexport.values()) + sum(hashcount.values())
        if troublehash in mergelist:
            maxhashaggregation = 1000
            troublehash = None


allhashes = list(hashcount.keys()) + [ghash for key in mergedareasexport.keys() for ghash in eval(key)]
exampleoutputfile = dict(hashcount, **mergedareasexport)
print(f'\n')
print(f'all hashes: {len(allhashes)}, unique hashes: {len(set(allhashes))}')
print(f'output areas: {len(exampleoutputfile)}')
print(f'unit count: {checkval}')
print(f'number of too small hashes: {len(aggregate.gettoosmallhashes(hashcount, size))}')
print(f'\ndescriptives on area populations \n{pd.Series(exampleoutputfile).describe()}')
areasizes = [len(eval(key)) for key in mergedareasexport.keys()] + [1]*len(hashcount)
print(f'\ndescriptives on area hash counts \n{pd.Series(areasizes).describe()}')



if checkval != n:
    raise Exception("final count not equal to original count")

fout = "exampleoutputfile.txt"
fo = open(fout, "w")
for k, v in exampleoutputfile.items():
    fo.write(str(k) + ' >>> '+ str(v) + '\n\n')
fo.close()


### PLOT ###
#import numpy as np
#import geohash_polygon as gp
#import geopandas as gpd
#import matplotlib.pyplot as plt
#
#allareas = [[value, gp.geohashes_to_polygon(eval(key))] for key,value in mergedareasexport.items()]
#allareas += [[value, gp.geohashes_to_polygon([key])] for key,value in hashcount.items()]
#allareas = gpd.GeoDataFrame(allareas, columns=['size','geometry'], geometry='geometry')
#allareas['id'] = allareas.index
#allareas['id'] = np.random.permutation(allareas.id.values)
#msa = allareas.plot(column='id', figsize=(100,100), cmap='tab20c', edgecolor='black')
#allareas.apply(lambda x: msa.annotate(text=x['size'], xy=x.geometry.centroid.coords[0], ha='center'), axis=1)
#plt.savefig('msa_bottomup.jpg')
