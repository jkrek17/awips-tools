#!/usr/bin/env python3
"""Checks for GFE/procedures/NBM_Wx.py against a fake GFE.

    python3 test_nbm_wx.py
"""
import os
import sys
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(REPO, "tests", "blend_wind_gust_wave_pmsl"))

import gfe_fakes  # noqa: E402

SS = gfe_fakes.install()
sys.modules.setdefault("WxMethods", types.ModuleType("WxMethods"))
try:
    import tkinter as _tk
    _tk.LabelFrame  # noqa: B018
except (ImportError, AttributeError):  # no real Tk here: the GUI module is not under test
    sys.modules["gui"] = types.ModuleType("gui")
import NBM_Wx as N  # noqa: E402

FAILURES = []
SHAPE = (4, 6)


def check(label, condition, detail=""):
    print("  %s %s%s" % ("ok  " if condition else "FAIL", label, "" if condition else " " + str(detail)))
    if not condition:
        FAILURES.append(label)


def key_at(codes, keys, i, j):
    return keys[codes[i, j]]


print("defaults")
cfg = N._get_nbm_default_cfg()
th = tuple(int(cfg[k]) for k in N._TSTM_TIERS)
check("code thunder defaults equal the NBM 6-h tuned set", th == N.TSTM_THRESHOLDS_BY_SOURCE[N.DEFAULT_TSTM_SOURCE], th)
ranges = {"tstm_isolated": (5, 30), "tstm_scattered": (5, 50), "tstm_numerous": (10, 75), "tstm_widespread": (15, 90)}
for src, vals in N.TSTM_THRESHOLDS_BY_SOURCE.items():
    ok = all(lo <= v <= hi and v % 5 == 0 for v, (lo, hi) in zip(vals, ranges.values()))
    check(f"preset '{src}' fits the slider ranges in steps of 5", ok, vals)
    check(f"preset '{src}' strictly increasing", list(vals) == sorted(set(vals)), vals)

print("combine_thunder")
a = np.full(SHAPE, 20.0)
b = np.full(SHAPE, 30.0)
p6 = np.full(SHAPE, 40.0)
v, how = N.combine_thunder(a, b, p6, N.TSTM_NBM6)
check("NBM 6-h source uses TstmPrb6", np.allclose(v, 40) and how == "TstmPrb6", how)
v, how = N.combine_thunder(a, b, None, N.TSTM_NBM6)
check("missing TstmPrb6 falls back to the higher 3-h chance", np.allclose(v, 30), how)
v, _ = N.combine_thunder(a, b, p6, N.TSTM_MAX3)
check("higher of two 3-h", np.allclose(v, 30))
v, _ = N.combine_thunder(a, b, p6, N.TSTM_EITHER3)
check("either 3-h = 1-(1-.2)(1-.3) = 44%", np.allclose(v, 44))
v, how = N.combine_thunder(None, b, None, N.TSTM_MAX3)
check("one half only", np.allclose(v, 30) and "one" in how, how)
v, how = N.combine_thunder(None, None, None, N.TSTM_MAX3)
check("nothing -> None", v is None)

print("classify_period")
pop = np.array([[0, 20, 30, 60, 80, 80]] * 4, float)
tstm = np.array([[0, 0, 0, 0, 0, 0], [10, 15, 25, 40, 55, 60], [0, 0, 0, 0, 0, 0], [16, 16, 16, 16, 16, 16]], float)
qpf = np.array([[0, 0.1, 0.3, 0.6, 0.6, 0.6]] * 4, float)
temp = np.full(SHAPE, 50.0)
temp[3, :] = 30.0
codes, keys = N.classify_period(pop, tstm, qpf, temp, cfg)
check("no pop no thunder -> no weather", key_at(codes, keys, 0, 0) == N.NO_WX)
check("PoP 20 light -> SChc R-", key_at(codes, keys, 0, 1) == "SChc:R:-:<NoVis>:")
check("PoP 30 qpf .3 -> Chc Rm", key_at(codes, keys, 0, 2) == "Chc:R:m:<NoVis>:")
check("PoP 60 qpf .6 -> Lkly R+", key_at(codes, keys, 0, 3) == "Lkly:R:+:<NoVis>:")
check("PoP 80 -> Def R+", key_at(codes, keys, 0, 4) == "Def:R:+:<NoVis>:")
check("thunder 10 (< Iso 15) leaves no weather", key_at(codes, keys, 1, 0) == N.NO_WX)
check("thunder 15 -> Iso showers and tstms", key_at(codes, keys, 1, 1) == "Iso:RW:-:<NoVis>:^Iso:T:<NoInten>:<NoVis>:",
      key_at(codes, keys, 1, 1))
