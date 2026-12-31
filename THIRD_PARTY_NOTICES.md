# Third-party code and data

## Code

**geohash_polygon.py** is adapted from
[polygon-geohasher](https://github.com/Bonsanto/polygon-geohasher), used under
the MIT License:

```
MIT License

Copyright (c) 2017 Alberto Bonsanto

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

**geohash.py** was rewritten for this project in December 2026 from the
public description of the geohash algorithm. Earlier versions in this
repository's history were adapted from
[vinsci/geohash](https://github.com/vinsci/geohash), which is licensed under
the GNU Affero General Public License, version 3 or later. Those earlier
versions remain under that license; the current file does not contain that
code.

## Libraries

The `dpgeo` package depends on [numpy](https://numpy.org) and
[pandas](https://pandas.pydata.org) (BSD licenses) and
[OpenDP](https://opendp.org) (MIT License). They are installed separately
and are not included in this repository.

## Data

The demo notebook downloads data at run time; none of it is stored in this
repository.

- **UFO sightings**: reports to the National UFO Reporting Center
  ([nuforc.org](https://nuforc.org)), as cleaned for
  [TidyTuesday, 2019-06-25](https://github.com/rfordatascience/tidytuesday/tree/master/data/2019/2019-06-25).
- **US county boundaries**: the US Census Bureau's 2010 cartographic boundary
  file, a public-domain US government work, as GeoJSON in
  [plotly/datasets](https://github.com/plotly/datasets).
