"""Static SVG figures with no plotting library.

Colors come from a validated reference palette: a one-hue blue ramp for
magnitude (maps) and fixed categorical slots for series (blue, then orange).
"""
import math

import numpy as np

from . import geohash as gh

TEXT = '#191919'
TEXT2 = '#666666'
GRID = '#e5e5e5'
BORDER = '#333333'
SURFACE = '#ffffff'
SERIES = ['#257de0', '#f47230', '#00b894']
RAMP = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']
EMPTY = '#f2f2f2'
FONT = "font-family='Helvetica, Arial, sans-serif'"
_FIGURE_COUNT = 0


def _esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _text(x, y, s, size=12, color=TEXT, anchor='start', weight='normal'):
    return (f"<text x='{x:.1f}' y='{y:.1f}' {FONT} font-size='{size}' fill='{color}' "
            f"text-anchor='{anchor}' font-weight='{weight}'>{_esc(s)}</text>")


def cell_area_km2(h):
    s, n, w, e = gh.bbox(h)
    k = math.cos(math.radians((s + n) / 2))
    return (n - s) * 110.57 * (e - w) * 111.32 * k


class _Proj:
    def __init__(self, bounds, width):
        self.s, self.n, self.w, self.e = bounds
        self.k = math.cos(math.radians((self.s + self.n) / 2))
        self.scale = width / ((self.e - self.w) * self.k)
        self.width = width
        self.height = (self.n - self.s) * self.scale

    def xy(self, lon, lat):
        return (lon - self.w) * self.k * self.scale, (self.n - lat) * self.scale


def _bins(values):
    """Log-spaced class breaks for densities."""
    v = np.asarray([x for x in values if x > 0])
    lo, hi = np.log10(np.percentile(v, 2)), np.log10(np.percentile(v, 98))
    return 10 ** np.linspace(lo, hi, len(RAMP) + 1)[1:-1]


def _color(value, breaks):
    if value <= 0:
        return EMPTY
    return RAMP[int(np.searchsorted(breaks, value))]


def density_maps(panels, regions, path=None, width=380, title=None, note=None,
                 per_area_km2=1.0, legend_label='Events per square km', border_width=1.0):
    """Side-by-side choropleths of events per square km.

    :param panels: list of (panel title, areas DataFrame, counts array)
    :param path: file to write; the SVG text is returned either way
    :param per_area_km2: densities are per this many square km (for example
        1000 for sparse data)
    """
    bounds = (min(r.south for r in regions), max(r.north for r in regions),
              min(r.west for r in regions), max(r.east for r in regions))
    pr = _Proj(bounds, width)
    gap, top, left = 24, 56 if title else 28, 10
    legend_h = 64
    W = left * 2 + len(panels) * width + (len(panels) - 1) * gap
    H = top + pr.height + legend_h + (18 if note else 0)

    all_dens = []
    for _, areas, counts in panels:
        for cells, c in zip(areas['cells'], counts):
            a = sum(cell_area_km2(h) for h in cells)
            all_dens.append(per_area_km2 * c / a if a else 0)
    breaks = _bins(all_dens)

    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{W:.0f}' height='{H:.0f}' "
           f"viewBox='0 0 {W:.0f} {H:.0f}'>",
           f"<rect width='100%' height='100%' fill='{SURFACE}'/>", "<defs>"]
    # ids must be unique per figure: a notebook page can hold several maps
    global _FIGURE_COUNT
    _FIGURE_COUNT += 1
    cid = f"m{_FIGURE_COUNT}-"
    for r in regions:
        polys = ''.join("<polygon points='" + ' '.join(f"{x:.1f},{y:.1f}" for x, y in
                        (pr.xy(*v) for v in ring)) + "'/>" for ring in r.rings)
        out.append(f"<clipPath id='{cid}{r.id}'>{polys}</clipPath>")
    out.append("</defs>")
    if title:
        out.append(_text(left, 24, title, 15, weight='bold'))
    for p, (ptitle, areas, counts) in enumerate(panels):
        ox = left + p * (width + gap)
        out.append(_text(ox, top - 10, ptitle, 13, TEXT, weight='bold'))
        out.append(f"<g transform='translate({ox:.1f},{top})'>")
        for rid in areas['region'].unique():
            out.append(f"<g clip-path='url(#{cid}{rid})'>")
            sub = areas['region'] == rid
            for cells, c in zip(areas.loc[sub, 'cells'], np.asarray(counts)[sub.values]):
                a = sum(cell_area_km2(h) for h in cells)
                col = _color(per_area_km2 * c / a if a else 0, breaks)
                for h in cells:
                    s, n, w, e = gh.bbox(h)
                    x0, y0 = pr.xy(w, n)
                    x1, y1 = pr.xy(e, s)
                    out.append(f"<rect x='{x0:.2f}' y='{y0:.2f}' width='{x1 - x0 + 0.3:.2f}' "
                               f"height='{y1 - y0 + 0.3:.2f}' fill='{col}'/>")
            out.append("</g>")
        for r in regions:
            for ring in r.rings:
                pts = ' '.join(f"{x:.1f},{y:.1f}" for x, y in (pr.xy(*v) for v in ring))
                out.append(f"<polygon points='{pts}' fill='none' stroke='{BORDER}' "
                           f"stroke-width='{border_width}'/>")
        out.append("</g>")

    # legend
    ly = top + pr.height + 18
    out.append(_text(left, ly, legend_label, 12, TEXT2))
    sw = 44
    swatches = [EMPTY] + RAMP
    for i, col in enumerate(swatches):
        x = left + i * (sw + 2)
        out.append(f"<rect x='{x}' y='{ly + 8}' width='{sw}' height='12' fill='{col}'/>")
    # "0" sits under the empty swatch; each break sits on the edge between
    # the two ramp swatches it separates
    out.append(_text(left + sw / 2, ly + 34, '0', 10, TEXT2, anchor='middle'))
    for j, b in enumerate(breaks):
        x = left + (j + 2) * (sw + 2) - 1
        lab = f"{b:,.0f}" if b >= 10 else f"{b:.2g}"
        out.append(_text(x, ly + 34, lab, 10, TEXT2, anchor='middle'))
    if note:
        out.append(_text(left, H - 8, note, 11, TEXT2))
    out.append("</svg>")
    svg = '\n'.join(out)
    if path:
        with open(path, 'w') as f:
            f.write(svg)
    return svg


