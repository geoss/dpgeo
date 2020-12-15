import pandas as pd
import random
import geohash

def syntheticLocations(n = 100000, dist = 'gaussian', scale = 0.001):
    cities = pd.read_json('geohash_city_mapping.json', orient='index')
    alat, along = geohash.decode(cities.index[random.choice(range(len(cities)))])
    locations = []
    if dist == 'gaussian':
        for i in range(n):
            locations.append([int(alat) + random.gauss(0, scale), int(along) + random.gauss(0, scale),])
    if dist == 'uniform':
        for i in range(n):
            locations.append([int(alat) + random.uniform(0, scale), int(along) + random.uniform(0, scale), ])
    if dist == 'mixed':
        for i in range(n):
            locations.append([int(alat) + random.gauss(0, scale), int(along) + random.uniform(0, scale), ])
    return locations