check("thunder 25 -> Sct", key_at(codes, keys, 1, 2).endswith("Sct:T:<NoInten>:<NoVis>:"), key_at(codes, keys, 1, 2))
check("thunder 40 -> Num", key_at(codes, keys, 1, 3).startswith("Num:RW:+"), key_at(codes, keys, 1, 3))
check("thunder 55 -> Wide", "Wide:T:" in key_at(codes, keys, 1, 4))
check("thunder 60 -> Wide", "Wide:T:" in key_at(codes, keys, 1, 5))
check("no '+' on T by default even with heavy QPF", "T:+" not in key_at(codes, keys, 1, 5))
check("cold thunder gets snow showers", key_at(codes, keys, 3, 1).startswith("Iso:SW:"), key_at(codes, keys, 3, 1))

codes, keys = N.classify_period(pop, tstm, qpf, temp, cfg, t_with_rw=False, thunder_plus=True)
check("T alone when showers switch off", key_at(codes, keys, 1, 1) == "Iso:T:<NoInten>:<NoVis>:")
check("'+' on T when switched on and QPF heavy", key_at(codes, keys, 1, 5) == "Wide:T:+:<NoVis>:", key_at(codes, keys, 1, 5))

codes, keys = N.classify_period(pop, tstm, qpf, temp, cfg, convective_rain=True)
check("rain as showers: SChc -> Iso RW", key_at(codes, keys, 0, 1) == "Iso:RW:-:<NoVis>:")
check("rain as showers: Def -> Wide RW", key_at(codes, keys, 0, 4) == "Wide:RW:+:<NoVis>:")

t35 = np.full(SHAPE, 34.0)
codes, keys = N.classify_period(pop, None, qpf, t35, cfg, snow_temp_f=35)
check("snow cutoff 35 F turns 34 F into snow", key_at(codes, keys, 0, 1) == "SChc:S:-:<NoVis>:")
codes, keys = N.classify_period(pop, None, qpf, t35, cfg)
check("default cutoff 32 F keeps 34 F as rain", key_at(codes, keys, 0, 1) == "SChc:R:-:<NoVis>:")

active = np.zeros(SHAPE, bool)
active[0, :3] = True
codes, keys = N.classify_period(pop, tstm, qpf, temp, cfg, active=active)
check("outside edit area -> -1", codes[2, 2] == -1 and codes[0, 1] >= 0)

print("rain type and snow masks")
codes, keys = N.classify_period(pop, None, qpf, temp, cfg, shower_mask=np.array([[True] * 3 + [False] * 3] * 4))
check("shower mask: showers on its side", key_at(codes, keys, 0, 1) == "Iso:RW:-:<NoVis>:", key_at(codes, keys, 0, 1))
check("shower mask: steady on the other", key_at(codes, keys, 0, 4) == "Def:R:+:<NoVis>:", key_at(codes, keys, 0, 4))
codes, keys = N.classify_period(pop, None, qpf, temp, cfg, shower_mask=False)
check("plain False = steady everywhere", key_at(codes, keys, 0, 1) == "SChc:R:-:<NoVis>:")
codes, keys = N.classify_period(pop, None, qpf, temp, cfg, snow_mask=np.ones(SHAPE, bool))
check("snow mask overrides temperature", key_at(codes, keys, 0, 1) == "SChc:S:-:<NoVis>:")
tw = N.wet_bulb_f(np.array([68.0]), np.array([49.0]))  # 20 C at ~50% RH -> Stull 13.7 C = 56.7 F
check("wet-bulb 20 C / 50% RH ~ 56.7 F", abs(tw[0] - 56.7) < 1.0, tw)
tw = N.wet_bulb_f(np.array([36.0]), np.array([20.0]))
check("dry 36 F air wet-bulbs below 34 F (snow)", tw[0] <= 34.0, tw)
tw = N.wet_bulb_f(np.array([40.0]), np.array([40.0]))
check("saturated: wet-bulb = temperature", abs(tw[0] - 40.0) < 0.6, tw)

print("despeck_codes")
c = np.zeros((10, 10), int)
c[2:4, 2:4] = 1          # 4-cell speck
c[5:10, 5:10] = 2        # 25-cell patch
c[0, 9] = -1             # outside edit area
d = N.despeck_codes(c, 9)
check("speck smaller than min folds into surroundings", (d[2:4, 2:4] == 0).all())
check("patch at least min stays", (d[5:10, 5:10] == 2).all())
check("outside edit area untouched", d[0, 9] == -1)
check("0 = off", (N.despeck_codes(c, 0) == c).all())
act = np.ones((10, 10), bool); act[2:4, 2:4] = False
check("points outside active never change", (N.despeck_codes(c, 9, act)[2:4, 2:4] == 1).all())

