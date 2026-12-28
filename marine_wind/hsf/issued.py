"""Fetch issued OPC High Seas Forecasts (HSFEP1 / HSFAT1) from IEM and parse areas to Shapely."""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta

from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union

from areas import AREAS as _OUTLINES

AREAS = {"pac": Polygon(_OUTLINES["pac"]), "atl": Polygon([(x - 360, y) for x, y in _OUTLINES["atl"]])}
PIL, R_EARTH_NM = {"pac": "HSFEP1", "atl": "HSFAT1"}, 3440.065
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=%s&fmt=text&limit=%d"
DIRS = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}

LL, D = r"\d+(?:\.\d+)?[NS]\d+(?:\.\d+)?[EW]", r"(?:NE|NW|SE|SW|N|E|S|W)"
SEP = r"(?:\s*,\s*|\s*\.\.\.\s*(?:AND\s+)?|\s+AND\s+|\s+)"
DLIST, PTS = D + r"(?:" + SEP + D + r")*", r"(?:" + LL + r"|(?:THE )?LOW(?: CENTER)?)"
PLIST = PTS + r"(?:(?: TO |\s*\.\.\.\s*)" + PTS + r")+"
_FRONT = r"(?:A |THE )?(?:LINE|FRONT|TROUGH|COLD FRONT|WARM FRONT|STATIONARY FRONT|OCCLUDED FRONT)?"
_REF = r"(?:THE )?(?:MAIN |FIRST |FIST |SECOND |SECONDARY |THIRD |NEW |SECOND NEW |NEWER |WESTERN |EASTERN |NORTHERN |SOUTHERN )?(?:LOW|CENTER)"

CONSTRUCTS = [
    ("annulus", r"BETWEEN (\d+) NM AND (\d+) NM (" + DLIST + r") (QUADRANTS?|SEMICIRCLES?)"),
    ("radial", r"WITHIN ((?:(?:\d+(?: NM)?\s+)?" + D + SEP + r")+?)(QUADRANTS?|QUARANTS?|QUADSRANTS?|SEMICIRCLES?)(?: OF (" + _REF + r"|(" + LL + r")))?"),
    ("circle", r"WITHIN (\d+) NM OF (?:THE )?(?:LOW|CENTER|(" + LL + r"))(?: CENTER)?"),
    ("linebuf_side", r"WITHIN (\d+) NM (" + DLIST + r") OF " + _FRONT + r"\s*(?:FROM )?(" + PTS + r"(?: TO " + PTS + r")+)"),
    ("linebuf", r"WITHIN (\d+) NM (?:EITHER SIDE )?OF " + _FRONT + r"\s*(?:FROM )?(" + PTS + r"(?: TO " + PTS + r")+)"),
    ("bounded", r"(?:WITHIN )?(?:AN )?(?:AREA )?BOUNDED BY (?:A LINE )?(?:FROM )?(" + PLIST + r")"),
    ("side", r"(" + DLIST + r") OF " + _FRONT + r" ?(?:FROM )?(" + PLIST + r")"),
    ("box", r"FROM (\d+(?:\.\d+)?)N TO (\d+(?:\.\d+)?)N BETWEEN (\d+(?:\.\d+)?)([EW]) AND (\d+(?:\.\d+)?)([EW])"),
    ("latband_lon", r"FROM (\d+(?:\.\d+)?)N TO (\d+(?:\.\d+)?)N ([EW]) OF (\d+(?:\.\d+)?)([EW])"),
    ("latband", r"FROM (\d+(?:\.\d+)?)N TO (\d+(?:\.\d+)?)N"),
    ("half_box", r"\b([NS]) OF (\d+(?:\.\d+)?)N BETWEEN (\d+(?:\.\d+)?)([EW]) AND (\d+(?:\.\d+)?)([EW])"),
    ("half_lon", r"\b([NS]) OF (\d+(?:\.\d+)?)N ([EW]) OF (\d+(?:\.\d+)?)([EW])"),
    ("half", r"\b([NS]) OF (\d+(?:\.\d+)?)N\b"),
    ("lonhalf", r"\b([EW]) OF (\d+(?:\.\d+)?)([EW])\b"),
    ("lonband", r"BETWEEN (\d+(?:\.\d+)?)([EW]) AND (\d+(?:\.\d+)?)([EW])"),
]
CRE, _SUB = re.compile("|".join("(?P<%s>%s)" % c for c in CONSTRUCTS)), {n: re.compile(p) for n, p in CONSTRUCTS}
_OPEN = {"latband", "half", "lonhalf", "side", "latband_lon", "half_lon", "lonband"}
FILLER = re.compile(r"^(?:\s|\.|,|AND|IN THE BERING SEA|BERING SEA|IN THE GULF OF ALASKA|ALSO|ELSEWHERE|WITHIN|OF MAIN LOW|OF SECOND LOW|OF THE LOW|OF LOW|OF NEW LOW|THE|FORECAST|WATERS|AREA|IN|INCLUDING|THE AREA|AS WELL AS|EXCEPT FOR)*$")
WIND_RE = re.compile(r"WINDS? (?:(\d+) TO )?(\d+) KT\.?\s*(?:SEAS ((?:TO )*\d+(?:\.\d+)?(?: TO \d+(?:\.\d+)?)? ?(?:M|FT)\b)\.?)?")


