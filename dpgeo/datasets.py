"""Real public data for demos, downloaded once and cached.

- UFO sightings reported to the National UFO Reporting Center (NUFORC),
  as cleaned for TidyTuesday (2019-06-25). About 80,000 reports with a date,
  shape, description and coordinates. The coordinates are those of the
  reported town, not of the sighting itself, so many reports share a point.
- US county boundaries: the Census Bureau's 2010 cartographic boundary file
  (1:20,000,000), as GeoJSON in plotly's public datasets repository. County
  ids are 5-digit FIPS codes.
"""
import os
import urllib.request

import pandas as pd

from .geometry import load_geojson

UFO_URL = ('https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/'
           'data/2019/2019-06-25/ufo_sightings.csv')
COUNTIES_URL = ('https://raw.githubusercontent.com/plotly/datasets/master/'
                'geojson-counties-fips.json')

# Alaska, Hawaii and Puerto Rico are left out of the contiguous US
NON_CONTIGUOUS = ('02', '15', '72')


def _cached(url, cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, url.rsplit('/', 1)[-1])
    if not os.path.exists(path):
        urllib.request.urlretrieve(url, path)
    return path


def us_counties(cache_dir='data', contiguous=True):
    regions = load_geojson(_cached(COUNTIES_URL, cache_dir), 'id', 'NAME')
    if contiguous:
        regions = [r for r in regions if r.id[:2] not in NON_CONTIGUOUS]
    return regions


def ufo_sightings(cache_dir='data', contiguous=True):
    """One row per US sighting report, with lat and lon columns."""
    df = pd.read_csv(_cached(UFO_URL, cache_dir))
    df = df[df.country == 'us'].rename(columns={'latitude': 'lat', 'longitude': 'lon'})
    if contiguous:
        df = df[(df.lat > 24) & (df.lat < 50) & (df.lon > -125) & (df.lon < -66)]
    df['date'] = pd.to_datetime(df['date_time'], format='%m/%d/%Y %H:%M', errors='coerce')
    cols = ['date', 'city_area', 'state', 'ufo_shape', 'lat', 'lon']
    return df[cols].reset_index(drop=True)