print("add_fog")
codes, keys = N.classify_period(pop, None, qpf, temp, cfg)
fog = np.zeros(SHAPE, bool)
fog[0, 0] = fog[0, 1] = True
c2, k2 = N.add_fog(codes, keys, fog)
check("fog alone", key_at(c2, k2, 0, 0) == N.FOG_KEY)
check("fog joined with rain", key_at(c2, k2, 0, 1) == "SChc:R:-:<NoVis>:^" + N.FOG_KEY)
check("no fog elsewhere", key_at(c2, k2, 1, 1) == "SChc:R:-:<NoVis>:")

print("procedure on a fake GFE (one 6-h period)")
P = gfe_fakes.TimeRange
T0 = 6 * 3600
calls = []
grids = {"PoP6": np.full(SS.shape, 80.0), "QPF": np.full(SS.shape, 0.3), "Temperature": np.full(SS.shape, 60.0),
         "TstmPrb3": np.zeros(SS.shape), "TstmPrb6": np.full(SS.shape, 33.0), "Visibility": np.full(SS.shape, 5.0),
         "SST": np.full(SS.shape, 62.0), "Dewpoint": np.full(SS.shape, 55.0)}
grids["Visibility"][0, 0] = 0.5


def fake_get_grid(smart, alias, element, level, tr, **kw):
    calls.append((element, tr.startTime().unixTime(), tr.endTime().unixTime()))
    return grids.get(element)


N.grid_fetch = types.SimpleNamespace(get_grid=fake_get_grid)


class FakeProc(N.Procedure):
    def getIndex(self, key, keys):
        if key not in keys:
            keys.append(key)
        return keys.index(key)

    def getActiveEditArea(self):
        return None

    def getGridShape(self):
        return SS.shape

    def _show_results_popup(self):
        pass


proc = FakeProc(None)
var = {"tstm_source": N.TSTM_NBM6, "smoothing": 0}
proc.execute(None, P(gfe_fakes.AbsTime(T0 - 3600), gfe_fakes.AbsTime(T0 + 7 * 3600)), var)
wx = [c for c in proc.created if c[1] == "Wx"]
vis = [c for c in proc.created if c[1] == "Visibility"]
check("one 6-h Wx grid written", len(wx) == 1, [c[4] for c in wx])
if wx:
    tr = wx[0][4]
    check("Wx grid spans 06-12Z", (tr.startTime().unixTime(), tr.endTime().unixTime()) == (T0, T0 + 6 * 3600), tr)
    g, keys = wx[0][3]
    check("Wx written as int8", g.dtype == np.int8)
    check("TstmPrb6 33% -> Num showers and tstms",
          keys[g[5, 5]] == "Num:RW:m:<NoVis>:^Num:T:<NoInten>:<NoVis>:", keys[g[5, 5]])
    check("visibility 0.5 nm -> fog joined", keys[g[0, 0]].endswith("^" + N.FOG_KEY), keys[g[0, 0]])
check("two 3-h Visibility grids written", len(vis) == 2)
pop_calls = [c for c in calls if c[0] == "PoP6"]
check("PoP6 fetched 6 h later (shift on)", pop_calls and pop_calls[0][1] == T0 + 6 * 3600, pop_calls)
check("TstmPrb3 halves fetched 06-09 and 09-12",
      {(c[1], c[2]) for c in calls if c[0] == "TstmPrb3"} == {(T0, T0 + 3 * 3600), (T0 + 3 * 3600, T0 + 6 * 3600)})
check("no warnings on a clean run", not proc._had_issues, proc.output_log)

print("missing TstmPrb6 warns and falls back")
grids.pop("TstmPrb6")
grids["TstmPrb3"] = np.full(SS.shape, 16.0)
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)), var)
wx = [c for c in proc.created if c[1] == "Wx"]
check("still writes the grid", len(wx) == 1)
check("warned about TstmPrb6", proc._had_issues and any("TstmPrb6" in m for m in proc.output_log))
if wx:
    g, keys = wx[0][3]
    check("fallback uses the 3-h thresholds: 16% -> Sct (would be Iso on the 6-h set)", "Sct:T:" in keys[g[5, 5]], keys[g[5, 5]])

print("defaults are the study pick")
check("default source is either 3-h window", N.DEFAULT_TSTM_SOURCE == N.TSTM_EITHER3)
check("default spread is a 5-cell neighbourhood max",
      N.TSTM_PRESETS[N.TSTM_EITHER3][1] == N.SPREAD_NMAX and N.DEFAULT_NEIGHBOURHOOD_CELLS == 5)

