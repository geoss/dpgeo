import pandas as pd
import random
import geohash

def syntheticLocations(n = 100000, dist = 'gaussian'):
    cities = pd.read_json('geohash_city_mapping.json', orient='index')
    alat, along = geohash.decode(cities.index[random.choice(range(len(cities)))])
    locations = []
    if dist == 'gaussian':
        for i in range(n):
            locations.append([int(alat) + random.gauss(0, .001), int(along) + random.gauss(0, .001),])
    if dist == 'uniform':
        for i in range(n):
            locations.append([int(alat) + random.uniform(0, .001), int(along) + random.uniform(0, .001), ])
    return locations