def lon_of(v, hemi, basin):
    v = float(v)
    return (360 - v if basin == "pac" else -v) if hemi == "W" else (v if basin == "pac" or v <= 180 else v - 360)


def pt(s, basin):
    m = re.match(r"(\d+(?:\.\d+)?)([NS])(\d+(?:\.\d+)?)([EW])", s)
    return float(m.group(1)) * (1 if m.group(2) == "N" else -1), lon_of(m.group(3), m.group(4), basin)


def dest(lat, lon, brg, nm):
    p1, l1, b, d = math.radians(lat), math.radians(lon), math.radians(brg), nm / R_EARTH_NM
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1), math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), math.degrees(l2)


def sector(lat, lon, nm, a0, a1, inner=0.0):
    angs = [a0 + (a1 - a0) * i / 36 for i in range(37)]
    outer = [dest(lat, lon, a, nm)[::-1] for a in angs]
    ring = (outer + [dest(lat, lon, a, inner)[::-1] for a in angs[::-1]]) if inner > 0 else (outer if a1 - a0 >= 360 else [(lon, lat)] + outer)
    return Polygon(ring).buffer(0)


def dirs_of(s): return re.findall(D, s)


def line_pts(s, basin, lows):
    out = []
    for tok in (t.strip() for t in re.split(r"\s+TO\s+|\s*\.\.\.\s*", s.strip())):
        if re.fullmatch(LL, tok): out.append(pt(tok, basin))
        elif re.fullmatch(r"(?:THE\s+)?LOW(?:\s+CENTER)?", tok) and lows: out.append(lows[0][:2])
        elif (m := re.search(LL, tok)): out.append(pt(m.group(0), basin))
    return out


def side_poly(points, dirs, area):
    b = sum(DIRS[d] for d in dirs) / len(dirs) if dirs else 0.0
    if len(dirs) == 2 and abs(DIRS[dirs[0]] - DIRS[dirs[1]]) > 180:
        b = (DIRS[dirs[0]] + DIRS[dirs[1]] + 360) / 2 % 360
    dy, dx, ln = math.cos(math.radians(b)) * 25.0, math.sin(math.radians(b)) * 25.0, [(lo, la) for la, lo in points]
    return Polygon(ln + [(x + dx, y + dy) for x, y in ln[::-1]]).buffer(0).intersection(area)


def buffer_line(points, nm, dirs, area):
    if dirs:
        allp = [(lo, la) for la, lo in points] + [dest(la, lo, DIRS[d], nm)[::-1] for la, lo in points for d in dirs]
        return MultiPoint(allp).convex_hull.intersection(area)
    return unary_union([MultiPoint([dest(la, lo, b, nm)[::-1] for la, lo in pair for b in range(0, 360, 15)]).convex_hull
                        for pair in zip(points[:-1], points[1:])]).intersection(area)