def line_panels(panels, path=None, width=330, height=230, title=None, note=None):
    """Small multiples of lines on a log-x axis, one y-scale per panel.

    :param panels: list of dict(title, ylabel, x, series=[(name, y values)],
        yfmt) - every panel shares the x values and series names
    """
    left, right, top, bottom, gap = 58, 74, 64 if title else 40, 46, 30
    W = len(panels) * (width + left + right) + (len(panels) - 1) * gap - (len(panels) - 1) * 0
    H = top + height + bottom + (18 if note else 0)
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' "
           f"viewBox='0 0 {W} {H}'>", f"<rect width='100%' height='100%' fill='{SURFACE}'/>"]
    if title:
        out.append(_text(12, 24, title, 15, weight='bold'))
    names = [s[0] for s in panels[0]['series']]
    if len(names) > 1:  # legend, one row above the panels
        lx = 12
        for i, nm in enumerate(names):
            out.append(f"<line x1='{lx}' y1='{top - 30}' x2='{lx + 18}' y2='{top - 30}' "
                       f"stroke='{SERIES[i]}' stroke-width='2'/>")
            out.append(_text(lx + 24, top - 26, nm, 11, TEXT2))
            lx += 24 + 7 * len(nm) + 22
    for p, panel in enumerate(panels):
        ox = p * (width + left + right + gap) + left
        x = np.asarray(panel['x'], float)
        lx = np.log10(x)
        ys = np.concatenate([np.asarray(s[1], float) for s in panel['series']])
        ymax = float(ys.max()) * 1.1
        ticks = _nice_ticks(ymax)
        ymax = ticks[-1]

        def X(v):
            return ox + (np.log10(v) - lx.min()) / (lx.max() - lx.min()) * width

        def Y(v):
            return top + height - v / ymax * height
        out.append(_text(ox, top - 8, panel['title'], 12, TEXT, weight='bold'))
        for t in ticks:
            out.append(f"<line x1='{ox}' y1='{Y(t):.1f}' x2='{ox + width}' y2='{Y(t):.1f}' "
                       f"stroke='{GRID}' stroke-width='1'/>")
            out.append(_text(ox - 6, Y(t) + 4, panel['yfmt'](t), 10, TEXT2, anchor='end'))
        for v in x:
            out.append(_text(X(v), top + height + 16, f"{v:g}", 10, TEXT2, anchor='middle'))
        out.append(_text(ox + width / 2, top + height + 34, 'Privacy budget (epsilon, log scale)',
                         11, TEXT2, anchor='middle'))
        out.append(_text(ox - 44, top + height / 2, panel['ylabel'], 11, TEXT2, anchor='middle')
                   .replace('<text', f"<text transform='rotate(-90 {ox - 44} {top + height / 2})'"))
        for i, (nm, yv) in enumerate(panel['series']):
            pts = ' '.join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(x, yv))
            out.append(f"<polyline points='{pts}' fill='none' stroke='{SERIES[i]}' "
                       f"stroke-width='2' stroke-linejoin='round'/>")
            for a, b in zip(x, yv):
                out.append(f"<circle cx='{X(a):.1f}' cy='{Y(b):.1f}' r='4' fill='{SERIES[i]}' "
                           f"stroke='{SURFACE}' stroke-width='2'/>")
    if note:
        out.append(_text(12, H - 8, note, 11, TEXT2))
    out.append("</svg>")
    svg = '\n'.join(out)
    if path:
        with open(path, 'w') as f:
            f.write(svg)
    return svg


def _nice_ticks(ymax, n=5):
    raw = ymax / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw))
    return [i * step for i in range(int(math.ceil(ymax / step)) + 1)]


class SVGFigure:
    """Shows an SVG in Jupyter. Pass SVG text, or a path to an .svg file."""

    def __init__(self, svg_or_path):
        if svg_or_path.lstrip().startswith('<svg'):
            self.svg = svg_or_path
        else:
            with open(svg_or_path) as f:
                self.svg = f.read()

    def _repr_svg_(self):
        return self.svg
