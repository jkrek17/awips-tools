"""High Seas Forecast first-guess text from wind, seas, and MSLP grids (numpy/scipy only)."""
from __future__ import annotations

import math, re
from dataclasses import dataclass, field
import numpy as np
from scipy import ndimage
from scipy.optimize import linear_sum_assignment

R_NM = 3440.065
DIR8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
STD_RANGES = [(20, 30), (25, 35), (25, 40), (30, 40), (30, 45), (35, 45), (35, 50), (40, 50), (40, 55),
              (45, 55), (45, 60), (50, 60), (50, 65), (55, 70), (60, 75), (65, 80), (70, 85)]
LO_FOR_HI = {25: 15, 30: 20, 35: 25, 40: 25, 45: 30, 50: 35, 55: 40, 60: 45, 65: 50, 70: 55, 75: 60, 80: 65, 85: 70}
CENTER_NAMES = ["MAIN CENTER", "SECOND CENTER", "THIRD CENTER", "FOURTH CENTER"]
WARN = {64: "HURRICANE FORCE WIND WARNING", 48: "STORM WARNING", 34: "GALE WARNING", 0: ""}
_CONN8 = np.ones((3, 3))


@dataclass
class Rules:
    outer_kt: float = 25.0
    levels: tuple = (34, 48, 64)
    seas_min: float = 4.0
    min_cells: int = 20
    draw_offset: dict = field(default_factory=lambda: {34: 4.0, 48: 9.0, 64: 4.0})
    core_min_cells: int = 1
    extra_weight: float = 0.6
    box_margin: float = 0.10
    split_margin: float = 0.14
    split_min_cells: int = 160
    syn_min_cells: int = 60
    attach_nm: float = 900.0
    name_nm: float = 450.0
    hi_from: str = "max"
    hi_add: float = 0.0
    hi_pct: float = 99.0
    hi_round: str = "up"
    complex_nm: float = 600.0
    share_nm: float = 300.0
    area_buffer_deg: float = 3.0
    own_in_nm: float = 450.0
    own_out_nm: float = 650.0
    land_low_nm: float = 600.0
    land_low_max_mb: float = 980.0
    depth_nm_per_mb: float = 6.0
    seas_peak_ratio: float = 2.0
    absorb_share: float = 0.25
    absorb_cells: int = 200
    warn_tiers_only: bool = True
    storm_cap: int = 55
    drop_between_only: bool = True
    between_steps: bool = True
    max_handoff_kt: float = 60.0


@dataclass
class Tier:
    level: int
    phrase: dict
    wind: tuple
    seas: tuple | None
    mask: np.ndarray = field(repr=False)
    seas_at: tuple | None = None


def lon_txt(x):
    x = round(x) % 360
    return "180W" if x == 180 else ("%dE" % x if x < 180 else "%dW" % (360 - x))
def lat_txt(y): return "%dN" % round(y)
def ll_txt(y, x): return lat_txt(y) + lon_txt(x)


def _geo(la1, lo1, la2, lo2):
    """Great-circle (distance nm, initial bearing deg); scalars or numpy arrays."""
    p1, p2, dl = np.radians(la1), np.radians(la2), np.radians(lo2 - lo1)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    d = 2 * R_NM * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    b = (np.degrees(np.arctan2(np.sin(dl) * np.cos(p2),
                               np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl))) + 360.0) % 360.0
    return d, b


def grid_dist(la1, lo1, la2, lo2): return float(_geo(la1, lo1, la2, lo2)[0])
def bearing(la1, lo1, la2, lo2): return float(_geo(la1, lo1, la2, lo2)[1])


class Grid:
    def __init__(self, lats, lons):
        self.lats, self.lons = np.asarray(lats, float), np.asarray(lons, float)
        self.LON, self.LAT = np.meshgrid(self.lons, self.lats)
        self.dlat, self.dlon = abs(float(self.lats[1] - self.lats[0])), abs(float(self.lons[1] - self.lons[0]))
        self.area_w = np.broadcast_to(np.cos(np.radians(self.lats))[:, None], self.LAT.shape).copy()

    def dist_bearing(self, lat, lon): return _geo(lat, lon, self.LAT, self.LON)
    def lat_idx(self, lat): return np.rint((self.lats[0] - lat) / self.dlat).astype(int)
    def lon_idx(self, lon): return np.rint((lon - self.lons[0]) / self.dlon).astype(int)
    def cell(self, lat, lon):
        return (min(max(int(round((self.lats[0] - lat) / self.dlat)), 0), len(self.lats) - 1),
                min(max(int(round((lon - self.lons[0]) / self.dlon)), 0), len(self.lons) - 1))


def ocean_mask(hs):
    wet = np.isfinite(hs)
    lab, n = ndimage.label(wet)
    return wet if not n else (lab == (np.argmax(ndimage.sum(wet, lab, range(1, n + 1))) + 1))


