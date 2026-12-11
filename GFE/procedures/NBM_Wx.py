"""
Marine Weather Grid Builder - NBM Oceanic Specification (NBM_Wx).

Builds 6-hour forecast Wx grids from NBM Oceanic guidance:
  - rain/snow coverage from PoP6, intensity from 6-h QPF; by default written as
    showers (RW, Iso..Wide) where the sea is 9 F or more warmer than the air
    (NBM SST minus 2 m temperature) and as steady rain (R, SChc..Def) elsewhere;
    snow where the 2 m wet-bulb (from temperature and dewpoint) is 34 F or lower;
    each falls back, with a warning, when SST or dewpoint is missing;
  - thunderstorm coverage from a 6-h thunder chance (NBM's own TstmPrb6, or the
    two TstmPrb3 halves of the period combined), with rain showers alongside;
  - visibility copied into Fcst Visibility (3-hourly, as NBM posts it) and
    patchy fog in the Wx grid where the period's lowest visibility is below a
    threshold;
  - patches of one weather value smaller than 25 grid cells folded into their
    surroundings (checked on the lightning windows: no loss of thunder catch).

The thunder thresholds are tuned against GOES GLM lightning (marine-research
study 2026-11-29 "NBM thunder coverage": 91 six-hour windows Dec 2025 - Nov 2026,
both basins, lead 18-24 h). Default: the two 3-h chances combined as "either
window" (1-(1-p1)(1-p2)), a 5-cell neighbourhood max, Iso 15 / Sct 25 / Num 40 /
Wide 55. The classification lives in classify_period(), a
plain numpy function, so it can be tested off AWIPS (tests/nbm_wx/).
"""

from __future__ import annotations

import tkinter as tk
import traceback
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import ndimage

try:  # AWIPS-only modules; absent when the classification is tested off AWIPS.
    import SmartScript
    from WxMethods import *  # noqa: F401,F403
    import grid_fetch
    import gui
    import model_aliases  # noqa: F401
    import thresholds  # noqa: F401
    _BASE = SmartScript.SmartScript
except ImportError:  # pragma: no cover - off-AWIPS test path
    SmartScript = grid_fetch = gui = None
    _BASE = object

MenuItems = ["Populate"]
VariableList = []

# Synchronized to match the exact central registry key inside model_aliases.py
MODEL_NAME = "NBMOceanic"

# Confirmed native NBM Oceanic visibility parm name.
VISIBILITY_ELEMENT_NAME = "Visibility"

PERIOD_HOURS = 6

# =============================================================================
# GUI DEFAULTS - everything the parameter window opens with lives here or in
# _get_nbm_default_cfg() below. The code defaults and the window defaults are
# the same numbers (the slider ranges below contain every default).
# =============================================================================
DEFAULT_BUILD_MODE = "Build New (Replace All)"
DEFAULT_POP6_SHIFT_ENABLED = True       # "Shift PoP6 fetch time +6 hours" checkbox
DEFAULT_SHOW_DIAGNOSTICS = False        # "Show diagnostic text" checkbox
DEFAULT_SMOOTHING = 5                   # Gaussian filter sigma-rule slider (sigma = value x 0.5 cells)
DEFAULT_FOG_VIS_THRESHOLD_NM = 3        # Fog threshold: visibility < (NM)
DEFAULT_SNOW_TEMP_F = 32                # Snow where T <= this (F)

# How the 6-h thunder chance is made.
TSTM_NBM6 = "NBM 6-h chance (TstmPrb6)"
TSTM_MAX3 = "Higher of the two 3-h chances"
TSTM_EITHER3 = "Either 3-h window (1-(1-p1)(1-p2))"
DEFAULT_TSTM_SOURCE = TSTM_EITHER3

# Desk switches (Jason 2026-11-29: only showers-with-thunder on by default).
DEFAULT_T_WITH_RW = True        # thunder points read "showers and thunderstorms"
DEFAULT_THUNDER_PLUS = False    # heavy "+" on T from QPF (old behaviour; "+T" reads as severe)
DEFAULT_CONVECTIVE_RAIN = False # rain as RW everywhere (only used when the rain type is "Showers")

# Rain type: steady (R/S with SChc/Chc/Lkly/Def), showers (RW/SW with Iso/Sct/Num/Wide), or by
# air mass - showers where the sea is warmer than the air by at least SHOWER_SEA_AIR_F (the desk's
# SeaMinusAir > +5 C instability rule), steady elsewhere. Needs NBM sea surface temperature.
RAIN_STEADY = "Steady rain/snow"
RAIN_SHOWERS = "Showers everywhere"
RAIN_AIRMASS = "By air mass (showers where sea minus air is large)"
DEFAULT_RAIN_TYPE = RAIN_AIRMASS
DEFAULT_SHOWER_SEA_AIR_F = 9.0      # 5 C
SST_ELEMENT_NAME = "SST"            # NBM Oceanic sea surface temperature (name to confirm on AWIPS)
DEWPOINT_ELEMENT_NAME = "Dewpoint"  # NBM Oceanic 2 m dewpoint (name to confirm on AWIPS)

# Snow: by 2 m temperature (T <= slider) or by wet-bulb from T and Td (Tw <= slider).
SNOW_BY_T = "Temperature"
SNOW_BY_TW = "Wet-bulb (needs dewpoint)"
DEFAULT_SNOW_BY = SNOW_BY_TW
DEFAULT_SNOW_TW_F = 34

# Fold patches of one weather value smaller than this many cells into their surroundings.
# On the lightning windows (study 2026-11-29) 25 cells cut thunder patches by about 40%
# (Atlantic 78 -> 47 per window, Pacific 38 -> 26) with thunder catch and every coverage
# area unchanged to within 0.02.
DEFAULT_MIN_PATCH_CELLS = 25
# What is done to the 6-h thunder chance before classifying.
SPREAD_NMAX = "Neighbourhood max"   # highest chance within N cells (keeps cores, widens them a little)
SPREAD_SMOOTH = "Smooth"            # the smoothing slider below (flattens peaks)
SPREAD_NONE = "None"
DEFAULT_THUNDER_SPREAD = SPREAD_NMAX
DEFAULT_NEIGHBOURHOOD_CELLS = 5     # tuned on NBM's 10 km cells; scale if the GFE grid differs

# Ordered tier keys, used both for GUI construction and for validating that
# thresholds are monotonically increasing within a family before a run.
_POP_TIERS = ("pop_slight_chance", "pop_chance", "pop_likely", "pop_definite")
_TSTM_TIERS = ("tstm_isolated", "tstm_scattered", "tstm_numerous", "tstm_widespread")
_QPF_TIERS = ("qpf_minimum", "qpf_moderate", "qpf_heavy")

# Coverage words used when rain is written as showers (switch above), by PoP tier.
_RW_COVERAGE = {"SChc": "Iso", "Chc": "Sct", "Lkly": "Num", "Def": "Wide"}

NO_WX = "<NoCov>:<NoWx>:<NoInten>:<NoVis>:"
FOG_KEY = "Patchy:F:<NoInten>:<NoVis>:"


