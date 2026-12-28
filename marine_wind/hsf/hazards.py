"""Fog (GFS vis < 1 nm) and freezing spray (Overland 1990 PPR) paragraphs at 0, 24, 48 h."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from writer import clean, describe_parts

TF, PPR_MODERATE, PPR_HEAVY, KT_TO_MS, HOURS = -1.7, 22.4, 53.3, 0.514444, (0, 24, 48)


@dataclass
class HazardRules:
    fog_vis_m: float = 1852.0
    fog_min_cells: int = 60
    spray_min_cells: int = 20
    ice_max: float = 0.5
    sst_min: float = -2.0
    lake_cells: int = 1000
    max_parts: int = 2


def overland_ppr(wind_kt, t2_c, sst_c):
    tw = np.maximum(np.asarray(sst_c, float), TF)
    ppr = np.asarray(wind_kt, float) * KT_TO_MS * (TF - np.asarray(t2_c, float)) / (1.0 + 0.3 * (tw - TF))
    return np.where(np.isfinite(ppr), np.maximum(ppr, 0.0), 0.0)


def spray_class(wind_kt, t2_c, sst_c, ice=None, ice_max=0.5):
    ppr = overland_ppr(wind_kt, t2_c, sst_c)
    cls = np.where(ppr >= PPR_HEAVY, 3, np.where(ppr >= PPR_MODERATE, 2, np.where(ppr > 0, 1, 0)))
    return np.where(np.nan_to_num(ice) >= ice_max, 0, cls) if ice is not None else cls


def open_sea(sea, min_cells):
    lab, n = ndimage.label(sea)
    if not n:
        return sea
    sizes = ndimage.sum(sea, lab, range(1, n + 1))
    return np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_cells])


def _lead(h): return "." if h == 0 else ".%d HOUR FORECAST " % h


def fog_lines(fields, sea, grid, wrules, hr):
    lines, areas = [], []
    for h in HOURS:
        f = fields.get(h)
        if not f or f.get("vis") is None:
            continue
        m = clean(np.nan_to_num(f["vis"], nan=1e9) < hr.fog_vis_m, sea, wrules, hr.fog_min_cells)
        if m.any():
            p = describe_parts(m, sea, grid, [], wrules, max_parts=hr.max_parts)
            head = "DENSE FOG. VSBY OCCASIONALLY LESS THAN 1 NM" if not lines else "DENSE FOG"
            lines.append("%s%s %s." % (_lead(h), head, p["text"]))
            areas.append(dict(hour=h, kind="fog", level="dense", text=p["text"], mask=p["mask"]))
    return lines, areas


def spray_lines(fields, sea, grid, wrules, hr):
    lines, areas, heavy = [], [], False
    for h in HOURS:
        f = fields.get(h)
        if not f or any(f.get(k) is None for k in ("t2", "sst", "wind")):
            continue
        cls = np.where(np.nan_to_num(f["sst"], nan=-99.0) < hr.sst_min, 0,
                       spray_class(f["wind"], f["t2"], f["sst"], f.get("ice"), hr.ice_max))
        anyc = clean(cls >= 1, sea, wrules, hr.spray_min_cells)
        if not anyc.any():
            continue
        hv = clean(cls >= 3, sea, wrules, hr.spray_min_cells) & anyc
        p = describe_parts(hv if hv.any() else anyc, sea, grid, [], wrules, max_parts=hr.max_parts)
        word = "MODERATE TO HEAVY" if hv.any() else ("LIGHT TO MODERATE" if (cls[anyc] >= 2).any() else "LIGHT")
        text = "%s%s FREEZING SPRAY %s." % (_lead(h), word, p["text"])
        areas.append(dict(hour=h, kind="spray", level="heavy" if hv.any() else "light", text=p["text"], mask=p["mask"]))
        if hv.any():
            heavy = True
            rest = anyc & ~p["mask"]
            if clean(rest, sea, wrules, hr.spray_min_cells).any():
                q = describe_parts(anyc, sea, grid, [], wrules, max_parts=hr.max_parts)
                if q["text"] != p["text"]:
                    w = "LIGHT TO MODERATE" if (cls[rest] >= 2).any() else "LIGHT"
                    text += " ELSEWHERE %s FREEZING SPRAY %s." % (w, q["text"])
                    areas.append(dict(hour=h, kind="spray", level="light", text=q["text"], mask=q["mask"] & ~p["mask"]))
        lines.append(text)
    return lines, areas, heavy


def hazard_text(fields, sea, grid, wrules, hr=None):
    hr = hr or HazardRules()
    sea = open_sea(sea, hr.lake_cells)
    fog, fog_a = fog_lines(fields, sea, grid, wrules, hr)
    spray, spray_a, heavy = spray_lines(fields, sea, grid, wrules, hr)
    warn = "...HEAVY FREEZING SPRAY WARNING...\n" + "\n".join(spray) if spray and heavy else ""
    syn = (["\n".join(fog)] if fog else []) + (["\n".join(spray)] if spray and not heavy else [])
    return warn, syn, fog_a + spray_a
