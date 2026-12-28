"""Build High Seas Forecast drafts from marine wind boxes + GFS-Wave seas + GFS hazards."""
import argparse, datetime as dt, json, os, sys, textwrap
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from areas import AREAS, inside, outline  # noqa: E402
from hazards import HOURS as HAZARD_HOURS, hazard_text  # noqa: E402
from writer import WARN, Grid, Rules, write_product  # noqa: E402

TIMING = ((6, tuple(range(0, 49, 6))), (12, (0, 12, 24, 36, 48)))
BASIN_DOMAIN, SEND_WIDTH = {"pac": "npac", "atl": "natl"}, 64
SOURCES = {"corelift": ("windcore", "Core Lifted wind (storm cores kept)"), "gfs": ("gfs", "GFS wind"),
           "ecmwf": ("ecmwf", "ECMWF IFS wind"), "aifs": ("aifs", "ECMWF AIFS wind"),
           "ndfd": (None, "NDFD wind (the desk's latest issued grids)")}
GFS_HAZ = {"TMP:2 m above ground": "t2", "TMP:surface": "sst", "VIS:surface": "vis", "ICEC:surface": "ice"}


def _letter(i): return chr(65 + i) if i < 26 else chr(64 + i // 26) + chr(65 + i % 26)


def _fetch():
    p = os.path.join(HERE, "..", "pipeline")
    if p not in sys.path: sys.path.insert(0, p)
    import fetch
    return fetch


def _wjson(path, obj):
    with open(path, "w") as f: json.dump(obj, f, separators=(",", ":"))


def read_box(box):
    with open(os.path.join(box, "manifest.json")) as f: man = json.load(f)
    g, keep = man["grid"], ("windcore", "wind", "msl", "gfs", "ecmwf", "aifs")
    lats, lons, out = g["north"] - 0.25 * np.arange(g["ny"]), g["west"] + 0.25 * np.arange(g["nx"]), {}
    for st in man["steps"]:
        raw = np.fromfile(os.path.join(box, "f%03d.bin" % st["step"]), np.uint8).reshape(len(man["fields"]), g["ny"], g["nx"])
        out[st["step"]] = {f["name"]: raw[i] / float(f["scale"]) - f["offset"] for i, f in enumerate(man["fields"]) if f["name"] in keep}
    return out, lats, lons, dt.datetime.strptime(man["cycle"], "%Y-%m-%dT%H:00Z")


def wave_heights(cycle, leads):
    fetch, ymd, hh, out = _fetch(), cycle.strftime("%Y%m%d"), cycle.strftime("%H"), {}
    for fh in leads:
        w = fetch._ncep("%s/gfs.%s/%s/wave/gridded/gfswave.t%sz.global.0p25.f%03d.grib2" % (fetch.GFS, ymd, hh, hh, fh), {"HTSGW:surface": "hs"})
        if w is None: raise RuntimeError("GFS-Wave +%dh missing" % fh)
        hs = w["hs"].astype(np.float32); hs[(hs > 50) | (hs < 0)] = np.nan
        out[fh] = hs
    return out


def hazard_fields(cycle, syn_lead):
    fetch, ymd, hh, out = _fetch(), cycle.strftime("%Y%m%d"), cycle.strftime("%H"), {}
    try:
        for h in HAZARD_HOURS:
            g = fetch._ncep(fetch.gfs_url(ymd, hh, syn_lead + h), GFS_HAZ)
            if g is None: raise RuntimeError("GFS +%dh missing" % (syn_lead + h))
            out[h] = dict(t2=g["t2"].astype(np.float32) - 273.15, sst=g["sst"].astype(np.float32) - 273.15,
                          vis=g["vis"].astype(np.float32), ice=g["ice"].astype(np.float32))
    except Exception as e:
        print("fog / freezing spray skipped: %s" % e); return {}
    return out


def _rings(geom, nd=3):
    return [[[round(x, nd), round(y, nd)] for x, y in r.coords]
            for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon" and not g.is_empty
            for r in [g.exterior] + list(g.interiors)]


def _union_mask(masks, shape):
    out = np.zeros(shape, bool)
    for m in masks: out |= m
    return out


def compare_previous(prev, basin, lats, lons, sea, out):
    import issued, shapely
    dest, docs = os.path.join(out, "compare-%s.json" % basin), {}
    for k in SOURCES:
        f = os.path.join(prev, "%s.json" % (basin if k == "corelift" else "%s-%s" % (basin, k)))
        if os.path.exists(f):
            with open(f) as fh: docs[k] = json.load(fh)
    got = issued.fetch(basin, dt.datetime.strptime(next(iter(docs.values()))["synopsis"], "%Y-%m-%dT%H:00Z")) if docs else None
    if got is None:
        old = os.path.join(prev, "compare-%s.json" % basin)
        if os.path.exists(old):
            os.makedirs(out, exist_ok=True)
            with open(old) as s, open(dest, "w") as d: d.write(s.read())
        return None
    text, p = got
    text = text[text.find("SYNOPSIS VALID"):] if "SYNOPSIS VALID" in text else text
    LON, LAT = np.meshgrid(lons, lats)
    cell = 225.0 * np.cos(np.radians(LAT))
    blocks = [b for b in p["blocks"] if b["area"] is not None and b["wind"] and b["wind"][1]]
    imask, stats = [shapely.contains_xy(b["area"], LON, LAT) & sea for b in blocks], {}
    for key, d in docs.items():
        dmask = []
        for a in d["areas"]:
            m = np.zeros(sea.shape, bool)
            for r in a["rings"]: m ^= inside([tuple(q) for q in r], LON, LAT)
            dmask.append(m & sea)
        stats[key] = [dict(hour=h, level=lv, issued=round(float(cell[i].sum())), draft=round(float(cell[k].sum())), both=round(float(cell[i & k].sum())))
                      for h in (0, 24, 48) for lv in (34, 48, 64)
                      for i in [_union_mask((m for b, m in zip(blocks, imask) if b["hour"] == h and b["wind"][1] >= lv), sea.shape)]
                      for k in [_union_mask((m for a, m in zip(d["areas"], dmask) if a["hour"] == h and a["wind"][1] >= lv), sea.shape)]]
    doc = dict(basin=basin, synopsis=p["synopsis_valid"].strftime("%Y-%m-%dT%H:00Z"),
               issued=p["issued"].strftime("%Y-%m-%dT%H%MZ") if p["issued"] else None, issued_text=text,
               issued_areas=[dict(hour=b["hour"], warning=b["warning"], tier=b["tier"], wind=list(b["wind"]),
                                  rings=_rings(b["area"].simplify(0.05))) for b in blocks],
               unread=sum(not b["parsed"] for b in p["blocks"]),
               drafts={k: {f: d.get(f, [] if f in ("lows", "tracks") else None) for f in ("cycle", "text", "areas", "lows", "tracks")} for k, d in docs.items()},
               stats=stats, boundary=next(iter(docs.values())).get("boundary"))
    os.makedirs(out, exist_ok=True); _wjson(dest, doc)
    print("HSF %s: drafts from %s compared with the issued forecast" % (basin, doc["synopsis"]))
    return doc


def ndfd_wind(syn_time, hours, lats, lons):
    try:
        p = os.path.join(HERE, "..", "..", "nwp")
        if p not in sys.path: sys.path.insert(0, p)
        from nwp import ndfd
        valid = [syn_time + dt.timedelta(hours=h) for h in hours]
        key = ndfd.covering(valid)
        g = None if key is None else ndfd.wind_on_grid(key, valid, lats, lons)
        if not g or len(g) < len(valid): return None
    except Exception as e:
        print("NDFD draft skipped: %s" % e); return None
    out = {h: np.nan_to_num(g[v], nan=0.0) for h, v in zip(hours, valid)}
    out["snapshot"] = dt.datetime.strptime(key[-12:], "%Y%m%d%H%M").strftime("%H%MZ %d %b").upper()
    return out


def draft(fields, lats, lons, basin="pac", rules=None, haz=None):
    grid, rules = Grid(lats, lons), rules or Rules()
    sea = inside(AREAS[basin], grid.LON % 360, grid.LAT) & np.isfinite(fields[0]["hs"])
    warn, syn, dbg = write_product(fields, grid, sea, rules)
    hazards = []
    if haz:
        hw, hs_, ha = hazard_text({h: dict(haz[h], wind=fields[h]["wind"]) for h in haz if h in fields}, sea, grid, rules)
        warn, syn = "\n\n".join(t for t in (warn, hw) if t), "\n\n".join(t for t in [syn] + hs_ if t)
        hazards = [dict(hour=a["hour"], kind=a["kind"], level=a["level"], text=a["text"], rings=outline(a["mask"], lats, lons)) for a in ha]
    areas = [dict(hour=p["hour"], warning=WARN.get(p["top"], ""), letter="", wind=list(t.wind),
                  seas=list(t.seas) if t.seas else None, text=t.phrase["text"], rings=outline(t.mask, lats, lons))
             for p in dbg["pieces"] for t in p["tiers"]]
    for i, a in enumerate(areas): a["letter"] = _letter(i)
    lows = [dict(hour=h, lat=la, lon=lo, mb=mb)
            for h, la, lo, mb in sorted({(p["hour"], p["low"][0], p["low"][1], p["low"][2]) for p in dbg["pieces"] if p.get("low")})]
    tops = {p["key"]: p["top"] for p in dbg["pieces"]}
    tracks = [dict(warning=WARN[tops[k]], points=pts) for k, ent in dbg["per"].items() if tops.get(k, 0) >= 34
              if len(pts := [dict(hour=h, lat=ent[h]["low"][0], lon=ent[h]["low"][1], mb=ent[h]["low"][2])
                             for h in sorted(ent) if ent[h].get("low")]) > 1]
    return warn, syn, areas, lows, tracks, hazards


def product(syn_time, warn, syn):
    wrap = lambda t: "\n".join(textwrap.fill(p, SEND_WIDTH, break_on_hyphens=False) for p in t.split("\n"))
    head = "\n".join("%s VALID %s." % (lab, (syn_time + dt.timedelta(hours=h)).strftime("%H00 UTC %b %d").upper())
                     for lab, h in (("SYNOPSIS", 0), ("24 HOUR FORECAST", 24), ("48 HOUR FORECAST", 48)))
    return "%s\n\n.WARNINGS.\n\n%s\n\n.SYNOPSIS AND FORECAST.\n\n%s\n" % (head, wrap(warn) or "NONE.", wrap(syn) or "NONE.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--box", required=True); ap.add_argument("--basin", default="pac", choices=list(AREAS))
    ap.add_argument("--out", required=True); ap.add_argument("--prev")
    a = ap.parse_args()
    os.environ.setdefault("MARINE_DOMAIN", BASIN_DOMAIN[a.basin])
    box, lats, lons, cycle = read_box(a.box)
    for syn_lead, hours in TIMING:
        leads = [syn_lead + h for h in hours]
        if all(s in box for s in leads): break
    else: raise SystemExit("page box lacks the leads for a draft: has %s" % sorted(box))
    hs, haz, syn_time = wave_heights(cycle, leads), hazard_fields(cycle, syn_lead), cycle + dt.timedelta(hours=syn_lead)
    os.makedirs(a.out, exist_ok=True)
    if a.prev:
        try:
            g = Grid(lats, lons)
            compare_previous(a.prev, a.basin, lats, lons, inside(AREAS[a.basin], g.LON % 360, g.LAT) & np.isfinite(hs[leads[0]]), a.out)
        except Exception as e: print("comparison with the issued forecast skipped: %s" % e)
    for key, (field, label) in SOURCES.items():
        if key == "ndfd":
            wind = ndfd_wind(syn_time, hours, lats, lons)
            if wind is None: continue
            label += " from %s" % wind.pop("snapshot")
        elif field in box[leads[0]]: wind = {h: box[syn_lead + h][field] for h in hours}
        else: continue
        fields = {h: dict(wind=wind[h], msl=box[syn_lead + h]["msl"] + 900.0, hs=hs[syn_lead + h]) for h in hours}
        warn, syn, areas, lows, tracks, hazards = draft(fields, lats, lons, a.basin, haz=haz)
        text, name = product(syn_time, warn, syn), (a.basin if key == "corelift" else "%s-%s" % (a.basin, key))
        with open(os.path.join(a.out, "%s.txt" % name), "w") as f: f.write(text)
        doc = dict(basin=a.basin, wind_source=key, wind_field=field, cycle=cycle.strftime("%Y-%m-%dT%H:00Z"),
                   synopsis=syn_time.strftime("%Y-%m-%dT%H:00Z"), built=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                   source="Marine wind page: %s, 3-model mean pressure; GFS-Wave seas%s" % (label, "; fog and freezing spray from GFS" if haz else ""),
                   hours=list(hours), text=text, areas=areas, hazards=hazards, lows=lows, tracks=tracks,
                   boundary=[[x - 360 if a.basin == "atl" else x, y] for x, y in AREAS[a.basin]], box_leads={h: syn_lead + h for h in hours})
        _wjson(os.path.join(a.out, "%s.json" % name), doc)
        print("HSF draft %s (%s) from %s: %d areas" % (a.basin, key, doc["cycle"], len(areas)))


if __name__ == "__main__":
    main()