def _box(w, s, e, n, area):
    w, e = sorted((w, e))
    s, n = sorted((s, n))
    return box(w, s, e, n).intersection(area)


def shape_of(kind, m, basin, lows, area):
    x0, y0, x1, y1 = area.bounds
    txt, mm = m.group(0), _SUB[kind].match(m.group(0))
    if kind in ("radial", "annulus"):
        if not lows: return None
        ref = re.search(r"OF (" + _REF + r"|" + LL + r")$", txt)
        which = 1 if (ref and "SECOND" in ref.group(1) and len(lows) > 1) else (2 if (ref and "THIRD" in ref.group(1) and len(lows) > 2) else 0)
        lat, lon = pt(ref.group(1), basin) if (ref and re.fullmatch(LL, ref.group(1))) else lows[which][:2]
        half = 90 if "SEMI" in txt else 45
        if kind == "annulus":
            shapes = [sector(lat, lon, float(mm.group(2)), DIRS[d] - half, DIRS[d] + half, float(mm.group(1))) for d in dirs_of(mm.group(3))]
        else:
            shapes, rad = [], None
            for tok in re.findall(r"\d+(?: NM)?|" + D + r"\b", mm.group(1)):
                if tok[0].isdigit(): rad = float(tok.split()[0])
                elif rad: shapes.append(sector(lat, lon, rad, DIRS[tok] - half, DIRS[tok] + half))
        return unary_union(shapes).intersection(area) if shapes else None
    if kind == "circle":
        lat, lon = pt(mm.group(2), basin) if mm.group(2) else (lows[0][:2] if lows else (None, None))
        return None if lat is None else sector(lat, lon, float(mm.group(1)), 0, 360).intersection(area)
    if kind in ("linebuf_side", "linebuf"):
        p = line_pts(mm.group(3 if kind == "linebuf_side" else 2), basin, lows)
        return buffer_line(p, float(mm.group(1)), dirs_of(mm.group(2)) if kind == "linebuf_side" else [], area) if len(p) >= 2 else None
    if kind == "bounded":
        p = line_pts(mm.group(1), basin, lows)
        return Polygon([(lo, la) for la, lo in p]).buffer(0).intersection(area) if len(p) >= 3 else None
    if kind == "side":
        p = line_pts(mm.group(2), basin, lows)
        return side_poly(p, dirs_of(mm.group(1)), area) if len(p) >= 2 else None
    if kind == "box":
        return _box(lon_of(mm.group(3), mm.group(4), basin), float(mm.group(1)), lon_of(mm.group(5), mm.group(6), basin), float(mm.group(2)), area)
    if kind == "latband_lon":
        lo = lon_of(mm.group(4), mm.group(5), basin)
        return _box(x0 if mm.group(3) == "W" else lo, float(mm.group(1)), lo if mm.group(3) == "W" else x1, float(mm.group(2)), area)
    if kind == "latband": return _box(x0, float(mm.group(1)), x1, float(mm.group(2)), area)
    if kind in ("half_box", "half_lon", "half"):
        la = float(mm.group(2))
        s, n = (la, y1) if mm.group(1) == "N" else (y0, la)
        if kind == "half_box": w, e = lon_of(mm.group(3), mm.group(4), basin), lon_of(mm.group(5), mm.group(6), basin)
        elif kind == "half_lon":
            lo = lon_of(mm.group(4), mm.group(5), basin)
            w, e = (x0, lo) if mm.group(3) == "W" else (lo, x1)
        else: w, e = x0, x1
        return _box(w, s, e, n, area)
    if kind == "lonhalf":
        lo = lon_of(mm.group(2), mm.group(3), basin)
        return _box(x0 if mm.group(1) == "W" else lo, y0, lo if mm.group(1) == "W" else x1, y1, area)
    if kind == "lonband":
        return _box(lon_of(mm.group(1), mm.group(2), basin), y0, lon_of(mm.group(3), mm.group(4), basin), y1, area)
    return None


