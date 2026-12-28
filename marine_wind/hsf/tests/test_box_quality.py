"""HSF writer box-drawing and text-quality tests:
  - land/boundary overhang tightening (no leaking outside 180W or over land)
  - non-saturating score trims long thin tails instead of bloating the box
  - connected L-shaped regions split cleanly into two disjoint boxes
  - collinear 3-point lines simplify to 2-point lines
  - stray 1-cell specks do not stretch warning boxes
  - hand-off synopsis motion is capped at max_handoff_kt (no 70-90 kt jumps)
  - seas lower bound reflects wind cells inside the box, not calm corners

    python3 marine_wind/hsf/tests/test_box_quality.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from writer import Grid, Rules, areas_for_time, best_box, best_line, describe_parts, write_product  # noqa: E402

FAIL = []


def check(name, ok, got=None):
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else "  %s" % (got,)))
    if not ok:
        FAIL.append(name)


lats = 66.0 - 0.25 * np.arange(145)       # 66N..30N
lons = 170.0 + 0.25 * np.arange(241)      # 170E..130W
grid = Grid(lats, lons)
LAT, LON = grid.LAT, grid.LON
R = Rules()

# 1. Boundary overhang tightening: sea only east of 180W south of 50N (slanted boundary north of 50N).
#    Region has a tiny protrusion at 50.5N 177E that gets trimmed out, leaving 46N-50N east of 180W.
#    Box must read BETWEEN 170W AND 180W, never leaking to 177E.
sea_pac = (LON >= 180.0) | ((LAT > 50.0) & (LON >= 175.0))
reg1 = ((LAT >= 46.0) & (LAT <= 50.0) & (LON >= 180.0) & (LON <= 190.0)) | \
       ((LAT >= 50.25) & (LAT <= 50.5) & (LON >= 177.0) & (LON <= 178.0))
b1 = best_box(reg1 & sea_pac, sea_pac, grid, R)
check("boundary tightening drops overhang west of 180W",
      b1["text"] == "FROM 46N TO 50N BETWEEN 170W AND 180W", b1["text"])

# 2. Connected L-shape splits into 2 tight boxes instead of 1 bloated rectangle
sea_all = np.ones(LAT.shape, bool)
l_shape = (((LAT >= 40.0) & (LAT <= 55.0) & (LON >= 190.0) & (LON <= 195.0)) |
           ((LAT >= 40.0) & (LAT <= 45.0) & (LON >= 190.0) & (LON <= 210.0)))
p2 = describe_parts(l_shape, sea_all, grid, [], R)
check("connected L-shape splits into 2 boxes", "...AND " in p2["text"] and p2["extra"] < 0.15, (p2["text"], p2["extra"]))

# 3. Clean rectangle stays 1 box
rect = (LAT >= 42.0) & (LAT <= 48.0) & (LON >= 195.0) & (LON <= 205.0)
p3 = describe_parts(rect, sea_all, grid, [], R)
check("clean rectangle stays a single box", p3["text"] == "FROM 42N TO 48N BETWEEN 155W AND 165W", p3["text"])

# 4. Collinear diagonal band simplifies to a 2-point line
diag = (np.abs((LAT - 40.0) - (LON - 200.0)) <= 1.2) & (LAT >= 40.0) & (LAT <= 50.0)
ln4 = best_line(diag, sea_all, grid, R)
check("collinear diagonal simplifies to 2-point line",
      ln4 is not None and ln4["text"].count(" TO ") == 1, ln4 and ln4["text"])

# 5. Stray 1-cell storm speck does not stretch the storm core box
wind5 = np.full(LAT.shape, 20.0)
wind5[(LAT >= 45.0) & (LAT <= 50.0) & (LON >= 195.0) & (LON <= 205.0)] = 35.0
wind5[(LAT >= 46.0) & (LAT <= 49.0) & (LON >= 198.0) & (LON <= 202.0)] = 50.0
wind5[grid.cell(45.25, 195.25)] = 50.0   # isolated 1-cell speck far from core
hs5 = np.where((LAT >= 46.0) & (LAT <= 49.0) & (LON >= 198.0) & (LON <= 202.0), 8.0, 2.5)
sys5 = areas_for_time(wind5, hs5, sea_all, grid, [(48.0, 200.0, 975, None, 1)], R)
storm_tier = sys5[0]["tiers"][0]
check("stray 1-cell speck excluded from storm box",
      "165W" not in storm_tier.phrase["text"] and storm_tier.wind == (35, 50), storm_tier.phrase["text"])
check("seas lower bound not dragged down to 2.5 m by calm water outside storm core",
      storm_tier.seas is not None and (storm_tier.seas[0] is None or storm_tier.seas[0] >= 7.0), storm_tier.seas)

# 6. Hand-off synopsis motion is capped (no 90 kt jump to a distant low)
def bowl(la, lo, depth, size=3.0):
    return depth * np.exp(-(((LAT - la) / size) ** 2 + ((LON - lo) * np.cos(np.radians(la)) / size) ** 2))


fields = {}
for h in range(0, 49, 6):
    msl = np.full(LAT.shape, 1016.0)
    if h == 0:
        msl -= bowl(60.0, 226.0, 15.0)   # 60N134W 1001 mb at 0 h only
    else:
        msl -= bowl(64.0, 209.0, 31.0)   # 64N151W 985 mb (~520 nm away!) at 6 h+
    w = np.full(LAT.shape, 10.0)
    w[(LAT >= 55.0) & (LAT <= 61.0) & (LON >= 210.0) & (LON <= 225.0)] = 36.0
    fields[h] = dict(wind=w, msl=msl, hs=np.full(LAT.shape, 4.0))
warn6, _, _ = write_product(fields, grid, sea_all, R)
check("hand-off motion capped (no 85-90 kt jump)", "90 KT" not in warn6 and "85 KT" not in warn6, warn6)

# 7. Weak inland low (1000 mb, ~250 nm inland) is ignored; coastal storm stays with oceanic low
sea7 = LON <= 220.0   # coast at 140W (220E), land east of 140W
fields7 = {}
for h in range(0, 49, 6):
    msl = np.full(LAT.shape, 1014.0)
    msl -= bowl(45.0, 212.0, 44.0, size=4.0)   # 970 mb oceanic storm at 45N148W
    msl -= bowl(45.0, 226.0, 14.0, size=2.5)   # 1000 mb inland trough at 45N134W (~250 nm inland)
    w = np.full(LAT.shape, 10.0)
    w[(LAT >= 42.0) & (LAT <= 47.0) & (LON >= 216.0) & (LON <= 220.0)] = 50.0  # coastal storm
    fields7[h] = dict(wind=w, msl=msl, hs=np.where(sea7, 5.0, np.nan))
warn7, _, _ = write_product(fields7, grid, sea7, R)
check("weak inland trough ignored; coastal storm stays under deep oceanic low",
      "134W" not in warn7 and "45N148W" in warn7, warn7)

# 8. Small irregular patch stays 1 simple box (no fussy 2-box split on small areas)
small_l = (((LAT >= 55.0) & (LAT <= 57.0) & (LON >= 200.0) & (LON <= 202.0)) |
           ((LAT >= 55.0) & (LAT <= 56.0) & (LON >= 200.0) & (LON <= 204.0)))
p8 = describe_parts(small_l, sea_all, grid, [], R)
check("small L-patch stays a single simple box", "...AND " not in p8["text"], p8["text"])

# 9. Deep oceanic low keeps an intact connected gale patch instead of a weak fringe low slicing it
wind9 = np.full(LAT.shape, 10.0)
wind9[(LAT >= 44.0) & (LAT <= 47.0) & (LON >= 202.0) & (LON <= 208.0)] = 38.0
lows9 = [(48.0, 200.0, 965, None, 1), (45.0, 211.0, 1004, None, 2)]
sys9 = areas_for_time(wind9, np.full(LAT.shape, 5.0), sea_all, grid, lows9, R)
owners9 = [s["low"][4] for s in sys9 if s["low"]]
check("compact gale stays intact under deep low, not sliced by weak 1004 mb fringe low",
      owners9 == [1], owners9)

print("\n%d failed" % len(FAIL) if FAIL else "\nall passed")
sys.exit(1 if FAIL else 0)
