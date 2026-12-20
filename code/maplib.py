# maplib.py: helper functions shared by the four scripts of Assignment 3.
# It downloads the course files, reads the map, projects it and draws choropleths.
# It needs only pandas, numpy and matplotlib (no geopandas).

import os
import sqlite3
import struct
import tempfile
import urllib.request

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
MAP_FILE = "geo/world_ne110.gpkg"
REMIT_FILE = "external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
META_FILE = "external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
WDI_FILE = "wdi_multi.csv"
COUNTRIES_FILE = "countries.csv"

# LOCAL_DATA is only used while testing; leave it unset when you run the scripts.
LOCAL = os.environ.get("LOCAL_DATA", "")


def get_file(name):
    """Return a path to a course file. It is downloaded from the course repository
    into a temporary folder (not into the repo), so no local copy is kept."""
    if LOCAL:
        base = os.path.basename(name)
        stem, ext = os.path.splitext(base)
        for cand in (base, stem.replace(".", "_") + ext):
            if os.path.exists(os.path.join(LOCAL, cand)):
                return os.path.join(LOCAL, cand)
    target = os.path.join(tempfile.gettempdir(), os.path.basename(name))
    if not os.path.exists(target):
        urllib.request.urlretrieve(BASE + name, target)
    return target


# ---------- 1. remittances: from the raw World Bank file to a tidy table ----------
def load_remittances():
    """Returns (long table of economies, number of codes that failed to join)."""
    raw = pd.read_csv(get_file(REMIT_FILE), skiprows=4, encoding="utf-8-sig")  # 4 note lines
    raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]                   # empty last column
    meta = pd.read_csv(get_file(META_FILE), encoding="utf-8-sig")
    meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
    joined = raw.merge(meta[["Country Code", "Region", "IncomeGroup"]],
                       on="Country Code", how="left")
    # aggregates have no Region; so does any code the metadata file does not know
    failed = int((~raw["Country Code"].isin(meta["Country Code"])).sum())
    economies = joined[joined["Region"].notna()]
    years = [c for c in economies.columns if c.isdigit()]
    long = economies.melt(id_vars=["Country Name", "Country Code", "Region", "IncomeGroup"],
                          value_vars=years, var_name="year", value_name="remit")
    long["year"] = long["year"].astype(int)
    return long, failed


# ---------- 2. the map: read the GeoPackage with sqlite3 and decode the geometries ----------
def _parse_wkb(wkb):
    """Decode a (Multi)Polygon: returns a list of polygons; a polygon is a list of
    rings; a ring is an (n, 2) array of (lon, lat)."""
    pos = 0

    def u32(e):
        nonlocal pos
        v = struct.unpack(e + "I", wkb[pos:pos + 4])[0]
        pos += 4
        return v

    def ring(e):
        nonlocal pos
        n = u32(e)
        a = np.frombuffer(wkb, dtype=np.dtype(np.float64).newbyteorder(e), count=2 * n, offset=pos)
        pos += 16 * n
        return a.reshape(n, 2).copy()

    def geometry():
        nonlocal pos
        e = "<" if wkb[pos] == 1 else ">"
        pos += 1
        kind = u32(e) % 1000
        if kind == 3:                                   # one polygon
            return [[ring(e) for _ in range(u32(e))]]
        if kind == 6:                                   # several polygons
            out = []
            for _ in range(u32(e)):
                out += geometry()
            return out
        raise ValueError("unexpected geometry type %d" % kind)

    return geometry()