def area_shape(text, basin, lows):
    area = AREAS[basin]
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"((?:QUADRANTS?|SEMICIRCLES?)(?: OF " + _REF + r")?\s*(?:\.\.\.\s*)?(?:AND\s+|,\s*)?)(?=\d+ NM )", r"\1WITHIN ", text)
    text = re.sub(r"\s+(?:AREA OF )?(?:MIXED )?" + D + r" TO " + D + r"(?: SWELL)?$", "", text)
    text = re.sub(r"\bAREA OF (?:MIXED )?" + D + r"(?: TO " + D + r")?(?: SWELL)?\b", "", text)
    groups, ok, prev_end, prev_kind = [], True, 0, None
    for m in CRE.finditer(text):
        gap, kind = text[prev_end:m.start()], m.lastgroup
        ok = ok and bool(FILLER.match(gap.replace("...", " ")))
        g, prev_end = shape_of(kind, m, basin, lows, area), m.end()
        if g is None or g.is_empty:
            ok = ok and (g is not None)
            continue
        union = (bool(re.search(r"AND|\.\.\.|,", gap)) or not groups) and not (
            groups and re.fullmatch(r"\s*AND\s*", gap) and (kind in _OPEN or prev_kind in _OPEN))
        if union or not groups: groups.append(g)
        else: groups[-1] = groups[-1].intersection(g)
        prev_kind = kind
    ok = ok and bool(FILLER.match(text[prev_end:].replace("...", " ")))
    return (unary_union(groups), ok) if groups else (None, False)


def seas_of(s, units=None):
    m = re.search(r"SEAS (?:TO )*(\d+(?:\.\d+)?)(?: TO (\d+(?:\.\d+)?))? (M|FT)\b", s)
    if not m: return None
    lo, hi = float(m.group(1)), float(m.group(2)) if m.group(2) else float(m.group(1))
    if re.search(r"SEAS TO \d", s) and not m.group(2): lo, hi = 0.0, lo
    f = 0.3048 if m.group(3) == "FT" else 1.0
    return round(lo * f, 1), round(hi * f, 1)


def parse_paragraph(p, basin):
    p = re.sub(r"\s+", " ", p).strip()
    m = re.match(r"(\d+) HOUR FORECAST\s*", p)
    hour, p = (int(m.group(1)), p[m.end():]) if m else (0, p)
    lows = [(*pt(x.group(1), basin), int(x.group(2))) for x in re.finditer(r"(" + LL + r") (\d{3,4}) MB", p)]
    hm = re.search(r"\d{3,4} MB(?:[^.]*?(?:MOVING [^.]*?|STATIONARY|DRIFTING[^.]*?|NEARLY STATIONARY))?\.", p)
    head_end = hm.end() if (hm and hm.start() < 200) else (
        p.find(".") + 1 if re.match(r"(?:LOW|COMPLEX|NEW|HIGH|FRONT|TROUGH)[^.]*?\.", p) and "WINDS" not in p.split(".")[0] else 0)
    rest = p[head_end:]
    fm = re.search(r"FRONT (?:TO )?EXT?EN(?:D|DS|DING) FROM ((?:" + LL + r"|(?:THE )?(?:LOW|MAIN CENTER|SECOND CENTER|CENTER)(?: CENTER)?)(?: TO (?:" + LL + r"))+)", p)
    rest = re.sub(r"(?:A |THE )?(?:COLD |WARM |OCCLUDED |STATIONARY )?FRONT (?:TO )?EXT?EN(?:D|DS|DING) FROM [^.]*\.", " ", rest)
    if fm:
        rest = re.sub(r"OF (?:THE )?FRONT\b(?! FROM)", "OF A LINE FROM " + re.sub(r"(?:THE )?(?:MAIN CENTER|SECOND CENTER|CENTER)", "LOW", fm.group(1)), rest)
    blocks, pos = [], 0
    for wm in WIND_RE.finditer(rest):
        seg, tier = rest[pos:wm.start()].strip(" ."), "first"
        for kw in ("ALSO", "ELSEWHERE"):
            if re.match(kw + r"\b", seg): tier, seg = kw.lower(), seg[len(kw):].strip(); break
        blocks.append((tier, seg, (int(wm.group(1)) if wm.group(1) else 0, int(wm.group(2))),
                       seas_of("SEAS " + wm.group(3)) if wm.group(3) else None))
        pos = wm.end()
        if (q := re.match(r"\.*\s*(?:HIGHEST|EXCEPT|LOCALLY|WITH|IN MIXED|IN [NSEW]+ SWELL|PRIMARILY)(?:[^.]|\.(?=\d))*\.(?=\s|$)", rest[pos:])):
            pos += q.end()
    return hour, lows, blocks, p


