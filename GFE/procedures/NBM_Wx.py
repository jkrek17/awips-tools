"""
Marine Weather Grid Builder - NBM Oceanic Specification.

Builds forecast weather grids exclusively from NBM Oceanic calibrated guidance.
Utilizes explicit probabilistic parameters (PoP6, TstmPrb3, QPF) via the central
grid fetch registry to determine weather type, coverage, and probability.
"""

from __future__ import annotations

import tkinter as tk
import traceback
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import ndimage

import SmartScript
from WxMethods import *

import grid_fetch
import gui
import model_aliases
import thresholds

MenuItems = ["Populate"]
VariableList = []

# Synchronized to match the exact central registry key inside model_aliases.py
MODEL_NAME = "NBMOceanic"

# Confirmed native NBM Oceanic visibility parm name.
VISIBILITY_ELEMENT_NAME = "Visibility"

# =============================================================================
# GUI DEFAULTS - everything the parameter window opens with lives here or in
# _get_nbm_default_cfg() below. Change a value here (or in that function) to
# change what shows up when the tool is launched; nothing else needs editing.
#
#   - PoP6 / TstmPrb3 / QPF threshold FAMILIES -> _get_nbm_default_cfg()
#   - Everything else (smoothing, fog, checkboxes, build mode) -> below
# =============================================================================
DEFAULT_BUILD_MODE = "Build New (Replace All)"
DEFAULT_POP6_SHIFT_ENABLED = True       # "Shift PoP6 fetch time +6 hours" checkbox
DEFAULT_SHOW_DIAGNOSTICS = False        # "Show diagnostic text" checkbox
DEFAULT_SMOOTHING = 5                   # Gaussian filter sigma-rule slider
DEFAULT_FOG_VIS_THRESHOLD_NM = 3      # Fog threshold: visibility < (NM)

# Ordered tier keys, used both for GUI construction and for validating that
# thresholds are monotonically increasing within a family before a run.
_POP_TIERS = ("pop_slight_chance", "pop_chance", "pop_likely", "pop_definite")
_TSTM_TIERS = ("tstm_isolated", "tstm_scattered", "tstm_numerous", "tstm_widespread")
_QPF_TIERS = ("qpf_minimum", "qpf_moderate", "qpf_heavy")


def _get_nbm_default_cfg() -> Dict[str, float]:
    return {
        # Stratiform PoP Thresholds (%)
        "pop_slight_chance": 15.0,
        "pop_chance": 25.0,
        "pop_likely": 55.0,
        "pop_definite": 70.0,

        # Convective Thunderstorm Probability Thresholds (%)
        "tstm_isolated": 5.0,
        "tstm_scattered": 6.0,
        "tstm_numerous": 35.0,
        "tstm_widespread": 50.0,

        # QPF Intensity Milestones (inches / 6-hr - NBM Oceanic only produces 6-hr QPF)
        # qpf_minimum is a smoothing/quantization noise floor (values below
        # it are clipped to exactly 0), NOT a gate on whether a point counts
        # as "precip area" - area comes from PoP6/TstmPrb3 alone.
        "qpf_minimum": 0.01,
        "qpf_moderate": 0.25,
        "qpf_heavy": 0.50,
    }