def load_map():
    """Returns a table with one row per map unit (177) and a list of polygons."""
    con = sqlite3.connect(get_file(MAP_FILE))
    rows = con.execute("select fid, ADMIN, ISO_A3, ISO_A3_EH, ADM0_A3, CONTINENT, geom "
                       "from countries order by fid").fetchall()
    attrs, polys = [], []
    for fid, admin, a3, a3eh, adm0, cont, blob in rows:
        b = bytes(blob)                                  # GeoPackage header, then standard WKB
        env_bytes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(b[3] >> 1) & 7]
        polys.append(_parse_wkb(b[8 + env_bytes:]))
        attrs.append((fid, admin, a3, a3eh, adm0, cont))
    table = pd.DataFrame(attrs, columns=["fid", "ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "CONTINENT"])
    return table, polys


# ---------- 3. projections (formulas, so that no projection library is needed) ----------
R_EARTH = 6378137.0


def web_mercator(lon, lat):
    """EPSG:3857"""
    lam, phi = np.radians(lon), np.radians(lat)
    return R_EARTH * lam, R_EARTH * np.log(np.tan(np.pi / 4 + phi / 2))


_A1, _A2, _A3, _A4 = 1.340264, -0.081106, 0.000893, 0.003796   # Equal Earth polynomial
_M = np.sqrt(3) / 2
_E2 = 0.00669437999014                                          # WGS84 eccentricity squared
_E = np.sqrt(_E2)


def _q(s):
    return (1 - _E2) * (s / (1 - _E2 * s * s) - (1 / (2 * _E)) * np.log((1 - _E * s) / (1 + _E * s)))


_QP = _q(1.0)


def equal_earth(lon, lat):
    """EPSG:8857 (Equal Earth on the WGS84 ellipsoid, via the authalic latitude)."""
    lam, phi = np.radians(lon), np.radians(lat)
    sbeta = np.clip(_q(np.sin(phi)) / _QP, -1, 1)
    psi = np.arcsin(_M * sbeta)
    p2 = psi ** 2
    p6 = p2 ** 3
    x = lam * np.cos(psi) / (_M * (_A1 + 3 * _A2 * p2 + p6 * (7 * _A3 + 9 * _A4 * p2)))
    y = psi * (_A1 + _A2 * p2 + p6 * (_A3 + _A4 * p2))
    scale = R_EARTH * np.sqrt(_QP / 2)
    return x * scale, y * scale


def _ring_area(x, y):
    """Signed area of a ring (shoelace formula)."""
    return 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])


def project(polys, proj):
    """Project every ring; the first ring of a polygon is its outside, the rest are holes."""
    out = []
    for poly in polys:
        rings = []
        for k, rg in enumerate(poly):
            x, y = proj(rg[:, 0], rg[:, 1])
            xy = np.column_stack([x, y])
            outer = (k == 0)
            if (_ring_area(x, y) > 0) != outer:          # outside counter-clockwise, holes clockwise
                xy = xy[::-1]
            rings.append(xy)
        out.append(rings)
    return out


def project_units(all_polys, proj):
    """Project the polygons of every map unit (a list with one entry per unit)."""
    return [project(p, proj) for p in all_polys]


def unit_area(projected_polys):
    """Area of one map unit in projected square metres (outsides minus holes)."""
    total = 0.0
    for rings in projected_polys:
        for k, xy in enumerate(rings):
            a = abs(_ring_area(xy[:, 0], xy[:, 1]))
            total += a if k == 0 else -a
    return total


# ---------- 4. drawing ----------
NODATA = "#c8c8c8"


def classify(values, bins):
    """Class number (0, 1, ...) of each value; NaN stays NaN."""
    v = np.asarray(values, dtype=float)
    cls = np.digitize(v, bins[1:-1], right=False).astype(float)
    cls[np.isnan(v)] = np.nan
    return cls


def draw_choropleth(ax, projected, classes, colors, edge="white"):
    """One PathPatch per map unit, coloured by class; NaN class = grey 'no data'."""
    for rings_by_poly, c in zip(projected, classes):
        verts, codes = [], []
        for rings in rings_by_poly:
            for xy in rings:
                verts.append(xy)
                codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        path = Path(np.vstack(verts), codes)
        color = NODATA if np.isnan(c) else colors[int(c)]
        ax.add_patch(PathPatch(path, facecolor=color, edgecolor=edge, linewidth=0.25))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")


def class_labels(bins, last_open=True, fmt="{:g}"):
    labs = []
    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        if i == len(bins) - 2 and last_open:
            labs.append(fmt.format(lo) + "+")
        elif i == 0 and np.isneginf(lo):
            labs.append("below " + fmt.format(hi))
        else:
            labs.append(fmt.format(lo) + " to " + fmt.format(hi))
    return labs


def legend_handles(colors, labels, nodata_label="No data (gray)"):
    h = [Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(colors, labels)]
    h.append(Patch(facecolor=NODATA, edgecolor="none", label=nodata_label))
    return h