def parse(prod, basin="pac"):
    txt = prod.replace("\r", "")
    out = dict(blocks=[], issued=None, synopsis_valid=None, units="M" if re.search(r"SEAS[^.]*?\d M\b", txt) else "FT")
    if (m := re.search(r"\n(\d{3,4}) UTC (\w{3}) (\w{3}) (\d+) (\d{4})", txt)):
        out["issued"] = datetime.strptime("%s %s %s %04d" % (m.group(5), m.group(3), m.group(4), int(m.group(1))), "%Y %b %d %H%M")
    if (m := re.search(r"SYNOPSIS VALID (\d{4}) UTC (\w{3}) (\d+)", txt)) and out["issued"]:
        v = datetime.strptime("%d %s %s %s" % (out["issued"].year, m.group(2), m.group(3), m.group(1)), "%Y %b %d %H%M")
        out["synopsis_valid"] = v.replace(year=v.year - 1) if v - out["issued"] > timedelta(days=200) else v
    body = txt.split(".WARNINGS.", 1)[-1].split(".FORECASTER", 1)[0].split(".SYNOPSIS AND FORECAST.", 1)
    sections = [(re.split(r"\n(?=\.\.\.[A-Z ]+?\.\.\.)", body[0]), True)] + ([([body[1]], False)] if len(body) > 1 else [])
    for chunks, warn in sections:
        for ch in chunks:
            hm = re.match(r"\s*\.\.\.([A-Z ]+?)\.\.\.", ch)
            warning = hm.group(1).strip() if (hm and warn) else ("NONE" if not warn else "")
            ch, sys_lows = re.sub(r"\.\s+(?=\d{1,2} HOUR FORECAST)", ".\n.", ch[hm.end():] if hm else ch), []
            for para in re.split(r"(?:^|\n)\s*\.(?=[A-Z0-9])", ch):
                if "WINDS" not in para and " MB" not in para: continue
                hour, lows, blocks, flat = parse_paragraph(para, basin)
                if lows: sys_lows = lows
                use = lows or ([] if re.search(r"DISSIPATED|INLAND|MOVED", flat) else sys_lows)
                for tier, atext, wind, seas in blocks:
                    geom, ok = area_shape(atext, basin, use)
                    out["blocks"].append(dict(warning=warning, hour=hour, lows=lows, tier=tier, area=geom,
                                              area_text=atext, wind=wind, seas_m=seas, parsed=ok and geom is not None, para=flat))
    return out


def fetch(basin, synopsis, limit=8):
    import requests
    try:
        r = requests.get(IEM % (PIL[basin], limit), timeout=60); r.raise_for_status()
    except requests.RequestException:
        return None
    for prod in r.text.split("\x01"):
        prod = prod.split("\x03")[0].strip()
        if not prod: continue
        opc = prod.split(".FORECASTER", 1)[0]
        tail = prod.split(".FORECASTER", 1)[1].split("\n", 1)[0] if ".FORECASTER" in prod else ""
        if (p := parse(opc + (".FORECASTER" + tail if tail else ""), basin))["synopsis_valid"] == synopsis:
            return opc.rstrip() + ("\n\n.FORECASTER" + tail if tail else ""), p
    return None