def area_side(sea, ocean, grid, inside_nm=30.0, land_nm=None):
    if not sea.any():
        return lambda lat, lon: None
    k = math.cos(math.radians(float(np.mean(grid.lats))))
    dist, (iy, ix) = ndimage.distance_transform_edt(~sea, sampling=(grid.dlat, grid.dlon * k), return_indices=True)
    rows, cols = np.nonzero(sea.any(1))[0], np.nonzero(sea.any(0))[0]

    def side(lat, lon):
        y, x = grid.cell(lat, lon)
        if sea[y, x] or dist[y, x] * 60.0 <= inside_nm: return None
        if not ocean[y, x] and (land_nm is None or float(grid.dist_bearing(lat, lon)[0][sea].min()) <= land_nm): return None
        row = np.nonzero(sea[y])[0]
        if row.size:
            if row.min() > x: return "W"
            if row.max() < x: return "E"
        elif (ns := "N" if y < rows.min() else "S" if y > rows.max() else ""):
            return ns + ("W" if x < cols.min() else "E" if x > cols.max() else "")
        return DIR8[int((bearing(grid.lats[iy[y, x]], grid.lons[ix[y, x]], lat, lon) + 22.5) // 45) % 8]
    return side


# ---------------------------------------------------------------- shape scoring & fitting
def score(cand, region, sea, w, weights=None):
    """Area-weighted Tversky/CSI score tp / (r + w * fp) in [0, 1], plus (catch, extra)."""
    c = cand & sea
    if not c.any() or not region.any(): return -1.0, 0.0, 1.0
    n, r, tp = (float(c.sum()), float(region.sum()), float((c & region).sum())) if weights is None else \
               (float(weights[c].sum()), float(weights[region].sum()), float(weights[c & region].sum()))
    if n <= 0.0 or r <= 0.0: return -1.0, 0.0, 1.0
    fp = n - tp
    return tp / (r + w * fp), tp / r, fp / n


def _sat(arr): return np.pad(arr, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
def _edges(lo, hi, cap=14):
    if hi <= lo: return np.array([int(lo)], int)
    return np.arange(lo, hi + 1, dtype=int) if hi - lo + 1 <= cap else np.unique(np.rint(np.linspace(lo, hi, cap)).astype(int))
def _clamp_span(lo, hi, vals):
    a, b = max(lo, math.floor(vals.min())), min(hi, math.ceil(vals.max()))
    return (a, b) if a < b else ((b - 1, b) if b - 1 >= lo else ((a, a + 1) if a + 1 <= hi else (lo, hi)))


def best_box(region, sea, grid, rules):
    """Best whole-degree lat/lon box, cos(lat)-weighted and tightened against land/boundaries."""
    ys, xs = np.nonzero(region)
    la, lo = grid.lats[ys], grid.lons[xs]
    s0, n0 = math.floor(la.min()), max(math.ceil(la.max()), math.floor(la.min()) + 1)
    w0, e0 = math.floor(lo.min()), max(math.ceil(lo.max()), math.floor(lo.min()) + 1)
    S, N = _edges(s0, int(math.floor(np.percentile(la, 30)))), _edges(min(int(math.ceil(np.percentile(la, 70))), n0), n0)
    W, E = _edges(w0, int(math.floor(np.percentile(lo, 30)))), _edges(min(int(math.ceil(np.percentile(lo, 70))), e0), e0)
    ny, nx, aw = region.shape[0], region.shape[1], grid.area_w
    R, Sm, total = _sat(np.where(region, aw, 0.0)), _sat(np.where(sea, aw, 0.0)), float(aw[region].sum())

    def pick(Sv, Nv, Wv, Ev):
        r0, r1 = np.clip(grid.lat_idx(Nv), 0, ny - 1), np.clip(grid.lat_idx(Sv), 0, ny - 1) + 1
        c0, c1 = np.clip(grid.lon_idx(Wv), 0, nx - 1), np.clip(grid.lon_idx(Ev), 0, nx - 1) + 1
        b = lambda T: (T[r1[:, None], c1[None, :]][:, None, None, :] - T[r0[:, None], c1[None, :]][None, :, None, :]
                       - T[r1[:, None], c0[None, :]][:, None, :, None] + T[r0[:, None], c0[None, :]][None, :, :, None])
        rin, sin = b(R), b(Sm)
        ok = ((Nv[None, :, None, None] > Sv[:, None, None, None]) & (Ev[None, None, None, :] > Wv[None, None, :, None])
              & (r1[:, None, None, None] > r0[None, :, None, None]) & (c1[None, None, None, :] > c0[None, None, :, None]) & (sin > 0.0))
        geom = (Nv[None, :, None, None] - Sv[:, None, None, None]) * (Ev[None, None, None, :] - Wv[None, None, :, None])
        sc = np.where(ok, rin / (total + rules.extra_weight * np.maximum(sin - rin, 0.0)) - 1e-9 * geom, -2.0)
        i, j, k, l = np.unravel_index(int(np.argmax(sc)), sc.shape)
        return int(Sv[i]), int(Nv[j]), int(Wv[k]), int(Ev[l])

    s, n, w, e = pick(S, N, W, E)
    s, n, w, e = pick(np.arange(max(s0, s - 2), min(n - 1, s + 2) + 1), np.arange(max(s + 1, n - 2), min(n0, n + 2) + 1),
                      np.arange(max(w0, w - 2), min(e - 1, w + 2) + 1), np.arange(max(w + 1, e - 2), min(e0, e + 2) + 1))
    mask = np.zeros_like(region)
    mask[max(int(grid.lat_idx(n)), 0):min(int(grid.lat_idx(s)), ny - 1) + 1,
         max(int(grid.lon_idx(w)), 0):min(int(grid.lon_idx(e)), nx - 1) + 1] = True
    m = mask & sea
    if m.any():
        my, mx = np.nonzero(m)
        s, n = _clamp_span(s, n, grid.lats[my])
        w, e = _clamp_span(w, e, grid.lons[mx])
    sc, catch, extra = score(m, region, sea, rules.extra_weight, aw)
    return dict(kind="box", text="FROM %s TO %s BETWEEN %s AND %s" % (lat_txt(s), lat_txt(n), lon_txt(e), lon_txt(w)),
                score=sc, catch=catch, extra=extra, mask=m)


def _ang_mask(b, center, half): return np.abs((b - center + 540.0) % 360.0 - 180.0) <= half + 1e-6


def _group_text(radius, dirs, semi):
    names = [DIR8[i] for i in dirs]
    word = ("SEMICIRCLE" if semi else "QUADRANT") + ("S" if len(names) > 1 else "")
    if len(names) == 1: return "%d NM %s %s" % (radius, names[0], word), word
    return "%d NM %s AND %s %s" % (radius, "...".join(names[:-1]) if len(names) > 2 else names[0], names[-1], word), word


def best_radial(region, sea, grid, low, rules, room=None):
    room = sea if room is None else room | sea
    d, b = grid.dist_bearing(low[0], low[1])
    if float(d[region].min()) > rules.attach_nm: return None
    q = [_ang_mask(b, c * 45, 45) for c in range(8)]
    shapes = ([([c], False, q[c]) for c in range(8)] + [([c], True, _ang_mask(b, c * 45, 90)) for c in range(8)]
              + [([c, (c + 1) % 8], False, q[c] | q[(c + 1) % 8]) for c in range(8)]
              + [([c, (c + 2) % 8, (c + 4) % 8], False, q[c] | q[(c + 2) % 8] | q[(c + 4) % 8]) for c in range(8)]
              + [([], None, np.ones_like(region))])
    aw = grid.area_w
    cands = sorted(((*score(ang & (d <= r), region, room, rules.extra_weight, aw), int(r), dirs, semi, ang & (d <= r))
                    for dirs, semi, ang in shapes for r in range(60, 1501, 60)), key=lambda t: -t[0])
    best, two = cands[0], None
    for c2 in cands[:300]:
        if c2[5] is None or best[5] is None or set(c2[4]) & set(best[4]): continue
        m = best[6] | c2[6]
        sc, catch, extra = score(m, region, room, rules.extra_weight, aw)
        if two is None or sc > two[0]: two = (sc, catch, extra, m, c2)
    if two and two[0] > best[0] + 0.03:
        c2 = two[4]
        g1, w1 = _group_text(best[3], best[4], best[5])
        g2, w2 = _group_text(c2[3], c2[4], c2[5])
        base = w1.rstrip("S")
        if base == w2.rstrip("S") and best[3] == c2[3] and len(best[4]) == 1 and len(c2[4]) == 1:
            text = "WITHIN %d NM %s AND %s %sS" % (best[3], DIR8[best[4][0]], DIR8[c2[4][0]], base)
        elif base == w2.rstrip("S"):
            text = "WITHIN %s AND %s %sS" % (g1.rsplit(" ", 1)[0], g2.rsplit(" ", 1)[0], base)
        else:
            text = "WITHIN %s AND %s" % (g1, g2)
        return dict(kind="radial2", text=text, score=two[0], catch=two[1], extra=two[2], mask=two[3] & sea)
    sc, catch, extra, r, dirs, semi, m = best
    text = ("WITHIN %d NM OF CENTER" % r) if semi is None else ("WITHIN " + _group_text(r, dirs, semi)[0])
    return dict(kind="radial", text=text, score=sc, catch=catch, extra=extra, mask=m & sea)


def best_line(region, sea, grid, rules):
    ys, xs = np.nonzero(region)
    if ys.size < 6: return None
    la, lo = grid.lats[ys], grid.lons[xs]
    k = math.cos(math.radians(float(la.mean())))
    X = np.c_[(lo - lo.mean()) * k, la - la.mean()]
    _, s, vt = np.linalg.svd(X, full_matrices=False)
    if s[0] < 1.8 * s[1]: return None
    t = X @ vt[0]
    span, pts = t.max() - t.min(), []
    for q in (2, 50, 98):
        sel = np.abs(t - np.percentile(t, q)) <= span * 0.08
        if not sel.any(): sel = np.argsort(np.abs(t - np.percentile(t, q)))[:5]
        pts.append((round(float(la[sel].mean())), round(float(lo[sel].mean()))))
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    if len(pts) == 3:
        (a0, b0), (a1, b1), (a2, b2) = pts
        dx, dy = (b2 - b0) * k, a2 - a0
        if (norm := math.hypot(dx, dy)) > 0 and abs(dy * (b1 - b0) * k - dx * (a1 - a0)) / norm < 0.75:
            pts = [pts[0], pts[2]]
    if len(pts) < 2: return None
    on = np.zeros(region.shape, bool)
    for (a0, b0), (a1, b1) in zip(pts[:-1], pts[1:]):
        f = np.linspace(0.0, 1.0, max(30, int(math.hypot(a1 - a0, b1 - b0) / min(grid.dlat, grid.dlon)) * 2))
        iy, ix = grid.lat_idx(a0 + (a1 - a0) * f), grid.lon_idx(b0 + (b1 - b0) * f)
        ok = (iy >= 0) & (iy < on.shape[0]) & (ix >= 0) & (ix < on.shape[1])
        on[iy[ok], ix[ok]] = True
    if not on.any(): return None
    _, (iy, ix) = ndimage.distance_transform_edt(~on, sampling=(grid.dlat, grid.dlon * k), return_indices=True)
    dmin = _geo(grid.LAT, grid.LON, grid.lats[iy], grid.lons[ix])[0]
    sc, catch, extra, r, m = max(((*score(dmin <= r, region, sea, rules.extra_weight, grid.area_w), r, dmin <= r)
                                  for r in range(60, 601, 60)), key=lambda t: t[0])
    return dict(kind="line", text="WITHIN %d NM OF A LINE FROM %s" % (r, " TO ".join(ll_txt(a, b) for a, b in pts)),
                score=sc, catch=catch, extra=extra, mask=m & sea)


def describe(region, sea, grid, lows, rules, room=None):
    box_c, others = best_box(region, sea, grid, rules), []
    for i, low in enumerate(lows):
        if (r := best_radial(region, sea, grid, low, rules, room)):
            if len(lows) > 1: r["text"] += " OF " + CENTER_NAMES[min(i, 3)]
            r["low"] = low
            others.append(r)
    if (ln := best_line(region, sea, grid, rules)): others.append(ln)
    best = box_c
    for o in others:
        if o["score"] > best["score"] + (rules.box_margin if best is box_c else 0.0): best = o
    best["box"] = box_c
    return best


def _join_parts(parts, region, sea, aw, w):
    m = np.zeros_like(region)
    for p in parts: m |= p["mask"]
    sc, catch, extra = score(m, region, sea, w, aw)
    return dict(kind="+".join(p["kind"] for p in parts), text="...AND ".join(p["text"] for p in parts),
                score=sc, catch=catch, extra=extra, mask=m & sea)


def describe_parts(region, sea, grid, lows, rules, max_parts=2, room=None):
    one = describe(region, sea, grid, lows, rules, room)
    if max_parts < 2: return one
    aw, best, min_part = grid.area_w, one, max(rules.min_cells, 0.20 * region.sum())
    lab, n = ndimage.label(region, structure=_CONN8)
    if n >= 2:
        sizes = ndimage.sum(region, lab, range(1, n + 1))
        parts = [describe(lab == (i + 1), sea, grid, lows, rules, room)
                 for i in np.argsort(sizes)[::-1][:max_parts] if sizes[i] >= min_part]
        if len(parts) >= 2 and len({p["text"] for p in parts}) == len(parts):
            cand = _join_parts(parts, region, sea, aw, rules.extra_weight)
            if cand["score"] > best["score"] + 0.08: best = cand
    if best is one and (one["extra"] > 0.25 or one["catch"] < 0.85) and region.sum() >= rules.split_min_cells:
        ys, xs = np.nonzero(region)
        seen = set()
        for axis, coord, vals in (("lat", grid.LAT, grid.lats[ys]), ("lon", grid.LON, grid.lons[xs])):
            for q in (25, 40, 50, 60, 75):
                v = round(float(np.percentile(vals, q)))
                if (axis, v) in seen: continue
                seen.add((axis, v))
                a, b = region & (coord >= v), region & (coord < v)
                if a.sum() < min_part or b.sum() < min_part: continue
                pa, pb = best_box(a, sea, grid, rules), best_box(b, sea, grid, rules)
                if pa["text"] == pb["text"]: continue
                cand = _join_parts([pa, pb], region, sea, aw, rules.extra_weight)
                if cand["score"] > best["score"] + (rules.split_margin if best is one else 0.0): best = cand
    return best


# ---------------------------------------------------------------- wind & seas ranges
def wind_range(vals, rules, top_level=None):
    peak = (vals.max() if rules.hi_from == "max" else np.percentile(vals, rules.hi_pct)) + rules.hi_add
    hi = min(max(int(5 * (math.ceil(peak / 5.0) if rules.hi_round == "up" else round(peak / 5.0))), 25), 85)
    return LO_FOR_HI[hi], hi


def seas_range(vals, lo_vals=None):
    vals = vals[np.isfinite(vals)]
    if not vals.size: return None
    lv = vals if lo_vals is None or not np.isfinite(lo_vals).any() else lo_vals[np.isfinite(lo_vals)]
    hi, lo = math.ceil(np.percentile(vals, 99) * 2) / 2, max(2.5, math.floor(np.percentile(lv, 10) * 2) / 2)
    return (None, hi) if hi <= lo else (lo, hi)


def fmt_wind(r): return "WINDS %d TO %d KT." % r
def seas_peak(hs, mask):
    v = np.where(mask & np.isfinite(hs), hs, -np.inf)
    i = np.unravel_index(np.argmax(v), v.shape)
    return None if not np.isfinite(v[i]) else (i, float(v[i]))
def _peak_at(hs, mask, grid):
    pk = seas_peak(hs, mask)
    return None if pk is None else (float(grid.lats[pk[0][0]]), float(grid.lons[pk[0][1]]), pk[1])
def fmt_seas(r, at=None, ratio=2.0):
    if r is None: return ""
    lo, hi = r
    if lo is None: return " SEAS TO %g M." % hi
    return " SEAS %g TO %g M%s." % (lo, hi, "...HIGHEST NEAR %s" % ll_txt(at[0], at[1]) if at and hi > ratio * lo else "")


# ---------------------------------------------------------------- regions, ownership & tiers
def _draw_offset(rules, lv): return rules.draw_offset if isinstance(rules.draw_offset, (int, float)) else rules.draw_offset.get(lv, 0.0)


def regions_at(wind, sea, thr, rules):
    lab, n = ndimage.label((wind >= thr) & sea, structure=_CONN8)
    return [lab == k for k in range(1, n + 1) if (lab == k).sum() >= rules.min_cells]


def clean(mask, sea, rules, min_cells=None):
    min_cells = rules.min_cells if min_cells is None else min_cells
    m = ndimage.binary_closing(mask, structure=np.ones((5, 5)), iterations=1) & sea
    lab, n = ndimage.label(m, structure=_CONN8)
    if not n: return m
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    return np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_cells])


def _drop_stray_specks(sub, rules):
    lab, n = ndimage.label(sub, structure=_CONN8)
    if n < 2: return sub
    sizes = ndimage.sum(sub, lab, range(1, n + 1))
    big = [i + 1 for i, s in enumerate(sizes) if s >= min(rules.min_cells, 8)]
    return np.isin(lab, big) if big else sub


def cap_reach(owned, rest, lows, dists, root, outside, rules, wind=None):
    cap = lambda l: rules.own_out_nm if outside(l) else rules.own_in_nm
    gale = None if wind is None else wind >= rules.levels[0] - _draw_offset(rules, rules.levels[0])
    idx_of = {id(l): i for i, l in enumerate(lows)}
    key_part = lambda p: (p & gale) if (gale is not None and (p & gale).any()) else p

    def units(reg):
        lr, nr = ndimage.label(reg, structure=_CONN8)
        if gale is not None and (reg & gale).sum() >= rules.min_cells:
            lg, ng = ndimage.label(reg & gale, structure=_CONN8)
            return [lg == j for j in range(1, ng + 1)] + [lr == j for j in range(1, nr + 1) if not (gale & (lr == j)).any()]
        return [lr == j for j in range(1, nr + 1)]

    moves = []
    for k in list(owned):
        members, reg = owned[k]
        if not members: continue
        main = idx_of[id(members[0])]
        for piece in units(reg):
            if float(dists[main][key_part(piece)].min()) > cap(lows[main]):
                owned[k][1] = owned[k][1] & ~piece
                moves.append(piece)
    for piece in moves:
        kp = key_part(piece)
        tgt = next((i for d, i in sorted((float(dists[i][kp].min()), i) for i in range(len(lows))) if d <= cap(lows[i])), None)
        if tgt is None: rest = rest | piece; continue
        gk = ("g", root(tgt))
        if gk in owned and owned[gk][0] and float(dists[idx_of[id(owned[gk][0][0])]][kp].min()) <= cap(owned[gk][0][0]):
            owned[gk][1] = owned[gk][1] | piece
        else:
            sk = ("s", tgt)
            owned[sk] = [owned[sk][0], owned[sk][1] | piece] if sk in owned else [[lows[tgt]], piece]
    for k in [k for k in owned if owned[k][0] and owned[k][1].sum() < rules.min_cells]:
        rest = rest | owned.pop(k)[1]
    return rest


def continuous_ranges(tiers):
    for i in range(1, len(tiers)):
        hi = max(tiers[i - 1].wind[0], 30)
        if tiers[i - 1].level == 48 and tiers[i].level == 34: hi = max(hi, 40)
        tiers[i].wind = (LO_FOR_HI[hi], hi)
    return tiers


def absorb_small_core(tiers, hs, sea, grid, lows, rules, room=None):
    if len(tiers) < 2: return tiers
    core, outer = tiers[-2], tiers[-1]
    if core.level != 34 or outer.level != rules.outer_kt or core.mask.sum() >= min(rules.absorb_share * outer.mask.sum(), rules.absorb_cells):
        return tiers
    region = core.mask | outer.mask
    ph = outer.phrase if not (core.mask & ~outer.mask).any() else describe_parts(region, sea, grid, lows, rules, room=room)
    hi, upper = core.wind[1], (tiers[-3].mask if len(tiers) > 2 else np.zeros_like(region))
    sm = (ph["mask"] & sea & ~upper) if (ph["mask"] & sea & ~upper).any() else (ph["mask"] & sea)
    return tiers[:-2] + [Tier(rules.outer_kt, ph, (LO_FOR_HI[hi], hi), seas_range(hs[sm]), ph["mask"], _peak_at(hs, sm, grid))]


def areas_for_time(wind, hs, sea, grid, lows, rules=Rules()):
    outer = regions_at(wind, sea, rules.outer_kt, rules)
    wet, ocean = np.isfinite(hs), ocean_mask(hs) | sea
    edge, far_nm = ndimage.binary_dilation(sea, iterations=2), rules.area_buffer_deg * 60.0
    dists = [grid.dist_bearing(l[0], l[1])[0] for l in lows]
    idx_of = {id(l): i for i, l in enumerate(lows)}

    def outside(l):
        y, x = grid.cell(l[0], l[1])
        return False if edge[y, x] else (bool(wet[y, x]) or (bool(sea.any()) and float(dists[idx_of[id(l)]][sea].min()) > far_nm))

    parent = list(range(len(lows)))
    def root(i):
        while parent[i] != i: i = parent[i]
        return i
    for reg in outer:
        touch = [i for i in range(len(lows)) if dists[i][reg].min() <= rules.share_nm]
        for a, i in enumerate(touch):
            for j in touch[a + 1:]:
                if grid_dist(lows[i][0], lows[i][1], lows[j][0], lows[j][1]) <= rules.complex_nm:
                    parent[root(j)] = root(i)
    groups = {}
    for i in range(len(lows)): groups.setdefault(root(i), []).append(i)
    for idx in list(groups.values()):
        left = sorted(idx, key=lambda i: (outside(lows[i]), lows[i][2]))
        while left:
            m = left[0]
            take = [i for i in left if i == m or grid_dist(lows[i][0], lows[i][1], lows[m][0], lows[m][1]) <= rules.complex_nm]
            for i in take: parent[i] = m
            left = [i for i in left if i not in take]

    owned, allw = {}, np.zeros_like(sea)
    for reg in outer: allw |= reg
    if lows:
        D = np.stack(dists)
        # deeper lows exert wider pull so a weak fringe trough does not slice a deep cyclone's winds
        bonus = np.array([min(max(1012.0 - l[2], 0.0) * rules.depth_nm_per_mb, 240.0) for l in lows])[:, None, None]
        E = D - bonus
        near_i, near_d = E.argmin(0), D.min(0)
        # keep compact connected gale patches intact under one low rather than slicing on a Voronoi line
        gale_m = allw & (wind >= rules.levels[0] - _draw_offset(rules, rules.levels[0]))
        glab, gn = ndimage.label(gale_m, structure=_CONN8)
        for j in range(1, gn + 1):
            p = glab == j
            if p.sum() < 400:
                best_i = int(np.argmin([float(E[i][p].mean()) for i in range(len(lows))]))
                if float(D[best_i][p].min()) <= (rules.own_out_nm if outside(lows[best_i]) else rules.own_in_nm):
                    near_i[p] = best_i
        for r_ in {root(i) for i in range(len(lows))}:
            idx = [i for i in range(len(lows)) if root(i) == r_]
            reg = allw & np.isin(near_i, idx) & (near_d <= rules.attach_nm)
            if reg.sum() >= rules.min_cells:
                owned[("g", r_)] = [sorted((lows[k] for k in idx), key=lambda l: (outside(l), l[2])), reg]
        rest = allw & (near_d > rules.attach_nm)
        nearest_owner = lambda piece, reg, skip=None: min(
            ((min(float(dists[idx_of[id(m)]][piece].min()) for m in mem), k_)
             for k_, (mem, rk) in owned.items() if k_ != skip and (rk & reg).any() and mem), default=(None, None))[1]
        for reg in outer:
            left = rest & reg
            if left.any() and (k := nearest_owner(left, reg)) is not None:
                owned[k][1], rest = owned[k][1] | left, rest & ~left
        for k in list(owned):
            members, rk = owned[k]
            if not members or not all(outside(m) for m in members): continue
            dk = np.min(np.stack([dists[idx_of[id(m)]] for m in members]), 0)
            for reg in outer:
                piece = rk & reg
                if piece.any() and dk[piece].min() > rules.share_nm and piece.sum() < 0.25 * reg.sum():
                    if (k2 := nearest_owner(piece, reg, skip=k)) is not None:
                        owned[k2][1], owned[k][1] = owned[k2][1] | piece, owned[k][1] & ~piece
            if owned[k][1].sum() < rules.min_cells: del owned[k]
        rest = cap_reach(owned, rest, lows, dists, root, outside, rules, wind)
    else:
        rest = allw

    lab, n = ndimage.label(ndimage.binary_dilation(rest, iterations=max(1, int(round(1.0 / grid.dlat)))), structure=_CONN8)
    for k in range(1, n + 1):
        reg = rest & (lab == k)
        if reg.sum() >= rules.min_cells: owned[("free", k)] = [[], reg]

    systems = []
    for members, reg in owned.values():
        low = members[0] if members else None
        room = ocean if (low and outside(low)) else sea
        top = max([0] + [lv for lv in rules.levels if clean(reg & (wind >= lv), sea, rules, rules.core_min_cells).any()])
        if low is None and top < 34 and reg.sum() < rules.syn_min_cells:
            continue
        levels = [lv for lv in sorted(rules.levels, reverse=True) if lv <= top]
        levels = levels if (top >= 34 and rules.warn_tiers_only) else (levels[:2] if top >= 48 else levels[:1]) + [rules.outer_kt]
        tiers, done, upper = [], np.zeros_like(reg), None
        for lv in levels:
            core = lv in rules.levels
            thr = lv - _draw_offset(rules, lv) if core else lv
            sub = clean(reg & (wind >= thr), sea, rules, rules.core_min_cells if core else None)
            if core: sub = _drop_stray_specks(sub, rules)
            if sub.sum() < (rules.core_min_cells if core else rules.min_cells): continue
            ph = describe_parts(sub, sea, grid, members[:1], rules, room=room)
            new = ph["mask"] & ~done
            if tiers and new.sum() < 0.15 * ph["mask"].sum(): continue
            src = sub & ~done & (wind < upper if upper is not None else True)
            wr = wind_range(wind[src if src.any() else sub], rules)
            cap = min(85 if lv >= 64 else rules.storm_cap if lv >= 48 else 45 if lv >= 34 else 30,
                      {0: 30, 34: 45, 48: rules.storm_cap}.get(top, 85))
            if wr[1] > cap: wr = (LO_FOR_HI[cap], cap)
            sm = (new if new.any() else ph["mask"]) & sea
            tiers.append(Tier(lv, ph, wr, seas_range(hs[sm], hs[sm & sub]), ph["mask"], _peak_at(hs, sm, grid)))
            done, upper = done | ph["mask"], thr
        tiers = continuous_ranges(absorb_small_core(tiers, hs, sea, grid, members[:1], rules, room))
        if tiers: systems.append(dict(low=low, lows=members, tiers=tiers, top=top, region=reg))
    return systems


def time_text(sysd, hour, lead_word=None, ratio=2.0):
    head = "" if hour == 0 else "%d HOUR FORECAST " % hour
    low, lows = sysd["low"], sysd.get("lows") or ([sysd["low"]] if sysd["low"] else [])
    lw, out = (lead_word + " ") if lead_word else "", ("%s OF AREA " % sysd["where"]) if sysd.get("where") else ""
    mot = (" " + lows[0][3]) if lows and len(lows[0]) > 3 and lows[0][3] else ""
    if len(lows) > 1: head += "%sCOMPLEX LOW WITH MAIN CENTER %s%s %d MB%s." % (lw, out, ll_txt(lows[0][0], lows[0][1]), lows[0][2], mot)
    elif low: head += "%sLOW %s%s %d MB%s." % (lw, out, ll_txt(low[0], low[1]), low[2], mot)
    if sysd.get("note"): head += " " + sysd["note"]
    groups = []
    for t in sysd["tiers"]:
        if groups and tuple(groups[-1][0].wind) == tuple(t.wind): groups[-1].append(t)
        else: groups.append([t])
    parts = []
    for i, g in enumerate(groups):
        pre = "" if i == 0 else ("ELSEWHERE " if g[0].level == groups[-1][0].level and i == len(groups) - 1 else "ALSO ")
        ss = [t.seas for t in g if t.seas]
        seas = (None if any(x[0] is None for x in ss) else min(x[0] for x in ss), max(x[1] for x in ss)) if ss else None
        at = max((t.seas_at for t in g if t.seas_at), key=lambda p: p[2], default=None)
        parts.append("%s%s %s%s" % (pre, "...AND ".join(t.phrase["text"] for t in g), fmt_wind(g[0].wind), fmt_seas(seas, at, ratio)))
    return "." + " ".join(x for x in (head.strip(), " ".join(parts)) if x)


# ---------------------------------------------------------------- lows, tracks & product
def find_lows(msl, sea_or_all, grid, max_mb=1012.0, win=13, depth=2.0):
    mn, big = ndimage.minimum_filter(msl, size=win, mode="nearest"), ndimage.uniform_filter(msl, size=41, mode="nearest")
    ys, xs = np.nonzero((msl == mn) & (msl <= max_mb) & (big - msl >= depth))
    cands = sorted(((float(round(grid.lats[y])), float(round(grid.lons[x])), int(round(msl[y, x])),
                     float(grid.lats[y]), float(grid.lons[x])) for y, x in zip(ys, xs)), key=lambda t: t[2])
    keep = []
    for o in cands:
        if all(grid_dist(o[3], o[4], k[3], k[4]) > 300 for k in keep): keep.append(o)
    return keep


def link_tracks(lows_by_hour, max_kt=60.0, weak_kt=40.0, weak_mb=995):
    out, nid, ph, live = {}, 0, None, {}
    for h in sorted(lows_by_hour):
        cur_l = lows_by_hour[h]
        cand = [(tid, v) for tid, v in live.items()
                if ph is not None and (v[0] == ph or (v[0] < ph and ph - v[0] <= 6 and h - v[0] <= 12))]
        BIG, cost = 1e6, np.full((len(cur_l), max(len(cand), 1)), 1e6)
        for i, lw in enumerate(cur_l):
            for j, (_, (lh, pl, pp)) in enumerate(cand):
                dt, d = h - lh, grid_dist(lw[3], lw[4], pl[3], pl[4])
                kt = weak_kt if min(lw[2], pl[2]) >= weak_mb else max_kt
                if d > kt * dt or (dt > h - ph and (d > weak_kt * 6 or abs(lw[2] - pl[2]) > 8)): continue
                dp = d if pp is None else grid_dist(lw[3], lw[4], pl[3] + 0.5 * dt / max(lh - pp[5], 1) * (pl[3] - pp[3]),
                                                    pl[4] + 0.5 * dt / max(lh - pp[5], 1) * (pl[4] - pp[4]))
                cost[i, j] = dp + 20.0 * max(0, abs(lw[2] - pl[2]) - 4) + (60.0 if dt > h - ph else 0.0)
        tid_of = [None] * len(cur_l)
        if cand and cur_l:
            for r, c in zip(*linear_sum_assignment(cost)):
                if cost[r, c] < BIG: tid_of[r] = cand[c][0]
        cur = []
        for i, lw in enumerate(cur_l):
            if tid_of[i] is None:
                tid_of[i], nid = nid, nid + 1
                live[tid_of[i]] = (h, lw, None)
            else:
                lh, pl, _ = live[tid_of[i]]
                live[tid_of[i]] = (h, lw, tuple(pl) + (lh,))
            cur.append((tid_of[i], lw))
        out[h], ph = cur, h
    return out


def motion(track_now, track_next, hours=6):
    if track_next is None: return "STATIONARY"
    d, b = _geo(track_now[3], track_now[4], track_next[3], track_next[4])
    kt = float(d) / hours
    return "NEARLY STATIONARY" if kt < 3 else "MOVING %s %d KT" % (DIR8[int((float(b) + 22.5) // 45) % 8], 5 * round(kt / 5) or 5)


def write_product(fields, grid, sea, rules=Rules(), hours=None):
    hours = sorted(fields) if hours is None else sorted(hours)
    nxt_h, prv_h = dict(zip(hours[:-1], hours[1:])), dict(zip(hours[1:], hours[:-1]))
    coast = ndimage.binary_dilation(sea, iterations=max(1, int(round(1.0 / grid.dlat))))
    near = ndimage.binary_dilation(sea, iterations=max(1, int(round(rules.area_buffer_deg / grid.dlat))))
    ocean = ocean_mask(fields[hours[0]]["hs"]) | sea
    side = area_side(sea, ocean, grid, land_nm=rules.area_buffer_deg * 60.0)
    lows = {h: [l for l in find_lows(fields[h]["msl"], sea, grid)
                if (lambda y, x: ocean[y, x] or coast[y, x] or (near[y, x] and l[2] <= 995))(*grid.cell(l[3], l[4]))
                or (l[2] <= rules.land_low_max_mb and sea.any()
                    and float(grid.dist_bearing(l[3], l[4])[0][sea].min()) <= rules.land_low_nm)]
            for h in hours if h in fields}
    tracks, born = link_tracks(lows), {}
    for h in sorted(tracks):
        for tid, _ in tracks[h]: born.setdefault(tid, h)

    per, free, sys_of_tid, main_of_tid, spare = {}, 0, {}, {}, 1000000
    for h in lows:
        nxt = {t: l for t, l in tracks.get(nxt_h.get(h), [])}
        lowlist = [(lw[0], lw[1], lw[2], motion(lw, nxt.get(tid), nxt_h.get(h, 6) - h) if h == 0 else None, tid)
                   for tid, lw in tracks[h]]
        systems = areas_for_time(fields[h]["wind"], fields[h]["hs"], sea, grid, lowlist, rules)
        taken, pv = set(), prv_h.get(h)
        order = sorted(range(len(systems)), key=lambda i: (not systems[i]["low"],
                                                           not any(m[4] in main_of_tid for m in systems[i]["lows"]),
                                                           systems[i]["low"][2] if systems[i]["low"] else 0))
        for s in (systems[i] for i in order):
            if s["low"]:
                tids = [s["low"][4]] + [m[4] for m in s["lows"] if m[4] != s["low"][4]]
                mains = sorted((main_of_tid[t] for t in tids if t in main_of_tid),
                               key=lambda k: grid_dist(per[k][pv]["low"][0], per[k][pv]["low"][1], s["low"][0], s["low"][1])
                               if per.get(k, {}).get(pv, {}).get("low") else 1e9)
                hand = []
                if not mains and pv is not None:
                    max_jump = min(rules.complex_nm, rules.max_handoff_kt * max(h - pv, 1))
                    cands = []
                    for k_, e_ in per.items():
                        p_ = e_.get(pv)
                        if isinstance(k_, int) and k_ not in taken and p_ and p_["low"] and p_["tiers"]:
                            if grid_dist(p_["low"][0], p_["low"][1], s["low"][0], s["low"][1]) > max_jump:
                                continue
                            ov = int((p_["region"] & s["region"]).sum())
                            if ov and (ov >= 0.25 * min(int(p_["region"].sum()), int(s["region"].sum()))
                                       or grid_dist(p_["low"][0], p_["low"][1], s["low"][0], s["low"][1]) <= rules.complex_nm):
                                cands.append((ov, k_))
                    hand = [k_ for _, k_ in sorted(cands, reverse=True)]
                key = next((k for k in mains + hand + tids if k not in taken), None)
                if key is None: key, spare = spare, spare + 1
                own = [m for m in s["lows"] if main_of_tid.get(m[4]) == key and m[2] == s["low"][2]]
                if own and own[0] is not s["low"]:
                    s["low"], s["lows"] = own[0], [own[0]] + [m for m in s["lows"] if m is not own[0]]
                main_of_tid[s["low"][4]] = key
                for m in s["lows"]: sys_of_tid[m[4]] = key
            else:
                key = next((k for k, v in per.items() if str(k).startswith("free") and pv in v and (v[pv]["region"] & s["region"]).any()), None)
                if key is None: key, free = "free%d" % free, free + 1
            taken.add(key)
            ent = per.setdefault(key, {})
            if h in ent:
                ent[h]["tiers"] += s["tiers"]; ent[h]["top"] = max(ent[h]["top"], s["top"])
                ent[h]["region"] |= s["region"]
                ent[h]["lows"] = sorted({m[4]: m for m in ent[h]["lows"] + s["lows"]}.values(), key=lambda l: l[2])
            else:
                ent[h] = s

    h1 = nxt_h.get(0)
    for ent in per.values():
        a, b = ent.get(0), ent.get(h1)
        if a and b and a["low"] and b["low"] and a["low"][4] != b["low"][4]:
            if grid_dist(a["low"][0], a["low"][1], b["low"][0], b["low"][1]) / max(h1, 1) <= rules.max_handoff_kt:
                mot = motion((0, 0, 0) + tuple(a["low"][:2]), (0, 0, 0) + tuple(b["low"][:2]), h1)
                a["low"] = tuple(a["low"][:3]) + (mot,) + tuple(a["low"][4:])
                a["lows"] = [a["low"] if m[4] == a["low"][4] else m for m in a["lows"]]

    paras, pieces = {}, []
    for key, ent in per.items():
        cat, shown = {h: (ent[h]["top"] if h in ent else 0) for h in hours}, [0, 24, 48]
        for a_, b_ in (((0, 24), (24, 48)) if rules.between_steps else ()):
            now = cat[a_]
            for h in [x for x in hours if a_ < x < b_]:
                if cat[h] >= 34 and cat[h] > now and (cat.get(nxt_h.get(h), 0) >= cat[h] or cat[h] > cat[b_]):
                    shown.append(h); now = cat[h]
        shown.sort()
        seen_ = False
        for i_, h in enumerate(shown):
            here = h in ent and bool(ent[h]["tiers"])
            if seen_ and not here: shown = shown[:i_ + 1]; break
            seen_ = seen_ or here
        top, first_seen = max(cat.get(h, 0) for h in shown), min([h for h in shown if h in ent] or [min(ent)])
        out, prev_present, n_pieces = [], False, len(pieces)
        for h in shown:
            if h in ent and ent[h]["tiers"]:
                lw_ = ent[h]["low"]
                lead = "NEW" if (h > 0 and h == first_seen and (lw_ is None or born.get(lw_[4], h) > 0)) else None
                ent[h]["where"] = side(lw_[0], lw_[1]) if lw_ else None
                sysd = dict(ent[h], tiers=ent[h]["tiers"][:1]) if (h % 24) else ent[h]
                if sysd["low"] and not sysd.get("where") and sysd["region"].any() and \
                        float(grid.dist_bearing(sysd["low"][0], sysd["low"][1])[0][sysd["region"]].min()) > rules.name_nm:
                    sysd = dict(sysd, low=None, lows=[], where=None)
                out.append(time_text(sysd, h, lead, rules.seas_peak_ratio))
                pieces.append(dict(key=key, hour=h, text=out[-1], top=top, tiers=sysd["tiers"], low=ent[h]["low"]))
                prev_present = True
            elif prev_present:
                lm = ent[max(x for x in ent if x < h)]["low"]
                held = {m[4]: k_ for k_, e_ in per.items() if e_.get(h) for m in e_[h]["lows"]}
                low_alive = (lm is not None and any(tid == lm[4] for tid, _ in tracks.get(h, []))
                             and held.get(lm[4], key) == key) if isinstance(key, int) else \
                    any(sys_of_tid.get(tid) == key for tid, _ in tracks.get(h, []))
                if ent.get(h) is None and isinstance(key, int) and not low_alive:
                    last_h = max(x for x in ent if x < h)
                    last = ent[last_h]["low"]
                    if last and (seen := [l for x in hours if last_h <= x < h for t_, l in tracks.get(x, []) if t_ == last[4]]):
                        last = (seen[-1][0], seen[-1][1], seen[-1][2], None, last[4], seen[-1][3], seen[-1][4])
                    near_l = sorted((grid_dist(last[0], last[1], l[3], l[4]), t_) for t_, l in tracks.get(h, [])) if last else []
                    absorbed = bool(near_l) and near_l[0][0] <= rules.complex_nm
                    by = next((k_ for d_, t_ in near_l if d_ <= rules.complex_nm and (k_ := main_of_tid.get(t_)) not in (None, key)
                               and per.get(k_, {}).get(h, {}).get("low")), None)
                    if absorbed and by is not None and h % 24 == 0:
                        yy, xx = int(grid.lat_idx(last[5 if len(last) > 5 else 0])), int(grid.lon_idx(last[6 if len(last) > 5 else 1]))
                        hs_l = fields[max(x for x in hours if x < h and x in fields)]["hs"]
                        inland = 0 <= yy < sea.shape[0] and 0 <= xx < sea.shape[1] and not np.isfinite(hs_l[yy, xx])
                        msg = ".%d HOUR FORECAST LOW %sABSORBED BY LOW %s {REL:%s}." % (
                            h, "INLAND AND CONDITIONS " if inland else "", ll_txt(*per[by][h]["low"][:2]), by)
                    else:
                        msg = ".%d HOUR FORECAST LOW %s." % (h, "ABSORBED" if absorbed else "DISSIPATED")
                else:
                    msg = ".%d HOUR FORECAST CONDITIONS DIMINISHED." % h
                out.append(msg)
                pieces.append(dict(key=key, hour=h, text=msg, top=top, tiers=[], low=None))
                break
        if rules.drop_between_only and top >= 34 and all(p_["hour"] % 24 for p_ in pieces[n_pieces:] if p_["tiers"]):
            del pieces[n_pieces:]; out = []
        if out: paras[key] = (top, out)

    seq = ([k for lv in (64, 48, 34)
            for k, (top, _) in sorted(paras.items(), key=lambda kv: (min(per[kv[0]]), str(kv[0]))) if top == lv]
           + [k for k, (top, _) in paras.items() if top < 34])
    pos = {k: i for i, k in enumerate(seq)}
    def rel(key, line):
        for k, idx in pos.items():
            if (tag := "{REL:%s}" % k) in line: line = line.replace(tag, "DESCRIBED ABOVE" if idx < pos[key] else "DESCRIBED BELOW")
        return re.sub(r" \{REL:[^}]*\}", "", line)
    for p_ in pieces: p_["text"] = rel(p_["key"], p_["text"])
    warn = ["...%s...\n" % WARN[paras[k][0]] + "\n".join(rel(k, x) for x in paras[k][1]) for k in seq if paras[k][0] >= 34]
    syn = ["\n".join(rel(k, x) for x in paras[k][1]) for k in seq if paras[k][0] < 34]
    return "\n\n".join(warn), "\n\n".join(syn), dict(per=per, tracks=tracks, pieces=pieces)
