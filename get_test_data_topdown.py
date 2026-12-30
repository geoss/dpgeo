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

# the aggregation itself now lives in topdown.py so it can be tested
from topdown import topdown_aggregate
hashexport = topdown_aggregate(locations, size, startprecision, stopprecision)
locations = locations.iloc[0:0]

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