def _get_nbm_default_cfg() -> Dict[str, float]:
    return {
        # Stratiform PoP Thresholds (%)
        "pop_slight_chance": 15.0,
        "pop_chance": 25.0,
        "pop_likely": 55.0,
        "pop_definite": 70.0,

        # Convective coverage from the 6-h thunder chance (%). Set so each
        # coverage term covers about as much water as GLM lightning showed
        # (study 2026-11-29); see TSTM_THRESHOLDS_BY_SOURCE.
        "tstm_isolated": 15.0,
        "tstm_scattered": 25.0,
        "tstm_numerous": 40.0,
        "tstm_widespread": 55.0,

        # QPF Intensity Milestones (inches / 6-hr)
        # qpf_minimum is a smoothing/quantization noise floor (values below
        # it are clipped to exactly 0), NOT a gate on whether a point counts
        # as "precip area" - area comes from PoP6/thunder chance alone.
        "qpf_minimum": 0.01,
        "qpf_moderate": 0.25,
        "qpf_heavy": 0.50,
    }


# Tuned thunder settings for each way of making the 6-h chance (study 2026-11-29).
# Choosing a source in the window moves the four thunder sliders and the spread to its set.
# Default (the study's pick under its rule "every coverage word within 0.8-1.25x of the
# lightning area, then best score"): either 3-h window, 5-cell neighbourhood max, 15/25/40/55.
# Held-out weeks (20 windows), area vs lightning Atlantic / Pacific: Iso 0.99 / 1.16,
# Sct 1.06 / 1.08, Num 0.98 / 1.08, Wide 1.04 / 1.11 - against Num 0.41 / 0.28 and
# Wide 0.20 / 0.04 for the old window defaults (5/15/35/55 on the smoothed 3-h chance).
# The other two presets are the closest to that rule for their source.
TSTM_PRESETS = {
    TSTM_EITHER3: ((15, 25, 40, 55), SPREAD_NMAX),
    TSTM_NBM6: ((10, 20, 30, 40), SPREAD_SMOOTH),
    TSTM_MAX3: ((10, 15, 25, 35), SPREAD_SMOOTH),
}
TSTM_THRESHOLDS_BY_SOURCE = {k: v[0] for k, v in TSTM_PRESETS.items()}


def _validate_cfg(cfg: Dict[str, float], log_fn) -> Dict[str, float]:
    """
    Verify that each threshold family is strictly increasing. If the user (via
    GUI sliders) has produced an out-of-order configuration, log a warning and
    fall back to the family's defaults.
    """

    defaults = _get_nbm_default_cfg()
    validated = dict(cfg)

    for family_name, keys in (
        ("PoP6", _POP_TIERS),
        ("Thunder", _TSTM_TIERS),
        ("QPF", _QPF_TIERS),
    ):
        values = [validated[k] for k in keys]
        if values != sorted(values) or len(set(values)) != len(values):
            log_fn(
                f"WARNING: {family_name} thresholds are not strictly increasing "
                f"({dict(zip(keys, values))}). Reverting this family to defaults."
            )
            for k in keys:
                validated[k] = defaults[k]

    return validated


# =============================================================================
# Classification (plain numpy; no AWIPS calls)
# =============================================================================

def combine_thunder(p3a, p3b, p6, source: str) -> Tuple[Optional[np.ndarray], str]:
    """
    The period's 6-h thunder chance (%) and a note on what was used.
    Falls back to the higher 3-h chance when TstmPrb6 is missing, and to the
    one 3-h half available when the other is missing.
    """
    halves = [np.asarray(x, dtype=float) for x in (p3a, p3b) if x is not None]
    if source == TSTM_NBM6 and p6 is not None:
        return np.asarray(p6, dtype=float), "TstmPrb6"
    if not halves:
        if p6 is not None:
            return np.asarray(p6, dtype=float), "TstmPrb6 (no 3-h halves)"
        return None, "no thunder chance"
    if len(halves) == 1:
        return halves[0], "one 3-h half only"
    a, b = halves
    if source == TSTM_EITHER3:
        return 100.0 * (1.0 - (1.0 - a / 100.0) * (1.0 - b / 100.0)), "either 3-h window"
    note = "higher 3-h chance" if source == TSTM_MAX3 else "higher 3-h chance (TstmPrb6 missing)"
    return np.maximum(a, b), note


def wet_bulb_f(temp_f, dewpoint_f) -> np.ndarray:
    """2 m wet-bulb (F) from temperature and dewpoint (F): Stull (2011), RH from Magnus.
    Good to about 1 F for ordinary sea-level air."""
    t = (np.asarray(temp_f, dtype=float) - 32.0) / 1.8
    td = np.minimum((np.asarray(dewpoint_f, dtype=float) - 32.0) / 1.8, t)
    es = lambda x: np.exp(17.625 * x / (243.04 + x))
    rh = np.clip(100.0 * es(td) / es(t), 1.0, 100.0)
    tw = (t * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(t + rh) - np.arctan(rh - 1.676331)
          + 0.00391838 * rh ** 1.5 * np.arctan(0.023101 * rh) - 4.686035)
    return tw * 1.8 + 32.0


def spread_thunder(tstm, how: str, n_cells: int = DEFAULT_NEIGHBOURHOOD_CELLS, smooth=None) -> np.ndarray:
    """Neighbourhood max over n_cells x n_cells, the caller's smoothing, or nothing."""
    tstm = np.asarray(tstm, dtype=float)
    if how == SPREAD_NMAX and n_cells > 1:
        return ndimage.maximum_filter(tstm, size=int(n_cells), mode="nearest")
    if how == SPREAD_SMOOTH and smooth is not None:
        return smooth(tstm)
    return tstm


