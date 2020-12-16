import geohash
import aggregate
import make_fake_data as mf
import pandas as pd

#import random
#random.seed(1111)


n = 100000
locations = mf.syntheticLocations(n, dist='mixed', scale=0.01)
locations = pd.DataFrame(locations, columns=['lat','lon'])

size = 100
startprecision = 3
stopprecision = 8
currentprecision = startprecision

locations['hash'+str(stopprecision)] = locations.apply(lambda x: geohash.encode(x.lat, x.lon, precision=stopprecision), axis=1)
for p in range(stopprecision, startprecision, -1):
    locations['hash'+str(p-1)] = locations['hash'+str(p)].str[:-1]
if locations.groupby(['hash'+str(startprecision)]).size().min() < size:
    raise Exception(f"at least one geohash below minimum size ({locations.groupby(['hash'+str(startprecision)]).size().min()})")




hashexport = {}
for p in range(startprecision, stopprecision):
    print(f'Starting precision {p}. Units remaining: {locations.shape[0]}.')
    
    #find current level hashes that need to go straight to the finalize list
    countscurrent = locations.groupby('hash'+str(p)).size()
    movetoexport = countscurrent.loc[countscurrent<(size*2)]  # current level hashes that cannot be split
    hashexport.update({repr([ghash]):size for ghash, size in movetoexport.items()}) # add to final list
    locations = locations.loc[~locations['hash'+str(p)].isin(movetoexport.index)] # remove from source list
    
    #find next level hashes that are too small to be their own area
    countsnext = locations.groupby('hash'+str(p+1)).size()
    toosmallhashes = countsnext.loc[countsnext<size] # next level hashes that must be merged
    toosmallhashes = toosmallhashes.sort_values() # work from the smallest to larges hashes

    # could also consider building from the corner(s). they always end in b, z, p or 0.
    # starting from the smallest might leave orphans in the corners that can
    # only be picked by grouping all 32 geohashes into one area. 
    # however, starting from the corners might not pickup the too small hashes soon enough 
    # resulting in all 32 still being grouped into one area
    
    #build hash group around each too small hash using hashes from within its encompassing hash
    #let large hashes sift through to the next round
    mergedareaslookup = {}
    for originhash, mergedsize in toosmallhashes.items():

        #ignore a hash that has already been included in a previous merge
        if originhash in mergedareaslookup:
            continue
        mergelist = [originhash]
        higherhash = originhash[:-1]  #higher level encompassing hash

        #x,y, and dx are for the spiral shaped search from the origin
        x = y = 0
        dx = 0
        dy = -1

        while mergedsize < size:
            #update indices for spiral search
            if x == y or (x < 0 and x == -y) or (x > 0 and x == 1-y):
                dx, dy = -dy, dx
            x, y = x+dx, y+dy
            #get next hash in the spiral
            focalhash = geohash.getxyindneighs(originhash, x, y)
            
            #ignore hashes outside the higher level hash
            if focalhash[:-1] != higherhash:
                continue
            #check if we have already used focalhash in a previous merge 
            if focalhash in mergedareaslookup:
                oldmergedareaslist = mergedareaslookup[focalhash]['mergedareas']
                #if the focalhash was also in a finalized area, then remove that area
                if repr(oldmergedareaslist) in hashexport:
                    hashexport.pop(repr(oldmergedareaslist))
                #merge in all those previous hashes and their size
                mergedsize += mergedareaslookup[focalhash]['size']
                mergelist.extend(oldmergedareaslist)
            else:
                #if focalhash has not been used before and is populated then add in those units
                if focalhash in countsnext.index:
                    mergedsize += countsnext.loc[focalhash]
                #whether populated or not, include focalhash in the working list
                mergelist.append(focalhash)
            #update the lookup object with current status
            mergelist.sort()
            for ghash in mergelist:
                mergedareaslookup.update({ghash:{'mergedareas':mergelist,
                                                 'size':mergedsize}})

        #add area to finalized list and remove from source list
        hashexport.update({repr(mergelist):mergedsize})
        locations = locations.loc[~locations['hash'+str(p+1)].isin(mergelist)]


#if area has all 32 geohashes then collapse to higher level geohash
areahashes = [[eval(key),value] for key,value in hashexport.items()]
for hashes,areasize in areahashes:
    if len(hashes) == 32:
        hashexport.pop(repr(hashes))
        hashexport.update({repr([hashes[0][:-1]]):areasize})




allhashes = [ghash for key in hashexport.keys() for ghash in eval(key)]
print('\n')
print(f'units remaining: {locations.shape[0]}. unit count: {sum(hashexport.values())}')
print(f'all hashes: {len(allhashes)}, unique hashes: {len(set(allhashes))}')
print(f'output areas: {len(hashexport)}')
singleareas = [eval(key)[0] for key in hashexport.keys() if len(eval(key))==1]
print(f'number of single hash areas: {len(singleareas)}')
print(f'number of too small areas: {len(aggregate.gettoosmallhashes(hashexport, size))}')
print(f'\ndescriptives on area sizes \n{pd.Series(hashexport).describe()}')
alllens = [len(ghash) for ghash in allhashes]
print(f'\ncount of geohashes by length \n{pd.Series(alllens).value_counts()}')

### PLOT ###
#import numpy as np
#import geohash_polygon as gp
#import geopandas as gpd
#import matplotlib.pyplot as plt
#
#allareas = [[value, gp.geohashes_to_polygon(eval(key))] for key,value in hashexport.items()]
#allareas = gpd.GeoDataFrame(allareas, columns=['size','geometry'], geometry='geometry')
#allareas['id'] = allareas.index
#allareas['id'] = np.random.permutation(allareas.id.values)
#msa = allareas.plot(column='id', figsize=(100,100), cmap='tab20c', edgecolor='black')
#allareas.apply(lambda x: msa.annotate(text=x['size'], xy=x.geometry.centroid.coords[0], ha='center'), axis=1)
#plt.savefig('msa_topdown.jpg')