print("spread_thunder")
x = np.zeros((7, 7))
x[3, 3] = 50.0
m = N.spread_thunder(x, N.SPREAD_NMAX, 5)
check("neighbourhood max widens a core to 5x5", (m == 50).sum() == 25 and m.max() == 50)
check("nothing leaves it alone", np.array_equal(N.spread_thunder(x, N.SPREAD_NONE, 5), x))

print("has_fog_key")
check("plain fog", N.has_fog_key("Patchy:F:<NoInten>:<NoVis>:"))
check("freezing fog is not plain fog", not N.has_fog_key("Patchy:ZF:<NoInten>:<NoVis>:"))
check("fog in a joined key", N.has_fog_key("SChc:R:-:<NoVis>:^Patchy:F:<NoInten>:<NoVis>:"))

print("selection shorter than a 6-h block writes nothing")
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0 + 3600), gfe_fakes.AbsTime(T0 + 5 * 3600)), var)
check("nothing written", not proc.created)
check("warned", proc._had_issues)

print("Enhance keeps two different existing 3-h grids")
grids["TstmPrb3"] = np.zeros(SS.shape)
grids["PoP6"] = np.zeros(SS.shape)
grids["PoP6"][2, 2] = 80.0
grids["Visibility"] = np.full(SS.shape, 5.0)
k1 = [N.NO_WX, "Chc:R:-:<NoVis>:"]
k2 = [N.NO_WX, "Lkly:S:-:<NoVis>:"]
v1 = np.zeros(SS.shape, np.int8); v1[0, 1] = 1
v2 = np.zeros(SS.shape, np.int8); v2[0, 1] = 1
tra = P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 3 * 3600))
trb = P(gfe_fakes.AbsTime(T0 + 3 * 3600), gfe_fakes.AbsTime(T0 + 6 * 3600))
SS.store[("Fcst", "Wx", "SFC")] = {"units": "", "grids": [(tra, (v1, k1)), (trb, (v2, k2))]}
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)),
             dict(var, build_mode="Enhance Existing", min_patch_cells=0))
wx = [c for c in proc.created if c[1] == "Wx"]
check("two Wx grids written, one per existing grid", len(wx) == 2, [c[4] for c in wx])
if len(wx) == 2:
    (g1, kk1), (g2, kk2) = wx[0][3], wx[1][3]
    check("first half keeps its rain", kk1[g1[0, 1]] == "Chc:R:-:<NoVis>:", kk1[g1[0, 1]])
    check("second half keeps its snow", kk2[g2[0, 1]] == "Lkly:S:-:<NoVis>:", kk2[g2[0, 1]])
    check("NBM rain added in both halves", kk1[g1[2, 2]].startswith("Def:R") and kk2[g2[2, 2]].startswith("Def:R"))
del SS.store[("Fcst", "Wx", "SFC")]

print("rain by air mass on a fake GFE")
grids["PoP6"] = np.full(SS.shape, 80.0)
grids["SST"] = np.full(SS.shape, 62.0)
grids["SST"][:, : SS.shape[1] // 2] = 75.0   # west half: sea 15 F warmer than the 60 F air
grids["Dewpoint"] = np.full(SS.shape, 55.0)
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)), var)
wx = [c for c in proc.created if c[1] == "Wx"]
if wx:
    g, keys = wx[0][3]
    check("warm sea under the air -> showers", keys[g[5, 1]].startswith("Wide:RW:"), keys[g[5, 1]])
    check("small sea-air difference -> steady rain", keys[g[5, -2]].startswith("Def:R:"), keys[g[5, -2]])
grids["SST"] = np.full(SS.shape, 300.0)   # Kelvin: 80 F, 20 F above the air
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)), var)
g, keys = [c for c in proc.created if c[1] == "Wx"][0][3]
check("SST in Kelvin is converted", keys[g[5, 5]].startswith("Wide:RW:"), keys[g[5, 5]])
grids.pop("SST")
grids.pop("Dewpoint")
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)), var)
g, keys = [c for c in proc.created if c[1] == "Wx"][0][3]
check("no SST -> steady rain", keys[g[5, 5]].startswith("Def:R:"), keys[g[5, 5]])
check("no SST -> one warning naming SST", sum("SST" in m for m in proc.output_log) == 1)
check("no dewpoint -> one warning naming it", sum("Dewpoint" in m for m in proc.output_log) == 1)
proc = FakeProc(None)
proc.execute(None, P(gfe_fakes.AbsTime(T0), gfe_fakes.AbsTime(T0 + 6 * 3600)), dict(var, convective_rain=True))
g, keys = [c for c in proc.created if c[1] == "Wx"][0][3]
check("old convective_rain switch still means showers everywhere", keys[g[5, 5]].startswith("Wide:RW:"), keys[g[5, 5]])

print()
print("FAILED: %d" % len(FAILURES) if FAILURES else "all passed")
sys.exit(1 if FAILURES else 0)