def _validate_cfg(cfg: Dict[str, float], log_fn) -> Dict[str, float]:
    """
    Verify that each threshold family is monotonically increasing. If the
    user (via GUI sliders) has produced an out-of-order configuration, log a
    warning and fall back to the family's defaults rather than silently
    producing an inconsistent/overlapping classification.
    """

    defaults = _get_nbm_default_cfg()
    validated = dict(cfg)

    for family_name, keys in (
        ("PoP6", _POP_TIERS),
        ("TstmPrb3", _TSTM_TIERS),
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


class MarineWeatherGUI:
    """GUI designed for NBM Oceanic weather grid builder parameterization."""

    def __init__(self, master, callback):
        self.master = master
        self.callback = callback
        self.master.title("NBM Oceanic Grid Builder")
        # Resizable + a modest minimum size. The content itself now scrolls
        # (see _build_ui), so this is a starting size, not a hard ceiling -
        # unlike the old fixed geometry() call, nothing gets clipped off
        # the bottom of the window if it renders shorter than expected.
        self.master.geometry("640x720")
        self.master.minsize(520, 360)
        self.master.resizable(True, True)
        self._build_ui()

    def _build_ui(self):
        # Button bar is packed FIRST, directly on the window (not inside the
        # scrollable canvas below), and reserves its space at the bottom.
        # This is the fix for the "GUI is too short / nothing happens when I
        # click Run" problem: previously all widgets - including Run/Cancel -
        # were packed into one fixed-size, non-scrolling frame, so on any
        # window/screen shorter than the full stack of 12 sliders, the
        # button bar was pushed below the visible/clickable area entirely.
        self.button_frame = gui.ButtonFrame(
            self.master, run_text="Process NBM Grids", run_command=self._run,
            cancel_command=self._cancel, run_color="lightgreen",
        )
        self.button_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=15, pady=(5, 15))

        # Everything else lives inside a scrollable canvas, so if the
        # threshold panel is taller than the window, the user gets a
        # scrollbar instead of hidden/unreachable widgets.
        scroll_container = tk.Frame(self.master)
        scroll_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(15, 0))

        canvas = tk.Canvas(scroll_container, highlightthickness=0)
        scrollbar = tk.Scrollbar(scroll_container, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        main = tk.Frame(canvas)
        main_window = canvas.create_window((0, 0), window=main, anchor="nw")

        def _sync_scrollregion(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _sync_width(event):
            # Keep the inner frame the same width as the canvas viewport so
            # labels/sliders don't get horizontally clipped or force a
            # horizontal scrollbar too.
            canvas.itemconfigure(main_window, width=event.width)

        main.bind("<Configure>", _sync_scrollregion)
        canvas.bind("<Configure>", _sync_width)

        def _on_mousewheel(event):
            if getattr(event, "delta", 0):
                canvas.yview_scroll(int(-event.delta / 120), "units")  # Windows / macOS
            else:
                canvas.yview_scroll(-1 if event.num == 4 else 1, "units")  # Linux

        # Only active while the cursor is over the canvas, so this doesn't
        # hijack scrolling in the rest of the GFE Tk application.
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

        # Title Block
        tk.Label(main, text="NBM Oceanic Grid Builder", font=("Arial", 16, "bold")).pack(pady=(0, 5))
        tk.Label(main, text="Model Context: NBMOceanic (PoP6 6-hr • TstmPrb3 3-hr • QPF 6-hr)", font=("Arial", 10, "italic"), fg="navy").pack(pady=(0, 15))

        # Build Mode Frame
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

        # Data Alignment Frame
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
                 "apply to (e.g. a 12z QPF period matches an 18z-labeled PoP6 grid). "
                 "Leave this checked unless you've confirmed the offset is no longer present.",
            font=("Arial", 9), fg="gray", wraplength=520, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        # Diagnostics Frame
        diag_frame = tk.LabelFrame(main, text="Diagnostics", padx=15, pady=10)
        diag_frame.pack(fill=tk.X, pady=(0, 10))
        self.show_diagnostics_var = tk.BooleanVar(value=DEFAULT_SHOW_DIAGNOSTICS)
        tk.Checkbutton(
            diag_frame,
            text="Show diagnostic text in the results log (raw grid stats, resolved thresholds, "
                 "carry-forward notices, etc.)",
            variable=self.show_diagnostics_var,
        ).pack(anchor=tk.W)
        tk.Label(
            diag_frame,
            text="Off by default to keep the results log short for routine runs. Turn on when "
                 "troubleshooting - e.g. checking Visibility unit stats or Temperature carry-forward "
                 "behavior.",
            font=("Arial", 9), fg="gray", wraplength=520, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        defaults = _get_nbm_default_cfg()

        # Stratiform Probability Thresholds
        pop_frame = tk.LabelFrame(main, text="Stratiform Probability Thresholds - PoP6 (%)", padx=15, pady=10)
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

        # Convective Coverage Thresholds
        tstm_frame = tk.LabelFrame(main, text="Convective Coverage Thresholds - TstmPrb3 (%)", padx=15, pady=10)
        tstm_frame.pack(fill=tk.X, pady=(0, 10))

        self.tstm_isolated_slider = gui.ThresholdSlider(
            tstm_frame, label="Isolated (Iso) ≥", min_value=5, max_value=25,
            default=int(defaults["tstm_isolated"]), resolution=5, var_type=int,
        )
        self.tstm_isolated_slider.pack(fill=tk.X)

        self.tstm_sct_slider = gui.ThresholdSlider(
            tstm_frame, label="Scattered (Sct) ≥", min_value=15, max_value=45,
            default=int(defaults["tstm_scattered"]), resolution=5, var_type=int,
        )
        self.tstm_sct_slider.pack(fill=tk.X, pady=(5, 0))

        self.tstm_num_slider = gui.ThresholdSlider(
            tstm_frame, label="Numerous (Num) ≥", min_value=35, max_value=75,
            default=int(defaults["tstm_numerous"]), resolution=5, var_type=int,
        )
        self.tstm_num_slider.pack(fill=tk.X, pady=(5, 0))

        self.tstm_widespread_slider = gui.ThresholdSlider(
            tstm_frame, label="Widespread (Wide) ≥", min_value=55, max_value=90,
            default=int(defaults["tstm_widespread"]), resolution=5, var_type=int,
        )
        self.tstm_widespread_slider.pack(fill=tk.X, pady=(5, 0))

        # QPF Intensity Thresholds
        qpf_frame = tk.LabelFrame(main, text="QPF Intensity Thresholds (in / 6-hr)", padx=15, pady=10)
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

        # Fog / Visibility. Fog ("F" in the Wx grid) comes from NBM
        # Oceanic's native Visibility grid - the T/Td/SST-derived approach
        # was tried and scrapped (Temperature's 6-hourly-only availability
        # made it unreliable; Visibility is 3-hourly like the Fcst Wx loop).
        fog_frame = tk.LabelFrame(main, text="Fog / Visibility (NM)", padx=15, pady=10)
        fog_frame.pack(fill=tk.X, pady=(0, 10))
        self.fog_vis_slider = gui.ThresholdSlider(
            fog_frame, label="Fog threshold: visibility <", min_value=0.4, max_value=5.2,
            default=DEFAULT_FOG_VIS_THRESHOLD_NM, resolution=0.1, var_type=float,
        )
        self.fog_vis_slider.pack(fill=tk.X)
        tk.Label(
            fog_frame,
            text="NBM Oceanic visibility is copied directly into the Fcst Visibility grid every run. "
                 "Points below this threshold also get \u201cF\u201d (fog) added to the Wx grid, "
                 "alongside any rain/snow/thunder already there.",
            font=("Arial", 9), fg="gray", wraplength=520, justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        # Spatial Smoothing Control
        smoothing_frame = tk.LabelFrame(main, text="Smoothing Context", padx=15, pady=10)
        smoothing_frame.pack(fill=tk.X, pady=(0, 15))
        self.smoothing_slider = gui.SmoothingSlider(smoothing_frame, min_value=0, max_value=15, default=DEFAULT_SMOOTHING, label="Gaussian Filter Sigma Rule:")
        self.smoothing_slider.pack(fill=tk.X)

    def _run(self):
        self.callback({
            "build_mode": self.build_mode_group.get_value(),
            "smoothing": self.smoothing_slider.get_value(),
            "pop6_shift_hours": 6 if self.pop6_shift_var.get() else 0,
            "show_diagnostics": bool(self.show_diagnostics_var.get()),
            "fog_vis_threshold_nm": float(self.fog_vis_slider.get_value()),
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


class Procedure(SmartScript.SmartScript):
    """Marine weather processor driving off native NBM Oceanic products."""

    def __init__(self, dbss):
        SmartScript.SmartScript.__init__(self, dbss)
        self.output_log: List[str] = []

    def log(self, message: str):
        print(message)
        self.output_log.append(message)

    def _log_diag(self, message: str):
        """
        Same as log(), but only actually logs when the "Show diagnostic
        text" checkbox was enabled (self._show_diagnostics, default False).
        Used for verbose troubleshooting info - raw grid stats, resolved
        threshold dumps, carry-forward notices - that would otherwise clog
        up the results log on every routine run.
        """
        if getattr(self, "_show_diagnostics", False):
            self.log(message)

    def _log_warning(self, message: str):
        """
        Same as log(), but also flags this run as having had an issue
        (self._had_issues). Used for anything that means the run wasn't a
        clean, fully-successful pass - missing mandatory elements, skipped
        periods, reverted thresholds, exceptions, etc. The results popup
        always shows when this flag is set, regardless of the Diagnostics
        checkbox, since these are real problems worth surfacing - not
        optional troubleshooting detail.
        """
        self._had_issues = True
        self.log(message)

    def _show_results_popup(self):
        """
        Safely render execution summaries back into the GFE interface workspace.

        Critical detail: after _show_gui()'s root Tk() is destroy()'d in
        _run()/_cancel(), tkinter automatically resets tk._default_root to
        None. So by the time this runs, there is usually no existing Tk
        root - and simply falling back to a bare print() (as a prior
        version of this method did) means NO window is ever created at
        all: the tool silently completes with zero visible feedback.

        The fix: if there's no live root to attach a Toplevel to, create a
        fresh tk.Tk() for the popup itself and actually pump its event loop
        (mainloop()), rather than just printing. If we ARE attaching to an
        existing live root, use wait_window() instead of mainloop() (a
        second mainloop() on top of a live root can misbehave) so the
        popup still blocks until closed and actually gets drawn.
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

            # This is the piece that was missing: without pumping an event
            # loop here, the window object exists but is never actually
            # rendered/interactive - it just silently sits there (or never
            # appears at all) while execute() returns and the tool looks
            # like it did nothing.
            if owns_root:
                win.mainloop()
            else:
                win.wait_window()
        except Exception as e:
            self.statusBarMsg(f"Logger window render bypassed. Check terminal: {e}", "S")
            print("\n=== NBM GENERATION SUMMARY METRICS ===")
            print(output_text)
            import traceback
            traceback.print_exc()

    def _shift_time_range(self, tr, hours: int):
        """
        Return a copy of ``tr`` shifted forward by ``hours`` hours. Used to
        compensate for PoP6 grids being labeled 6 hours ahead of the period
        they actually apply to (confirmed: a QPF/Wx period labeled 12z
        matches the PoP6 grid labeled 18z, i.e. grid_tr + 6h) - so PoP6
        needs to be fetched from grid_tr + hours to line up with QPF/other
        NBM Oceanic elements for the same nominal period.

        This uses the standard AWIPS GFE AbsTime/TimeRange pattern
        (AbsTime supports +/- in whole seconds; TimeRange(start, end)
        constructs a new range) - this hasn't been independently verified
        against your runtime the way other fixes in this file have been,
        so if PoP6 still looks misaligned with the checkbox enabled, this
        is the first place to check. Any failure here is caught and
        logged loudly (not swallowed) with a fallback to the unshifted
        time range, so a broken shift can't silently continue producing
        the very misalignment this exists to fix.
        """

        if not hours:
            return tr

        try:
            from AbsTime import AbsTime
            from TimeRange import TimeRange

            offset_seconds = int(hours) * 3600
            new_start = AbsTime(tr.startTime().unixTime() + offset_seconds)
            new_end = AbsTime(tr.endTime().unixTime() + offset_seconds)
            return TimeRange(new_start, new_end)
        except Exception as exc:
            self.log(
                f"Could not shift time range by {hours}h for PoP6 alignment ({exc}); "
                f"using the unshifted time range instead - PoP6 may still be misaligned."
            )
            return tr

    def execute(self, editArea, timeRange, varDict=None):
        """Main execution iteration loop mapped over GFE selection range."""
        self.output_log = []
        self._had_issues = False
        self.log("execute() invoked.")

        if varDict is None:
            varDict = self._show_gui()
            if varDict is None:
                self.statusBarMsg("NBM Build Cancelled", "S")
                return

        # Everything from here down is wrapped so that _show_results_popup()
        # ALWAYS fires in the `finally` block - including on a hard crash.
        # Previously, any uncaught exception mid-run (or a silent `continue`
        # deep in the per-period loop) meant execute() could die with zero
        # visible feedback: no popup, no dialog, nothing but whatever
        # printed before the failure. That's the most likely explanation
        # for "tool runs but nothing happens after Run": something is
        # throwing (or silently skipping every period) and there was no
        # guarantee you'd ever see why.
        try:
            build_mode = varDict.get("build_mode", DEFAULT_BUILD_MODE)
            smoothing = varDict["smoothing"]
            pop6_shift_hours = varDict.get("pop6_shift_hours", 6 if DEFAULT_POP6_SHIFT_ENABLED else 0)
            self._show_diagnostics = bool(varDict.get("show_diagnostics", DEFAULT_SHOW_DIAGNOSTICS))
            fog_vis_threshold_nm = varDict.get("fog_vis_threshold_nm", DEFAULT_FOG_VIS_THRESHOLD_NM)
            if fog_vis_threshold_nm <= 0:
                self._log_warning(f"WARNING: fog_vis_threshold_nm ({fog_vis_threshold_nm}) must be positive. Reverting to default {DEFAULT_FOG_VIS_THRESHOLD_NM} NM.")
                fog_vis_threshold_nm = DEFAULT_FOG_VIS_THRESHOLD_NM

            # Parse config rules and bind structural overrides, then validate
            # that each threshold family is still monotonically increasing
            # (GUI sliders are independent, so a user could otherwise set
            # e.g. pop_chance above pop_likely).
            cfg = _get_nbm_default_cfg()
            for key in cfg:
                if key in varDict:
                    cfg[key] = varDict[key]
            cfg = _validate_cfg(cfg, self._log_warning)
            self._log_diag(f"Resolved thresholds: {cfg}")

            # Interrogate grid layout context
            gridinfos = self.getGridInfo("Fcst", "Wx", "SFC", timeRange)
            if not gridinfos:
                self._log_warning("No writable Forecast Wx grids located in time interval. Nothing to do.")
                self.statusBarMsg("No writable Forecast Wx grids located in time interval.", "S")
                return

            # Isolate baseline forecast execution masks
            try:
                ea = editArea if editArea is not None else self.getActiveEditArea()
                edit_mask = None if (ea is None or (hasattr(ea, "isEmpty") and ea.isEmpty())) else ea.getGrid().getNDArray().astype(bool)
            except Exception as exc:
                self._log_warning(f"Could not resolve an edit-area mask ({exc}); proceeding unmasked (full domain).")
                edit_mask = None

            self.log("=" * 80)
            self.log(f"LAUNCHING NBM OCEANIC COMPREHENSIVE ENGINE")
            self.log(f"Target Basis Model: {MODEL_NAME} | Mode: {build_mode}")
            self._log_diag(f"PoP6 time-shift: {'+' + str(pop6_shift_hours) + 'h' if pop6_shift_hours else 'disabled'}")
            self._log_diag(f"Fog visibility threshold: < {fog_vis_threshold_nm} NM (element: {VISIBILITY_ELEMENT_NAME})")
            self.log(f"Periods in range: {len(gridinfos)}")
            self.log("=" * 80)

            periods_processed = 0
            total_periods = len(gridinfos)

            # Temperature is only available every 6 hours, but this loop
            # runs 3-hourly (matching TstmPrb3/Fcst Wx). Unlike PoP6/QPF,
            # querying Temperature at an "off" 3-hr sub-period returns None
            # rather than resolving to the containing 6-hr grid - so without
            # this cache, is_snow silently defaults to False every other
            # period, meaning winter weather periodically drops out and
            # comes back. Carry the last successfully-fetched Temperature
            # grid forward and reuse it for any period where the fetch
            # comes back empty.
            last_known_temp_f = None

            for i, gridinfo in enumerate(gridinfos):
                grid_tr = gridinfo.gridTime()
                self.statusBarMsg(f"Evaluating NBM Grid Step {i+1}/{total_periods}", "R")

                # Each period is individually isolated: an exception fetching
                # or classifying one period logs a full traceback and moves
                # on, instead of silently aborting the entire run (which is
                # what a bare uncaught exception here would otherwise do).
                try:
                    # Route all grid retrieval calls exclusively through the
                    # grid_fetch engine, using Smart-Tool-facing element names.
                    # grid_fetch consults model_aliases.parameter_overrides to
                    # translate these into whatever native field name NBM
                    # Oceanic actually stores them under (e.g.
                    # "Temperature" -> "T"), so this call site no longer
                    # needs to hard-code native names.
                    #
                    # PoP6 grids are labeled 6 hours ahead of the period they
                    # actually apply to (confirmed: a QPF/Wx period labeled
                    # 12z matches the PoP6 grid labeled 18z) - fetch it using a
                    # separately shifted time range (checkbox-controlled) so
                    # it lines up with everything else instead of the
                    # unshifted grid_tr.
                    pop_tr = self._shift_time_range(grid_tr, pop6_shift_hours)
                    pop = grid_fetch.get_grid(self, MODEL_NAME, "PoP6", "SFC", pop_tr, run_depth=4)
                    tstm_prb = grid_fetch.get_grid(self, MODEL_NAME, "TstmPrb3", "SFC", grid_tr, run_depth=4)
                    qpf = grid_fetch.get_grid(self, MODEL_NAME, "QPF", "SFC", grid_tr, run_depth=4)
                    temp_f = grid_fetch.get_grid(self, MODEL_NAME, "Temperature", "SFC", grid_tr, run_depth=4)
                    if temp_f is not None:
                        last_known_temp_f = temp_f
                    elif last_known_temp_f is not None:
                        self._log_diag(
                            f"Step {i+1}/{total_periods} ({grid_tr}): Temperature not available "
                            f"this period (6-hourly grid, off-cycle) - reusing last known Temperature grid."
                        )
                        temp_f = last_known_temp_f
                    else:
                        self._log_warning(
                            f"Step {i+1}/{total_periods} ({grid_tr}): Temperature not available and "
                            f"no prior period to carry forward from - rain/snow split defaults to rain "
                            f"for this period."
                        )
                    vis_raw = grid_fetch.get_grid(self, MODEL_NAME, VISIBILITY_ELEMENT_NAME, "SFC", grid_tr, run_depth=4)

                    # Ensure mandatory grid vectors exist
                    if pop is None or qpf is None:
                        self._log_warning(
                            f"Step {i+1}/{total_periods} ({grid_tr}): Mandatory NBM elements missing - "
                            f"PoP={'OK' if pop is not None else 'MISSING'}, "
                            f"QPF={'OK' if qpf is not None else 'MISSING'}. Step skipped."
                        )
                        continue

                    # NBM Oceanic QPF is confirmed already in inches - no
                    # unit conversion applied. (A prior version divided by
                    # 25.4 assuming raw millimeters, which crushed every
                    # value down ~25x and was the actual cause of
                    # moderate/heavy intensity never triggering.)
                    qpf_in = np.asarray(qpf, dtype=float)

                    # Diagnostic only (first period): QPF pre-smoothing.
                    # Compare max here against the post-smoothing max logged
                    # below - if this one shows moderate/heavy values but
                    # the post-smoothing one doesn't, smoothing is
                    # flattening real peaks.
                    if i == 0:
                        self._log_diag(
                            f"  QPF (in, no conversion applied), pre-smoothing: min={np.nanmin(qpf_in):.3f} "
                            f"mean={np.nanmean(qpf_in):.3f} max={np.nanmax(qpf_in):.3f} "
                            f"-- compare against moderate={cfg['qpf_moderate']} / heavy={cfg['qpf_heavy']}"
                        )

                    # Visibility is optional (not mandatory like PoP6/QPF) -
                    # missing it just skips the visibility copy/fog step for
                    # this period, everything else still runs.
                    if vis_raw is not None:
                        # NBM Oceanic visibility is confirmed already in
                        # nautical miles - no unit conversion applied. (A
                        # prior version divided by 1852 assuming raw
                        # meters, which crushed every value down near zero
                        # and was the actual cause of the "fog everywhere"
                        # symptom.)
                        vis_nm = np.asarray(vis_raw, dtype=float)
                        # Diagnostic only (first period per run, to avoid
                        # flooding the log): sanity-checks that "already in
                        # NM" is actually correct. If max stays far below
                        # what you'd expect for clear conditions (e.g. NM
                        # values that look more like statute miles, km, or
                        # meters), that assumption needs revisiting.
                        if i == 0:
                            self._log_diag(
                                f"  Visibility (NM, no conversion applied): min={np.nanmin(vis_nm):.3f} "
                                f"mean={np.nanmean(vis_nm):.3f} max={np.nanmax(vis_nm):.3f} "
                                f"-- compare max against fog threshold ({fog_vis_threshold_nm} NM)"
                            )
                    else:
                        vis_nm = None
                        self._log_warning(
                            f"Step {i+1}/{total_periods} ({grid_tr}): Visibility element "
                            f"('{VISIBILITY_ELEMENT_NAME}') unavailable - skipping visibility "
                            f"copy and fog classification for this period."
                        )

                    # Dynamic structural smoothing rules passed across continuous matrices
                    if smoothing > 0:
                        pop = ndimage.gaussian_filter(pop, sigma=smoothing * 0.5, mode="nearest")
                        if tstm_prb is not None:
                            tstm_prb = ndimage.gaussian_filter(tstm_prb, sigma=smoothing * 0.5, mode="nearest")
                        qpf_in = ndimage.gaussian_filter(qpf_in, sigma=smoothing * 0.5, mode="nearest")
                        if vis_nm is not None:
                            vis_nm = ndimage.gaussian_filter(vis_nm, sigma=smoothing * 0.5, mode="nearest")

                    # qpf_minimum is a noise floor, not an area gate: clip
                    # anything below it (including any tiny negative
                    # artifacts introduced by Gaussian smoothing) to exactly
                    # zero. This keeps every QPF value cleanly inside one of
                    # the four intensity tiers below, instead of falling
                    # through all of them.
                    qpf_in = np.where(qpf_in < cfg["qpf_minimum"], 0.0, qpf_in)

                    if i == 0:
                        self._log_diag(
                            f"  QPF (in), post-smoothing/clip: min={np.nanmin(qpf_in):.3f} "
                            f"mean={np.nanmean(qpf_in):.3f} max={np.nanmax(qpf_in):.3f} "
                            f"(smoothing sigma={smoothing * 0.5 if smoothing > 0 else 0})"
                        )

                    # Fetch existing base GFE spatial indices structure to assign modifications safely
                    wx_grid = self.getGrids("Fcst", "Wx", "SFC", grid_tr, noDataError=0)
                    if wx_grid is None:
                        # Previously a bare `continue` with zero logging -
                        # this made a missing/unwritable Fcst Wx grid for
                        # this period indistinguishable from success.
                        self._log_warning(
                            f"Step {i+1}/{total_periods} ({grid_tr}): getGrids('Fcst','Wx',...) "
                            f"returned None - no existing Wx grid to modify here. Step skipped."
                        )
                        continue

                    wx_values, keys = wx_grid
                    updated_wx = np.array(wx_values, dtype=np.int16, copy=True)

                    no_wx = "<NoCov>:<NoWx>:<NoInten>:<NoVis>:"
                    no_idx = self.getIndex(no_wx, keys)

                    # Restrict structural modifications to the active edit mask domain boundaries
                    active = edit_mask if edit_mask is not None else np.ones(wx_values.shape, dtype=bool)

                    if build_mode.startswith("Build New"):
                        updated_wx[active] = no_idx

                    # Copy NBM Oceanic visibility directly into the Fcst
                    # Visibility SFC grid, scoped to the active edit area
                    # (same scoping every other element in this tool
                    # respects). This happens unconditionally whenever
                    # visibility data was available - independent of the
                    # fog threshold below, which only controls the Wx "F"
                    # classification, not whether the Visibility grid itself
                    # gets updated.
                    has_fog = np.zeros(wx_values.shape, dtype=bool)
                    if vis_nm is not None:
                        try:
                            vis_fcst = self.getGrids("Fcst", "Visibility", "SFC", grid_tr, mode="First", noDataError=0)
                            if vis_fcst is not None:
                                vis_fcst_out = np.array(vis_fcst, dtype=np.float32, copy=True)
                                vis_fcst_out[active] = vis_nm[active].astype(np.float32)
                            else:
                                vis_fcst_out = np.where(active, vis_nm, 0.0).astype(np.float32)
                            # GFE's Java side expects float32 for SCALAR
                            # grids specifically - numpy defaults to
                            # float64 for all the arithmetic above, which
                            # throws a Java-side type mismatch if handed
                            # over uncast.
                            self.createGrid("Fcst", "Visibility", "SCALAR", vis_fcst_out, grid_tr)
                        except Exception as exc:
                            self._log_warning(
                                f"Step {i+1}/{total_periods} ({grid_tr}): failed to copy NBM "
                                f"visibility into Fcst Visibility - {exc}"
                            )

                        has_fog = (vis_nm < fog_vis_threshold_nm) & active

                    # Area comes from PoP6 alone. QPF is used only downstream
                    # for intensity tiering, never to gate whether a point is
                    # "in" the precip area at all - PoP6 and QPF are
                    # independently-noisy fields, and ANDing them together
                    # only keeps their intersection, which is smaller and a
                    # different shape than what PoP6 alone would show.
                    has_precip = (pop >= cfg["pop_slight_chance"]) & active

                    # Defensive validation: if TstmPrb3 is missing entirely, treat it as zero probability
                    if tstm_prb is not None:
                        # Same principle as above: convective area comes from
                        # TstmPrb3 alone, not from TstmPrb3 ANDed with QPF.
                        has_thunder = (tstm_prb >= cfg["tstm_isolated"]) & active
                    else:
                        tstm_prb = np.zeros(wx_values.shape, dtype=float)
                        has_thunder = np.zeros(wx_values.shape, dtype=bool)

                    # Defensive validation: if Temperature is missing, default to rain (is_snow = False)
                    # NBM Oceanic's "T" grid is a native GFE element and
                    # follows GFE's Fahrenheit convention for temperature parms.
                    if temp_f is not None:
                        is_snow = (temp_f <= 32.0)
                    else:
                        is_snow = np.zeros(wx_values.shape, dtype=bool)

                    # Execution Tier 1: Thunderstorms Mapping Mode
                    if np.any(has_thunder):
                        t_iso = has_thunder & (tstm_prb < cfg["tstm_scattered"])
                        t_sct = has_thunder & (tstm_prb >= cfg["tstm_scattered"]) & (tstm_prb < cfg["tstm_numerous"])
                        t_num = has_thunder & (tstm_prb >= cfg["tstm_numerous"]) & (tstm_prb < cfg["tstm_widespread"])
                        t_wide = has_thunder & (tstm_prb >= cfg["tstm_widespread"])

                        # Determine associated system intensity using matching QPF indices criteria
                        inten_plus = (qpf_in >= cfg["qpf_heavy"])

                        # Apply vectorizations across valid combinations
                        for mask, cov in [(t_iso, "Iso"), (t_sct, "Sct"), (t_num, "Num"), (t_wide, "Wide")]:
                            if np.any(mask):
                                idx_norm = self.getIndex(f"{cov}:T:<NoInten>:<NoVis>:", keys)
                                idx_plus = self.getIndex(f"{cov}:T:+:<NoVis>:", keys)
                                updated_wx[mask & ~inten_plus] = idx_norm
                                updated_wx[mask & inten_plus] = idx_plus

                    # Execution Tier 2: Stratiform Precipitation Processing (Mask out Thunder points)
                    stratiform_precip = has_precip & ~has_thunder
                    if np.any(stratiform_precip):
                        p_schc = stratiform_precip & (pop < cfg["pop_chance"])
                        p_chc = stratiform_precip & (pop >= cfg["pop_chance"]) & (pop < cfg["pop_likely"])
                        p_lkly = stratiform_precip & (pop >= cfg["pop_likely"]) & (pop < cfg["pop_definite"])
                        p_def = stratiform_precip & (pop >= cfg["pop_definite"])

                        # Intensity distribution arrays. Three qualifiers:
                        # "-" (light, the default/baseline tier), "m"
                        # (moderate), "+" (heavy) - confirmed correct;
                        # "<NoInten>" (plain "R"/"S" with no suffix) was
                        # tried here previously and was wrong for this tier.
                        i_light = qpf_in < cfg["qpf_moderate"]
                        i_mod = (qpf_in >= cfg["qpf_moderate"]) & (qpf_in < cfg["qpf_heavy"])
                        i_plus = (qpf_in >= cfg["qpf_heavy"])

                        # Vectorized verification loops mapping text qualifiers across matrix segments
                        for p_mask, p_cov in [(p_schc, "SChc"), (p_chc, "Chc"), (p_lkly, "Lkly"), (p_def, "Def")]:
                            for i_mask, i_int in [(i_light, "-"), (i_mod, "m"), (i_plus, "+")]:
                                combined_mask = p_mask & i_mask
                                if np.any(combined_mask):
                                    # Rain Segment Assignment
                                    r_mask = combined_mask & ~is_snow
                                    if np.any(r_mask):
                                        updated_wx[r_mask] = self.getIndex(f"{p_cov}:R:{i_int}:<NoVis>:", keys)

                                    # Snow Segment Assignment
                                    s_mask = combined_mask & is_snow
                                    if np.any(s_mask):
                                        updated_wx[s_mask] = self.getIndex(f"{p_cov}:S:{i_int}:<NoVis>:", keys)

                    # Execution Tier 3: Fog. Unlike thunder/precip, fog is
                    # allowed to coexist with whatever's already assigned at
                    # a point (per your call - fog + rain should both show).
                    # Points with no other weather yet get a plain single-
                    # type fog string. Points that already have rain/snow/
                    # thunder get the fog string appended as a second
                    # simultaneous weather type using AWIPS's standard "^"
                    # separator between simultaneous Wx types.
                    #
                    # ASSUMPTION FLAG: the "^" simultaneous-type separator is
                    # the standard AWIPS GFE convention, but - like "Wide"
                    # earlier in this file - it hasn't been independently
                    # confirmed against your local weather-type table.
                    # Confirm combined fog+precip actually renders as two
                    # types (not garbled/rejected) the first time you test
                    # this.
                    if np.any(has_fog):
                        fog_str = "Patchy:F:<NoInten>:<NoVis>:"
                        fog_idx = self.getIndex(fog_str, keys)

                        no_other_wx = updated_wx == no_idx
                        fog_only_mask = has_fog & no_other_wx
                        if np.any(fog_only_mask):
                            updated_wx[fog_only_mask] = fog_idx

                        fog_combo_mask = has_fog & ~no_other_wx
                        if np.any(fog_combo_mask):
                            # Vectorized: group by the small number of
                            # UNIQUE existing weather-type indices actually
                            # present under the fog mask, resolve each one's
                            # combined string/index once via getIndex, then
                            # assign to every matching point with a single
                            # numpy mask - instead of one Python-level
                            # getIndex call per grid point. On a domain with
                            # a handful of distinct weather types this is a
                            # handful of getIndex calls total, regardless of
                            # how many thousands of points are foggy.
                            unique_existing = np.unique(updated_wx[fog_combo_mask])
                            for existing_idx in unique_existing:
                                existing_idx = int(existing_idx)
                                try:
                                    existing_str = keys[existing_idx]
                                except Exception:
                                    existing_str = None
                                if existing_str and "F:<NoInten>" not in existing_str:
                                    combined_str = f"{existing_str}^{fog_str}"
                                    combined_idx = self.getIndex(combined_str, keys)
                                    updated_wx[(updated_wx == existing_idx) & fog_combo_mask] = combined_idx

                    # Store the resulting grid vector maps inside baseline GFE data frame.
                    # updated_wx is built as int16 during classification above
                    # (headroom against index overflow while accumulating
                    # combined fog+precip key strings), but GFE's Java side
                    # requires int8/byte specifically for WEATHER grids -
                    # handing it int16 throws a Java-side type mismatch.
                    # Cast right at the write boundary, with a loud warning
                    # if this period's key list actually grew past what
                    # int8 can address (would silently wrap/corrupt
                    # otherwise).
                    if len(keys) > 127:
                        self._log_warning(
                            f"WARNING: Step {i+1}/{total_periods} ({grid_tr}): {len(keys)} distinct "
                            f"weather-type keys this period exceeds int8's 127 - Wx grid indices will "
                            f"wrap and corrupt. Reduce fog/precip/thunder combination count if this occurs."
                        )
                    self.createGrid("Fcst", "Wx", "WEATHER", (updated_wx.astype(np.int8), keys), grid_tr)
                    periods_processed += 1

                except Exception:
                    self._log_warning(f"Step {i+1}/{total_periods} ({grid_tr}): FAILED with exception:")
                    self.log(traceback.format_exc())
                    continue

            self.log(f"Process complete. Effectively analyzed and assigned ({periods_processed}/{total_periods}) text grid segments.")

        except Exception:
            self._log_warning("execute() FAILED with an unhandled exception:")
            self.log(traceback.format_exc())
            self.statusBarMsg("NBM Oceanic Grid Builder failed - see generation log for the traceback.", "S")

        finally:
            # Popup always shows if anything went wrong (self._had_issues,
            # set by _log_warning - missing elements, skipped periods,
            # reverted thresholds, exceptions, etc.) regardless of the
            # Diagnostics checkbox, since that's a real problem worth
            # surfacing, not optional detail. For a fully clean run, the
            # popup only shows if Diagnostics is checked; otherwise a
            # quick status bar message confirms completion without
            # interrupting the forecaster every time the tool just works.
            if getattr(self, "_show_diagnostics", False) or getattr(self, "_had_issues", False):
                self._show_results_popup()
            else:
                self.statusBarMsg("NBM Oceanic Grid Builder complete.", "R")

    def _show_gui(self) -> Optional[Dict]:
        """
        Launch the parameter GUI.

        GFE typically already owns a live Tk root by the time a Smart Tool
        runs. Spinning up a second ``tk.Tk()`` (and a second ``mainloop()``)
        risks contention with that root - the same hazard
        ``_show_results_popup`` already guards against. Reuse the existing
        root via a modal ``Toplevel`` when one is present, and only fall
        back to creating a standalone ``Tk()`` root when running outside
        GFE entirely (e.g. standalone testing).
        """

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


__all__ = ["Procedure"]