def classify_period(
    pop: np.ndarray,
    tstm: Optional[np.ndarray],
    qpf_in: np.ndarray,
    temp_f: Optional[np.ndarray],
    cfg: Dict[str, float],
    *,
    active: Optional[np.ndarray] = None,
    t_with_rw: bool = DEFAULT_T_WITH_RW,
    thunder_plus: bool = DEFAULT_THUNDER_PLUS,
    convective_rain: bool = DEFAULT_CONVECTIVE_RAIN,
    snow_temp_f: float = DEFAULT_SNOW_TEMP_F,
    snow_mask: Optional[np.ndarray] = None,
    shower_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, List[str]]:
    """
    One period's Wx as (codes, keys): codes[i, j] indexes keys; keys[0] is no
    weather; code -1 marks points outside `active` (leave as they are).
    Inputs are already smoothed/clipped as the caller wants them.
    """
    shape = np.shape(pop)
    if active is None:
        active = np.ones(shape, dtype=bool)
    codes = np.full(shape, -1, dtype=np.int16)
    codes[active] = 0
    keys: List[str] = [NO_WX]

    def code_for(key: str) -> int:
        if key not in keys:
            keys.append(key)
        return keys.index(key)

    pop = np.asarray(pop, dtype=float)
    qpf_in = np.asarray(qpf_in, dtype=float)
    if snow_mask is not None:
        is_snow = np.asarray(snow_mask, dtype=bool)
    elif temp_f is not None:
        is_snow = np.asarray(temp_f, dtype=float) <= snow_temp_f
    else:
        is_snow = np.zeros(shape, bool)
    if shower_mask is None:
        shower_mask = np.full(shape, bool(convective_rain))
    shower_mask = np.asarray(shower_mask, dtype=bool)

    i_light = qpf_in < cfg["qpf_moderate"]
    i_mod = (qpf_in >= cfg["qpf_moderate"]) & (qpf_in < cfg["qpf_heavy"])
    i_plus = qpf_in >= cfg["qpf_heavy"]
    intensities = ((i_light, "-"), (i_mod, "m"), (i_plus, "+"))

    # Thunder: coverage from the 6-h chance.
    if tstm is not None:
        tstm = np.asarray(tstm, dtype=float)
        has_thunder = (tstm >= cfg["tstm_isolated"]) & active
    else:
        has_thunder = np.zeros(shape, dtype=bool)

    if np.any(has_thunder):
        tiers = (
            (has_thunder & (tstm < cfg["tstm_scattered"]), "Iso"),
            (has_thunder & (tstm >= cfg["tstm_scattered"]) & (tstm < cfg["tstm_numerous"]), "Sct"),
            (has_thunder & (tstm >= cfg["tstm_numerous"]) & (tstm < cfg["tstm_widespread"]), "Num"),
            (has_thunder & (tstm >= cfg["tstm_widespread"]), "Wide"),
        )
        for mask, cov in tiers:
            if not np.any(mask):
                continue
            for i_mask, i_int in intensities:
                m = mask & i_mask
                if not np.any(m):
                    continue
                t_int = "+" if (thunder_plus and i_int == "+") else "<NoInten>"
                t_key = f"{cov}:T:{t_int}:<NoVis>:"
                if t_with_rw:
                    for pmask, ptype in ((m & ~is_snow, "RW"), (m & is_snow, "SW")):
                        if np.any(pmask):
                            codes[pmask] = code_for(f"{cov}:{ptype}:{i_int}:<NoVis>:^{t_key}")
                else:
                    codes[m] = code_for(t_key)

    # Stratiform (or shower) precipitation where there is no thunder.
    stratiform = (pop >= cfg["pop_slight_chance"]) & active & ~has_thunder
    if np.any(stratiform):
        tiers = (
            (stratiform & (pop < cfg["pop_chance"]), "SChc"),
            (stratiform & (pop >= cfg["pop_chance"]) & (pop < cfg["pop_likely"]), "Chc"),
            (stratiform & (pop >= cfg["pop_likely"]) & (pop < cfg["pop_definite"]), "Lkly"),
            (stratiform & (pop >= cfg["pop_definite"]), "Def"),
        )
        for p_mask, p_cov in tiers:
            for i_mask, i_int in intensities:
                m = p_mask & i_mask
                if not np.any(m):
                    continue
                for kind_mask, cov, rain, snow in (
                    (m & shower_mask, _RW_COVERAGE[p_cov], "RW", "SW"),
                    (m & ~shower_mask, p_cov, "R", "S"),
                ):
                    r_mask, s_mask = kind_mask & ~is_snow, kind_mask & is_snow
                    if np.any(r_mask):
                        codes[r_mask] = code_for(f"{cov}:{rain}:{i_int}:<NoVis>:")
                    if np.any(s_mask):
                        codes[s_mask] = code_for(f"{cov}:{snow}:{i_int}:<NoVis>:")

    return codes, keys


def has_fog_key(key: str) -> bool:
    """True when any part of a Wx key is plain fog (type F; not ZF, IF or BF)."""
    return any(len(sub.split(":")) > 1 and sub.split(":")[1] == "F" for sub in key.split("^"))


def despeck_codes(codes: np.ndarray, min_cells: int, active: Optional[np.ndarray] = None,
                  passes: int = 2) -> np.ndarray:
    """
    Fold every patch of one weather value smaller than `min_cells` (8-connected) into the
    value that surrounds it most (the 1-cell ring, inside `active`). Points outside
    `active` and codes < 0 are left alone. Works on any integer code grid.
    """
    out = np.array(codes, copy=True)
    if min_cells <= 1:
        return out
    if active is None:
        active = np.ones(out.shape, dtype=bool)
    active = active & (out >= 0)
    eight = np.ones((3, 3), dtype=bool)
    for _ in range(passes):
        changed = False
        for code in np.unique(out[active]):
            lab, n = ndimage.label((out == code) & active, structure=eight)
            if n == 0:
                continue
            sizes = np.bincount(lab.ravel())
            boxes = ndimage.find_objects(lab)
            for idx in np.nonzero(sizes[1:] < min_cells)[0] + 1:
                sl = boxes[idx - 1]
                # grow the bounding box by one cell for the ring
                sl = tuple(slice(max(s.start - 1, 0), s.stop + 1) for s in sl)
                blob = lab[sl] == idx
                ring = ndimage.binary_dilation(blob, structure=eight) & ~blob & active[sl]
                if not ring.any():
                    continue
                vals, counts = np.unique(out[sl][ring], return_counts=True)
                new = vals[np.argmax(counts)]
                if new != code:
                    out[sl][blob] = new
                    changed = True
        if not changed:
            break
    return out


def add_fog(codes: np.ndarray, keys: List[str], has_fog: np.ndarray) -> Tuple[np.ndarray, List[str]]:
    """Patchy fog where `has_fog`: alone where there is no other weather, joined with "^" otherwise."""
    codes = codes.copy()
    keys = list(keys)
    if not np.any(has_fog):
        return codes, keys
    for code in np.unique(codes[has_fog]):
        code = int(code)
        if code < 0:
            continue
        key = keys[code]
        if has_fog_key(key):
            continue
        new_key = FOG_KEY if key == NO_WX else f"{key}^{FOG_KEY}"
        if new_key not in keys:
            keys.append(new_key)
        codes[(codes == code) & has_fog] = keys.index(new_key)
    return codes, keys


# =============================================================================
# GUI
# =============================================================================

class MarineWeatherGUI:
    """GUI designed for NBM Oceanic weather grid builder parameterization."""

    def __init__(self, master, callback):
        self.master = master
        self.callback = callback
        self.master.title("NBM Oceanic Grid Builder")
        self.master.geometry("660x760")
        self.master.minsize(520, 360)
        self.master.resizable(True, True)
        self._build_ui()

    def _build_ui(self):
        # Button bar packed first, directly on the window, so Run/Cancel are
        # always reachable; everything else scrolls.
        self.button_frame = gui.ButtonFrame(
            self.master, run_text="Process NBM Grids", run_command=self._run,
            cancel_command=self._cancel, run_color="lightgreen",
        )
        self.button_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=15, pady=(5, 15))

        scroll_container = tk.Frame(self.master)
        scroll_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(15, 0))

        canvas = tk.Canvas(scroll_container, highlightthickness=0)
        scrollbar = tk.Scrollbar(scroll_container, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        main = tk.Frame(canvas)
        main_window = canvas.create_window((0, 0), window=main, anchor="nw")
        main.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(main_window, width=e.width))

        def _on_mousewheel(event):
            if getattr(event, "delta", 0):
                canvas.yview_scroll(int(-event.delta / 120), "units")
            else:
                canvas.yview_scroll(-1 if event.num == 4 else 1, "units")

        canvas.bind("<Enter>", lambda _e: (
            canvas.bind_all("<MouseWheel>", _on_mousewheel),
            canvas.bind_all("<Button-4>", _on_mousewheel),
            canvas.bind_all("<Button-5>", _on_mousewheel),
        ))
        canvas.bind("<Leave>", lambda _e: (
            canvas.unbind_all("<MouseWheel>"),
            canvas.unbind_all("<Button-4>"),
            canvas.unbind_all("<Button-5>"),
        ))

        main.configure(padx=15, pady=15)

        tk.Label(main, text="NBM Oceanic Grid Builder", font=("Arial", 16, "bold")).pack(pady=(0, 5))
        tk.Label(main, text="Builds 6-hour Wx grids from NBMOceanic (PoP6 • thunder chance • QPF 6-hr)",
                 font=("Arial", 10, "italic"), fg="navy").pack(pady=(0, 15))

        mode_frame = tk.LabelFrame(main, text="Execution Mode", padx=15, pady=10)
        mode_frame.pack(fill=tk.X, pady=(0, 10))
        self.build_mode_group = gui.RadioGroup(
            mode_frame,
            options=[
                ("Build New (Replace All)", "Build New (Replace All)"),
                ("Enhance Existing", "Enhance Existing"),
            ],
            default=DEFAULT_BUILD_MODE,
        )
        self.build_mode_group.pack(anchor=tk.W)

        align_frame = tk.LabelFrame(main, text="Data Alignment", padx=15, pady=10)
        align_frame.pack(fill=tk.X, pady=(0, 10))
        self.pop6_shift_var = tk.BooleanVar(value=DEFAULT_POP6_SHIFT_ENABLED)
        tk.Checkbutton(
            align_frame,
            text="Shift PoP6 fetch time +6 hours (aligns PoP6 with QPF/other grids)",
            variable=self.pop6_shift_var,
        ).pack(anchor=tk.W)
        tk.Label(
            align_frame,
            text="PoP6 grids have been observed labeled 6 hours ahead of the period they actually "
                 "apply to. Leave this checked unless you've confirmed the offset is gone.",
            font=("Arial", 9), fg="gray", wraplength=540, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        diag_frame = tk.LabelFrame(main, text="Diagnostics", padx=15, pady=10)
        diag_frame.pack(fill=tk.X, pady=(0, 10))
        self.show_diagnostics_var = tk.BooleanVar(value=DEFAULT_SHOW_DIAGNOSTICS)
        tk.Checkbutton(
            diag_frame,
            text="Show diagnostic text in the results log (grid stats, thresholds, coverage counts)",
            variable=self.show_diagnostics_var,
        ).pack(anchor=tk.W)

        defaults = _get_nbm_default_cfg()

        # Thunderstorms
        tstm_frame = tk.LabelFrame(main, text="Thunderstorms - 6-h chance (%)", padx=15, pady=10)
        tstm_frame.pack(fill=tk.X, pady=(0, 10))
        tk.Label(tstm_frame, text="6-h thunder chance from:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.tstm_source_var = tk.StringVar(value=DEFAULT_TSTM_SOURCE)
        for src in (TSTM_NBM6, TSTM_MAX3, TSTM_EITHER3):
            tk.Radiobutton(tstm_frame, text=src, variable=self.tstm_source_var, value=src,
                           command=self._apply_source_preset).pack(anchor=tk.W)
        tk.Label(
            tstm_frame,
            text="Thresholds below are set so each coverage word covers about as much water as "
                 "GOES lightning showed (91 six-hour windows, Dec 2025 - Nov 2026). Choosing a "
                 "source moves them to that source's tuned set.",
            font=("Arial", 9), fg="gray", wraplength=540, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(2, 6))

        self.tstm_isolated_slider = gui.ThresholdSlider(
            tstm_frame, label="Isolated (Iso) ≥", min_value=5, max_value=30,
            default=int(defaults["tstm_isolated"]), resolution=5, var_type=int,
        )
        self.tstm_isolated_slider.pack(fill=tk.X)
        self.tstm_sct_slider = gui.ThresholdSlider(
            tstm_frame, label="Scattered (Sct) ≥", min_value=5, max_value=50,
            default=int(defaults["tstm_scattered"]), resolution=5, var_type=int,
        )
        self.tstm_sct_slider.pack(fill=tk.X, pady=(5, 0))
        self.tstm_num_slider = gui.ThresholdSlider(
            tstm_frame, label="Numerous (Num) ≥", min_value=10, max_value=75,
            default=int(defaults["tstm_numerous"]), resolution=5, var_type=int,
        )
        self.tstm_num_slider.pack(fill=tk.X, pady=(5, 0))
        self.tstm_widespread_slider = gui.ThresholdSlider(
            tstm_frame, label="Widespread (Wide) ≥", min_value=15, max_value=90,
            default=int(defaults["tstm_widespread"]), resolution=5, var_type=int,
        )
        self.tstm_widespread_slider.pack(fill=tk.X, pady=(5, 0))

        tk.Label(tstm_frame, text="Before classifying, the thunder chance gets:",
                 font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(6, 0))
        self.thunder_spread_var = tk.StringVar(value=TSTM_PRESETS[DEFAULT_TSTM_SOURCE][1])
        for value, label in ((SPREAD_NMAX, "Neighbourhood max (highest chance within N cells)"),
                             (SPREAD_SMOOTH, "Smoothing (slider at the bottom)"),
                             (SPREAD_NONE, "Nothing")):
            tk.Radiobutton(tstm_frame, text=label, variable=self.thunder_spread_var, value=value).pack(anchor=tk.W)
        self.neighbourhood_slider = gui.ThresholdSlider(
            tstm_frame, label="Neighbourhood size (cells, tuned on 10 km cells)", min_value=3, max_value=9,
            default=DEFAULT_NEIGHBOURHOOD_CELLS, resolution=2, var_type=int,
        )
        self.neighbourhood_slider.pack(fill=tk.X, pady=(2, 4))
        self.t_with_rw_var = tk.BooleanVar(value=DEFAULT_T_WITH_RW)
        tk.Checkbutton(tstm_frame, text="Thunderstorms come with showers (RW/SW ^ T: \"showers and tstms\")",
                       variable=self.t_with_rw_var).pack(anchor=tk.W)
        self.thunder_plus_var = tk.BooleanVar(value=DEFAULT_THUNDER_PLUS)
        tk.Checkbutton(tstm_frame, text="Heavy \"+\" on T where QPF is heavy (old behaviour; \"+T\" reads as severe)",
                       variable=self.thunder_plus_var).pack(anchor=tk.W)

        # Stratiform probability
        pop_frame = tk.LabelFrame(main, text="Rain / Snow - PoP6 (%)", padx=15, pady=10)
        pop_frame.pack(fill=tk.X, pady=(0, 10))
        self.pop_slight_chance_slider = gui.ThresholdSlider(
            pop_frame, label="Slight Chance (SChc) ≥", min_value=5, max_value=30,
            default=int(defaults["pop_slight_chance"]), resolution=5, var_type=int,
        )
        self.pop_slight_chance_slider.pack(fill=tk.X)
        self.pop_chance_slider = gui.ThresholdSlider(
            pop_frame, label="Chance (Chc) ≥", min_value=15, max_value=40,
            default=int(defaults["pop_chance"]), resolution=5, var_type=int,
        )
        self.pop_chance_slider.pack(fill=tk.X, pady=(5, 0))
        self.pop_likely_slider = gui.ThresholdSlider(
            pop_frame, label="Likely (Lkly) ≥", min_value=30, max_value=80,
            default=int(defaults["pop_likely"]), resolution=5, var_type=int,
        )
        self.pop_likely_slider.pack(fill=tk.X, pady=(5, 0))
        self.pop_definite_slider = gui.ThresholdSlider(
            pop_frame, label="Definite (Def) ≥", min_value=60, max_value=100,
            default=int(defaults["pop_definite"]), resolution=5, var_type=int,
        )
        self.pop_definite_slider.pack(fill=tk.X, pady=(5, 0))
        tk.Label(pop_frame, text="Rain type (showers = RW/SW with Iso/Sct/Num/Wide; steady = R/S with SChc/Chc/Lkly/Def):",
                 wraplength=540, justify=tk.LEFT).pack(anchor=tk.W, pady=(6, 0))
        self.rain_type_var = tk.StringVar(value=DEFAULT_RAIN_TYPE)
        for rt in (RAIN_AIRMASS, RAIN_STEADY, RAIN_SHOWERS):
            tk.Radiobutton(pop_frame, text=rt, variable=self.rain_type_var, value=rt).pack(anchor=tk.W)
        self.sea_air_slider = gui.ThresholdSlider(
            pop_frame, label="Showers where sea minus air ≥ (F)", min_value=3, max_value=15,
            default=int(DEFAULT_SHOWER_SEA_AIR_F), resolution=1, var_type=int,
        )
        self.sea_air_slider.pack(fill=tk.X, pady=(5, 0))
        tk.Label(pop_frame, text="Snow decided by:").pack(anchor=tk.W, pady=(6, 0))
        self.snow_by_var = tk.StringVar(value=DEFAULT_SNOW_BY)
        for sb in (SNOW_BY_TW, SNOW_BY_T):
            tk.Radiobutton(pop_frame, text=sb, variable=self.snow_by_var, value=sb).pack(anchor=tk.W)
        self.snow_temp_slider = gui.ThresholdSlider(
            pop_frame, label="Snow where temperature ≤ (F)", min_value=30, max_value=38,
            default=DEFAULT_SNOW_TEMP_F, resolution=1, var_type=int,
        )
        self.snow_temp_slider.pack(fill=tk.X, pady=(5, 0))
        self.snow_tw_slider = gui.ThresholdSlider(
            pop_frame, label="Snow where wet-bulb ≤ (F)", min_value=30, max_value=38,
            default=DEFAULT_SNOW_TW_F, resolution=1, var_type=int,
        )
        self.snow_tw_slider.pack(fill=tk.X, pady=(5, 0))

        # QPF intensity
        qpf_frame = tk.LabelFrame(main, text="Intensity - QPF (in / 6-hr)", padx=15, pady=10)
        qpf_frame.pack(fill=tk.X, pady=(0, 10))
        self.qpf_minimum_slider = gui.ThresholdSlider(
            qpf_frame, label="Noise floor (round to 0) <", min_value=0.01, max_value=0.05,
            default=defaults["qpf_minimum"], resolution=0.01, var_type=float,
        )
        self.qpf_minimum_slider.pack(fill=tk.X)
        self.qpf_moderate_slider = gui.ThresholdSlider(
            qpf_frame, label="Moderate (m) ≥", min_value=0.10, max_value=0.50,
            default=defaults["qpf_moderate"], resolution=0.05, var_type=float,
        )
        self.qpf_moderate_slider.pack(fill=tk.X, pady=(5, 0))
        self.qpf_heavy_slider = gui.ThresholdSlider(
            qpf_frame, label="Heavy (+) ≥", min_value=0.25, max_value=1.00,
            default=defaults["qpf_heavy"], resolution=0.05, var_type=float,
        )
        self.qpf_heavy_slider.pack(fill=tk.X, pady=(5, 0))

        # Fog
        fog_frame = tk.LabelFrame(main, text="Fog / Visibility (NM)", padx=15, pady=10)
        fog_frame.pack(fill=tk.X, pady=(0, 10))
        self.fog_vis_slider = gui.ThresholdSlider(
            fog_frame, label="Fog threshold: visibility <", min_value=0.4, max_value=5.2,
            default=DEFAULT_FOG_VIS_THRESHOLD_NM, resolution=0.1, var_type=float,
        )
        self.fog_vis_slider.pack(fill=tk.X)
        tk.Label(
            fog_frame,
            text="NBM visibility is copied into Fcst Visibility (3-hourly). Patchy F goes in the 6-h Wx "
                 "where the lower of the period's two visibilities is below this threshold.",
            font=("Arial", 9), fg="gray", wraplength=540, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        speck_frame = tk.LabelFrame(main, text="Clean-up", padx=15, pady=10)
        speck_frame.pack(fill=tk.X, pady=(0, 10))
        self.min_patch_slider = gui.ThresholdSlider(
            speck_frame, label="Fold patches smaller than (grid cells, 0 = off)", min_value=0, max_value=100,
            default=DEFAULT_MIN_PATCH_CELLS, resolution=1, var_type=int,
        )
        self.min_patch_slider.pack(fill=tk.X)

        smoothing_frame = tk.LabelFrame(main, text="Smoothing Context", padx=15, pady=10)
        smoothing_frame.pack(fill=tk.X, pady=(0, 15))
        self.smoothing_slider = gui.SmoothingSlider(smoothing_frame, min_value=0, max_value=15,
                                                    default=DEFAULT_SMOOTHING, label="Gaussian Filter Sigma Rule:")
        self.smoothing_slider.pack(fill=tk.X)

    def _apply_source_preset(self):
        preset = TSTM_PRESETS.get(self.tstm_source_var.get())
        if not preset:
            return
        th, spread = preset
        self.thunder_spread_var.set(spread)
        for slider, value in zip(
            (self.tstm_isolated_slider, self.tstm_sct_slider, self.tstm_num_slider, self.tstm_widespread_slider), th
        ):
            slider.var.set(value)

    def _run(self):
        self.callback({
            "build_mode": self.build_mode_group.get_value(),
            "smoothing": self.smoothing_slider.get_value(),
            "pop6_shift_hours": 6 if self.pop6_shift_var.get() else 0,
            "show_diagnostics": bool(self.show_diagnostics_var.get()),
            "fog_vis_threshold_nm": float(self.fog_vis_slider.get_value()),
            "tstm_source": self.tstm_source_var.get(),
            "thunder_spread": self.thunder_spread_var.get(),
            "neighbourhood_cells": int(self.neighbourhood_slider.get_value()),
            "t_with_rw": bool(self.t_with_rw_var.get()),
            "thunder_plus": bool(self.thunder_plus_var.get()),
            "rain_type": self.rain_type_var.get(),
            "shower_sea_air_f": float(self.sea_air_slider.get_value()),
            "snow_by": self.snow_by_var.get(),
            "snow_temp_f": float(self.snow_temp_slider.get_value()),
            "snow_tw_f": float(self.snow_tw_slider.get_value()),
            "min_patch_cells": int(self.min_patch_slider.get_value()),
            "pop_slight_chance": float(self.pop_slight_chance_slider.get_value()),
            "pop_chance": float(self.pop_chance_slider.get_value()),
            "pop_likely": float(self.pop_likely_slider.get_value()),
            "pop_definite": float(self.pop_definite_slider.get_value()),
            "tstm_isolated": float(self.tstm_isolated_slider.get_value()),
            "tstm_scattered": float(self.tstm_sct_slider.get_value()),
            "tstm_numerous": float(self.tstm_num_slider.get_value()),
            "tstm_widespread": float(self.tstm_widespread_slider.get_value()),
            "qpf_minimum": float(self.qpf_minimum_slider.get_value()),
            "qpf_moderate": float(self.qpf_moderate_slider.get_value()),
            "qpf_heavy": float(self.qpf_heavy_slider.get_value()),
        })
        self.master.destroy()

    def _cancel(self):
        self.callback(None)
        self.master.destroy()


# =============================================================================
# Procedure
# =============================================================================

class Procedure(_BASE):
    """Marine weather processor driving off native NBM Oceanic products."""

    def __init__(self, dbss):
        _BASE.__init__(self, dbss)
        self.output_log: List[str] = []

    def log(self, message: str):
        print(message)
        self.output_log.append(message)

    def _log_diag(self, message: str):
        if getattr(self, "_show_diagnostics", False):
            self.log(message)

    def _log_warning(self, message: str):
        self._had_issues = True
        self.log(message)

    def _show_results_popup(self):
        """
        Render the run log. After the parameter window's Tk root is destroyed,
        tkinter resets tk._default_root to None, so create a fresh root and pump
        its event loop when there is no live root to attach to.
        """
        output_text = "\n".join(self.output_log) if self.output_log else "No logs compiled."
        parent = getattr(tk, "_default_root", None)
        owns_root = False

        try:
            if parent is not None and int(parent.winfo_exists()):
                win = tk.Toplevel(parent)
            else:
                raise RuntimeError("No valid Tk root available")
        except Exception:
            win = tk.Tk()
            owns_root = True

        try:
            win.title("NBM Oceanic Generation Log")
            win.protocol("WM_DELETE_WINDOW", win.destroy)
            win.bind("<Escape>", lambda _e: win.destroy())
            gui.ResultsPopup(win, "Generation Metrics Output", output_text, readonly=True)
            try:
                win.lift()
                win.focus_force()
            except Exception:
                pass
            if owns_root:
                win.mainloop()
            else:
                win.wait_window()
        except Exception as e:
            self.statusBarMsg(f"Logger window render bypassed. Check terminal: {e}", "S")
            print("\n=== NBM GENERATION SUMMARY METRICS ===")
            print(output_text)
            traceback.print_exc()

    def _make_tr(self, start_secs: int, hours: int):
        from AbsTime import AbsTime
        from TimeRange import TimeRange
        return TimeRange(AbsTime(int(start_secs)), AbsTime(int(start_secs + hours * 3600)))

    def _shift_time_range(self, tr, hours: int):
        """Copy of ``tr`` shifted forward by ``hours`` (PoP6 labelling offset)."""
        if not hours:
            return tr
        try:
            return self._make_tr(tr.startTime().unixTime() + int(hours) * 3600,
                                 int((tr.endTime().unixTime() - tr.startTime().unixTime()) // 3600))
        except Exception as exc:
            self.log(f"Could not shift time range by {hours}h for PoP6 alignment ({exc}); "
                     f"using the unshifted time range - PoP6 may still be misaligned.")
            return tr

    def _periods(self, timeRange) -> list:
        """6-h periods (00/06/12/18Z boundaries) lying wholly inside the selected time range."""
        step = PERIOD_HOURS * 3600
        start = int(timeRange.startTime().unixTime())
        end = int(timeRange.endTime().unixTime())
        t = start + (-start % step)
        out = []
        while t + step <= end:
            out.append(self._make_tr(t, PERIOD_HOURS))
            t += step
        return out

    def _wx_targets(self, tr6, build_mode, edit_mask):
        """[(time range, existing (values, keys) or None)] to write for one 6-h period."""
        keep = build_mode.startswith("Enhance") or edit_mask is not None
        if not keep:
            return [(tr6, None)]
        try:
            infos = self.getGridInfo("Fcst", "Wx", "SFC", tr6) or []
        except Exception:
            infos = []
        s6, e6 = int(tr6.startTime().unixTime()), int(tr6.endTime().unixTime())
        out = []
        for info in infos:
            g = info.gridTime()
            s = max(s6, int(g.startTime().unixTime()))
            e = min(e6, int(g.endTime().unixTime()))
            if e <= s:
                continue
            tr = self._make_tr(s, (e - s) // 3600) if (e - s) % 3600 == 0 else tr6
            out.append((tr, self.getGrids("Fcst", "Wx", "SFC", g, mode="First", noDataError=0)))
        if not out:
            return [(tr6, None)]
        covered = sum(int(t.endTime().unixTime()) - int(t.startTime().unixTime()) for t, _ in out)
        if covered < e6 - s6:  # gaps in the existing grids: write the whole period instead
            return [(tr6, out[0][1])]
        return out

    def _merge_wx(self, codes, local_keys, base, active, build_mode, shape):
        """NBM codes merged onto `base` -> (int8 grid, keys), or None if keys overflow int8."""
        if base is not None:
            wx_values, old_keys = base
            keys = list(old_keys)
            updated = np.array(wx_values, dtype=np.int16, copy=True)
        else:
            keys = [NO_WX]
            updated = np.zeros(shape, dtype=np.int16)
        no_idx = self.getIndex(NO_WX, keys)
        if not build_mode.startswith("Enhance") or base is None:
            updated[active] = no_idx
        put = codes > 0  # Enhance keeps existing weather where NBM has none
        for code in np.unique(codes[put]):
            key = local_keys[int(code)]
            mask = put & (codes == code)
            if key == FOG_KEY:
                # Fog where NBM has no other weather: join it to what the grid holds there.
                for old in np.unique(updated[mask]):
                    old_key = keys[int(old)] if int(old) < len(keys) else NO_WX
                    if old_key == NO_WX:
                        new_key = FOG_KEY
                    elif has_fog_key(old_key):
                        continue
                    else:
                        new_key = f"{old_key}^{FOG_KEY}"
                    updated[mask & (updated == old)] = self.getIndex(new_key, keys)
                continue
            updated[mask] = self.getIndex(key, keys)
        if len(keys) > 127:
            return None
        return updated.astype(np.int8), keys

    def _fetch(self, element, tr):
        return grid_fetch.get_grid(self, MODEL_NAME, element, "SFC", tr, run_depth=4)

    def _grid_shape(self):
        try:
            return tuple(self.getGridShape())
        except Exception:
            return tuple(self.empty().shape)

    def _rain_masks(self, tr6, i, temp_f, rain_type, sea_air_f, snow_by, snow_tw_f, warned):
        """(shower_mask, snow_mask) for one period. Falls back, with one warning per run, when
        SST or dewpoint is missing: showers -> steady rain, wet-bulb -> temperature."""
        shower = None
        if rain_type == RAIN_SHOWERS:
            shower = True
        elif rain_type == RAIN_AIRMASS:
            sst = self._fetch(SST_ELEMENT_NAME, tr6) if temp_f is not None else None
            if sst is None:
                if "sst" not in warned:
                    warned.add("sst")
                    self._log_warning(f"Rain type by air mass needs {SST_ELEMENT_NAME} and Temperature from "
                                      f"{MODEL_NAME}; not found, so rain is written as steady (R). "
                                      f"(Check the SST element name in model_aliases.)")
            else:
                sst = np.asarray(sst, dtype=float)
                if np.nanmedian(sst) > 200:  # Kelvin
                    sst = (sst - 273.15) * 1.8 + 32.0
                shower = (sst - np.asarray(temp_f, dtype=float)) >= sea_air_f
                self._log_diag(f"Period {i + 1}: showers on {100 * float(np.mean(shower)):.0f}% of the grid "
                               f"(sea minus air >= {sea_air_f} F)")
        if shower is None:
            shower = False  # steady rain (classify_period broadcasts a plain True/False)
        snow = None
        if snow_by == SNOW_BY_TW and temp_f is not None:
            td = self._fetch(DEWPOINT_ELEMENT_NAME, tr6)
            if td is None:
                if "td" not in warned:
                    warned.add("td")
                    self._log_warning(f"Wet-bulb snow needs {DEWPOINT_ELEMENT_NAME} from {MODEL_NAME}; not found, "
                                      f"so snow is decided by temperature.")
            else:
                snow = wet_bulb_f(temp_f, td) <= snow_tw_f
        return shower, snow

    def execute(self, editArea, timeRange, varDict=None):
        """Main execution loop over the 6-h periods in the GFE selection."""
        self.output_log = []
        self._had_issues = False
        self.log("execute() invoked.")

        if varDict is None:
            varDict = self._show_gui()
            if varDict is None:
                self.statusBarMsg("NBM Build Cancelled", "S")
                return

        try:
            build_mode = varDict.get("build_mode", DEFAULT_BUILD_MODE)
            smoothing = varDict.get("smoothing", DEFAULT_SMOOTHING)
            pop6_shift_hours = varDict.get("pop6_shift_hours", 6 if DEFAULT_POP6_SHIFT_ENABLED else 0)
            self._show_diagnostics = bool(varDict.get("show_diagnostics", DEFAULT_SHOW_DIAGNOSTICS))
            fog_vis_threshold_nm = varDict.get("fog_vis_threshold_nm", DEFAULT_FOG_VIS_THRESHOLD_NM)
            if fog_vis_threshold_nm <= 0:
                self._log_warning(f"WARNING: fog threshold ({fog_vis_threshold_nm}) must be positive. "
                                  f"Reverting to {DEFAULT_FOG_VIS_THRESHOLD_NM} NM.")
                fog_vis_threshold_nm = DEFAULT_FOG_VIS_THRESHOLD_NM
            tstm_source = varDict.get("tstm_source", DEFAULT_TSTM_SOURCE)
            thunder_spread = varDict.get("thunder_spread",
                                         TSTM_PRESETS.get(tstm_source, (None, DEFAULT_THUNDER_SPREAD))[1])
            n_cells = int(varDict.get("neighbourhood_cells", DEFAULT_NEIGHBOURHOOD_CELLS))
            opts = {
                "t_with_rw": bool(varDict.get("t_with_rw", DEFAULT_T_WITH_RW)),
                "thunder_plus": bool(varDict.get("thunder_plus", DEFAULT_THUNDER_PLUS)),
                "snow_temp_f": float(varDict.get("snow_temp_f", DEFAULT_SNOW_TEMP_F)),
            }
            rain_type = varDict.get("rain_type")
            if rain_type is None:  # older callers: the convective_rain switch
                rain_type = RAIN_SHOWERS if varDict.get("convective_rain") else DEFAULT_RAIN_TYPE
            shower_sea_air_f = float(varDict.get("shower_sea_air_f", DEFAULT_SHOWER_SEA_AIR_F))
            snow_by = varDict.get("snow_by", DEFAULT_SNOW_BY)
            snow_tw_f = float(varDict.get("snow_tw_f", DEFAULT_SNOW_TW_F))
            min_patch = int(varDict.get("min_patch_cells", DEFAULT_MIN_PATCH_CELLS))
            warned = set()

            cfg = _get_nbm_default_cfg()
            if "tstm_source" in varDict and not any(k in varDict for k in _TSTM_TIERS):
                cfg.update(dict(zip(_TSTM_TIERS, map(float, TSTM_THRESHOLDS_BY_SOURCE[tstm_source]))))
            for key in cfg:
                if key in varDict:
                    cfg[key] = varDict[key]
            cfg = _validate_cfg(cfg, self._log_warning)
            self._log_diag(f"Resolved thresholds: {cfg}")
            self._log_diag(f"Options: thunder source={tstm_source}, spread={thunder_spread} ({n_cells} cells), {opts}, "
                           f"rain={rain_type} (sea-air {shower_sea_air_f} F), snow by {snow_by} "
                           f"(Tw {snow_tw_f} F), fold patches < {min_patch} cells")

            periods = self._periods(timeRange)
            if not periods:
                self._log_warning("No whole 6-h period (00/06/12/18Z to +6 h) inside the selected time range. "
                                  "Select whole 6-h blocks; nothing was written.")
                return

            try:
                ea = editArea if editArea is not None else self.getActiveEditArea()
                edit_mask = None if (ea is None or (hasattr(ea, "isEmpty") and ea.isEmpty())) \
                    else ea.getGrid().getNDArray().astype(bool)
            except Exception as exc:
                self._log_warning(f"Could not resolve an edit-area mask ({exc}); proceeding unmasked.")
                edit_mask = None

            self.log("=" * 80)
            self.log("NBM OCEANIC 6-HOUR WX BUILD")
            self.log(f"Model: {MODEL_NAME} | Mode: {build_mode} | Thunder: {tstm_source}")
            self.log(f"6-h periods in range: {len(periods)}")
            self.log("=" * 80)

            sigma = smoothing * 0.5
            smooth = (lambda a: ndimage.gaussian_filter(a, sigma=sigma, mode="nearest")) if smoothing > 0 \
                else (lambda a: a)
            last_known_temp_f = None
            done = 0

            for i, tr6 in enumerate(periods):
                self.statusBarMsg(f"NBM 6-h period {i + 1}/{len(periods)}", "R")
                try:
                    start = int(tr6.startTime().unixTime())
                    tr_a = self._make_tr(start, 3)
                    tr_b = self._make_tr(start + 3 * 3600, 3)

                    pop = self._fetch("PoP6", self._shift_time_range(tr6, pop6_shift_hours))
                    qpf = self._fetch("QPF", tr6)
                    if pop is None or qpf is None:
                        self._log_warning(
                            f"Period {i + 1} ({tr6}): mandatory NBM elements missing - "
                            f"PoP6={'OK' if pop is not None else 'MISSING'}, "
                            f"QPF={'OK' if qpf is not None else 'MISSING'}. Skipped.")
                        continue

                    p3a = self._fetch("TstmPrb3", tr_a)
                    p3b = self._fetch("TstmPrb3", tr_b)
                    p6 = self._fetch("TstmPrb6", tr6) if tstm_source == TSTM_NBM6 else None
                    tstm, how = combine_thunder(p3a, p3b, p6, tstm_source)
                    period_cfg = cfg
                    if tstm_source == TSTM_NBM6 and p6 is None:
                        msg = (f"Period {i + 1} ({tr6}): TstmPrb6 not found - used {how}. "
                               f"(Check the element name in model_aliases for {MODEL_NAME}.)")
                        nbm6 = tuple(float(x) for x in TSTM_THRESHOLDS_BY_SOURCE[TSTM_NBM6])
                        if tuple(cfg[k] for k in _TSTM_TIERS) == nbm6 and "3-h" in how:
                            # Sliders untouched: use the thresholds tuned for the 3-h combination.
                            period_cfg = dict(cfg)
                            period_cfg.update(zip(_TSTM_TIERS, map(float, TSTM_THRESHOLDS_BY_SOURCE[TSTM_MAX3])))
                            msg += f" Thunder thresholds for this period: {TSTM_THRESHOLDS_BY_SOURCE[TSTM_MAX3]}."
                        self._log_warning(msg)
                    else:
                        self._log_diag(f"Period {i + 1}: thunder chance from {how}")

                    temp_f = self._fetch("Temperature", tr6)
                    if temp_f is not None:
                        last_known_temp_f = temp_f
                    elif last_known_temp_f is not None:
                        temp_f = last_known_temp_f
                        self._log_diag(f"Period {i + 1}: Temperature missing - reusing last known grid.")
                    else:
                        self._log_warning(f"Period {i + 1} ({tr6}): Temperature missing - rain/snow split "
                                          f"defaults to rain.")

                    pop = smooth(np.asarray(pop, dtype=float))
                    qpf_in = smooth(np.asarray(qpf, dtype=float))  # NBM Oceanic QPF is in inches
                    qpf_in = np.where(qpf_in < cfg["qpf_minimum"], 0.0, qpf_in)
                    if tstm is None:
                        self._log_warning(f"Period {i + 1} ({tr6}): no thunder chance found (TstmPrb3/TstmPrb6) - "
                                          f"no thunder this period.")
                    else:
                        tstm = spread_thunder(tstm, thunder_spread, n_cells, smooth)

                    shape = np.shape(pop)
                    active = edit_mask if edit_mask is not None else np.ones(shape, dtype=bool)
                    shower_mask, snow_mask = self._rain_masks(tr6, i, temp_f, rain_type, shower_sea_air_f,
                                                              snow_by, snow_tw_f, warned)
                    codes, local_keys = classify_period(pop, tstm, qpf_in, temp_f, period_cfg, active=active,
                                                        shower_mask=shower_mask, snow_mask=snow_mask, **opts)
                    if min_patch > 1:
                        codes = despeck_codes(codes, min_patch, active)

                    # Visibility: copy both 3-h grids into Fcst Visibility; fog from the lower one.
                    vis_min = None
                    for tr3 in (tr_a, tr_b):
                        vis_raw = self._fetch(VISIBILITY_ELEMENT_NAME, tr3)
                        if vis_raw is None:
                            continue
                        vis_nm = smooth(np.asarray(vis_raw, dtype=float))  # already nautical miles
                        vis_min = vis_nm if vis_min is None else np.minimum(vis_min, vis_nm)
                        try:
                            vis_fcst = self.getGrids("Fcst", "Visibility", "SFC", tr3, mode="First", noDataError=0)
                            if vis_fcst is not None:
                                out = np.array(vis_fcst, dtype=np.float32, copy=True)
                                out[active] = vis_nm[active].astype(np.float32)
                            else:
                                out = np.where(active, vis_nm, 0.0).astype(np.float32)
                            self.createGrid("Fcst", "Visibility", "SCALAR", out, tr3)
                        except Exception as exc:
                            self._log_warning(f"Period {i + 1}: failed to copy visibility for {tr3} - {exc}")
                    if vis_min is None:
                        self._log_warning(f"Period {i + 1} ({tr6}): no NBM visibility - no fog this period.")
                    else:
                        codes, local_keys = add_fog(codes, local_keys, (vis_min < fog_vis_threshold_nm) & active)

                    if self._show_diagnostics:
                        n_act = max(int(active.sum()), 1)
                        for cov in ("Iso", "Sct", "Num", "Wide"):
                            share = sum(int(((codes == c) & active).sum()) for c, k in enumerate(local_keys)
                                        if f"{cov}:T:" in k) / n_act
                            self.log(f"  Period {i + 1}: {cov} T on {100 * share:.1f}% of the edit area")

                    # Where to write: one 6-h grid, unless existing Wx grids inside the period
                    # must be kept (Enhance, or Build New with an edit area) - then each existing
                    # grid is rebuilt over its own time, so nothing outside NBM's points is lost.
                    targets = self._wx_targets(tr6, build_mode, edit_mask)
                    wrote = 0
                    for tr_w, base in targets:
                        out = self._merge_wx(codes, local_keys, base, active, build_mode, shape)
                        if out is None:
                            self._log_warning(f"WARNING: Period {i + 1} ({tr_w}): more than 127 weather keys - "
                                              f"indices would wrap. Grid skipped.")
                            continue
                        self.createGrid("Fcst", "Wx", "WEATHER", out, tr_w)
                        wrote += 1
                    if len(targets) > 1:
                        self._log_diag(f"Period {i + 1}: kept {len(targets)} existing Wx grids inside the period.")
                    if wrote:
                        done += 1

                except Exception:
                    self._log_warning(f"Period {i + 1} ({tr6}): FAILED with exception:")
                    self.log(traceback.format_exc())
                    continue

            self.log(f"Process complete: {done}/{len(periods)} 6-h Wx grids written.")

        except Exception:
            self._log_warning("execute() FAILED with an unhandled exception:")
            self.log(traceback.format_exc())
            self.statusBarMsg("NBM Oceanic Grid Builder failed - see generation log for the traceback.", "S")

        finally:
            if getattr(self, "_show_diagnostics", False) or getattr(self, "_had_issues", False):
                self._show_results_popup()
            else:
                self.statusBarMsg("NBM Oceanic Grid Builder complete.", "R")

    def _show_gui(self) -> Optional[Dict]:
        """Launch the parameter GUI (modal Toplevel on GFE's root when there is one)."""
        result = [None]

        def callback(values):
            result[0] = values

        existing_root = getattr(tk, "_default_root", None)
        if existing_root is not None and int(existing_root.winfo_exists()):
            win = tk.Toplevel(existing_root)
            MarineWeatherGUI(win, callback)
            win.grab_set()
            win.wait_window()
        else:
            root = tk.Tk()
            MarineWeatherGUI(root, callback)
            root.mainloop()

        return result[0]


__all__ = ["Procedure", "classify_period", "combine_thunder", "add_fog", "spread_thunder"]
