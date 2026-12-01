# awips-tools

AWIPS tools and procedures.

## Contents

The cyclone phase space project (the AWIPS derived parameters, the live global map, the article and the forecasters' guide) moved to its own repository, [jkrek17/cyclone](https://github.com/jkrek17/cyclone), with its site at https://jkrek17.github.io/cyclone/.

| Path | What it is |
|---|---|
| `GFE/` | GFE procedures, smart tools and shared utilities. |
| `legacy_tools/` | Earlier versions kept for reference; see `legacy_tools/VERSION_CONTROL.md`. |
| `tests/tcwind_jtwc/` | Parser goldens, Python/JavaScript parity, and the GTCM verification. |
| `GFE/procedures/TCWind_JTWC.py` | Builds GFE Wind grids from JTWC tropical cyclone warnings. See below. |
| `GFE/procedures/CreateXML_WindHazards.py` | Builds a PGEN XML of 34-47, 48-63 and 64+ kt wind polygons for F000-024 and F024-048, plus the pmsl Lows and their track, to overlay in D2D while writing the High Seas text. See below. |
| `tests/create_xml_windhazards/` | Harness test for that procedure, and a synthetic case it plots straight from the written XML. |
| `GFE/procedures/CreateXML.py` | The site's chart XML procedure, now filling isobars and Highs/Lows from 17N up to the GFE grid's edge from a seam-matched model blend. See below. |
| `GFE/utilities/PressureGapFill.py` | The gap-fill module that does it. |
| `tests/pressure_gap_fill/` | Its checks, an end-to-end run of CreateXML.py, and a synthetic WPAC plot. |
| `GFE/procedures/Blend_WindGustWavePmsl.py` | Blends Wind, WindGust, WaveHeight and pmsl from one set of model weights, using each model's newest complete run; writes nothing if any model grid is missing or empty. |
| `GFE/procedures/Make_BestWind.py` | Builds the whole marine 10 m Wind grid: GFS/ECMWF blend (weighted by agreement with their 12 h and 24 h older runs, plus 0.3 x spread), then a ramped storm-core lift and an optional HF core targeted by GFS 925 mb wind x stability. Run over an ocean edit area. |
| `GFE/procedures/NBM_Wx.py` | Marine Weather Grid Builder (NBM Oceanic): builds 6-hour Fcst Wx grids from NBM Oceanic PoP6, the 6-h thunder chance (by default the two 3-h TstmPrb3 combined as 1-(1-p1)(1-p2), 5-cell neighbourhood max, Iso 15 / Sct 25 / Num 40 / Wide 55, tuned against GOES lightning) and 6-h QPF, with showers alongside thunder; showers (RW) where NBM sea minus air is 9 F or more and steady rain (R) elsewhere, snow by wet-bulb, small patches folded away; copies NBM visibility into Fcst Visibility and adds patchy fog below a visibility threshold. Needs a `NBMOceanic` entry in `model_aliases.py` (Jason's AWIPS copy has it; this repo's does not yet). Test: `tests/nbm_wx/`. |
| `tests/blend_wind_gust_wave_pmsl/` | Its scenario checks on a fake GFE, and a run on the newest real GFS and ECMWF data with maps. |
| `web/TCWind_JTWC/` | Google Apps Script web app for that tool: live JTWC and NHC bulletins, a best-track archive, and the verification findings. |
| `web/HFArchiveExport/` | Google Apps Script web app that exports the restricted HF low sheet as CSV for `tools/publish.py`. |
| `data/hf_lows/` | CSV exports of the hurricane force extratropical low archive workbook, committed here on purpose (see below). |
| `tools/build_hf_lows.py` | Normalizes those CSVs into the site data under `docs/data/`. |
| `tools/publish.py` | Production path: fetches, builds, reports the delta, and (on request) deploys to the NOAA web root. |
| `docs/` | The HF extratropical low archive site. GitHub Pages serves it as a development preview; production is a separate copy on a NOAA web server. |
| `flat/` | Generated. The same site collapsed into one directory for upload UIs that cannot take folders. Never edit by hand - see below. |

## HF extratropical low archive site

A static page for browsing and summarizing hurricane force extratropical lows in
the North Atlantic and North Pacific - tracks, climatology charts, a searchable
event table, and a data quality report. See `docs/README.md`.

There are **two environments**, deliberately kept apart. Both build the same
`docs/` from the same code; they differ only in where the data comes from and
where the result is served. See "Which environment am I looking at?" below
for how to tell them apart on the page itself.

### Development: this repo + GitHub Pages

This repo is public, and the two decades of hand-entered archive CSVs under
`data/hf_lows/` are committed to it - that's intentional, confirmed by the
archive's owner, not an oversight. Edit, commit and push here; a GitHub
Actions workflow (`.github/workflows/pages.yml`) rebuilds `docs/` from those
committed CSVs and publishes it to GitHub Pages on every push to `main`. That
workflow also runs `html-validate` over `docs/` before publishing - the same
check (and defaults) the forecaster's downstream `ocean-weather-gov` CI runs
- so an invalid page fails here instead of blocking their merge request.

```bash
# 1. export each basin tab of the workbook over the CSVs in data/hf_lows/
# 2. rebuild the site data
python3 tools/build_hf_lows.py
# 3. commit both the CSVs and docs/data, then push - Actions does the rest
```

Preview locally with `python3 -m http.server 8000 --directory docs`.

This published Pages site is a **preview of the code and of whatever data
happens to be committed** - it is not the operational page, and it can lag or
lead the real archive depending on when someone last exported and committed.

### Production: `tools/publish.py` + the NOAA web server

The operational page lives on a NOAA web server the forecaster controls, and
the code reaches it by hand - copied out of this GitHub repo, not deployed
from it. **GitHub is not in the production path at all**: nothing there
pulls from GitHub, calls its API, or depends on Pages, Actions, or the
service being reachable. A GitHub outage, a policy change, or the repo going
private or disappearing cannot take the operational page down.

Data reaches production through `tools/publish.py`, which wraps the whole
workflow - fetch, build, review, deploy - into one deliberate command. It
never runs `git` and never needs a Google account, OAuth token or service
account: the sheet stays restricted to "anyone in NOAA", and it fetches
through a companion Apps Script web app (`web/HFArchiveExport/`, run by
someone who already has the sheet open) rather than reading the sheet
directly. Every publish is a decision a human makes after reading a
plain-English delta report - see "Publishing" below.

### Which environment am I looking at?

The page cannot know for certain which copy it is, but it makes a good-faith
guess and says so:

- A small **"Preview build"** or **"Local build"** marker appears next to the
  "Experimental" badge in the masthead when the page is served from a
  `*.github.io` host or from `localhost`/`127.0.0.1`. No marker at all means
  the page believes it's production (any other hostname) - it is never shown
  on the real NOAA server.
- The **Method** tab's footnote (below "Rebuilding") always states when the
  page was built, from which git commit (or "commit unknown" - expected on
  the production server, which is a plain code copy with no `.git`
  directory), and whether the data was fetched via Apps Script or built from
  CSVs already on disk.

If two people are looking at different numbers, check these two things
before anything else.

## Publishing

### One-time setup - pick one of two input modes

- **Fetch from the sheet automatically.** The sheet can't be link-shared, so
  the anonymous CSV export URL won't work; instead have the sheet owner deploy
  a small Apps Script web app that exports each tab as CSV over HTTPS
  (`?token=...&tab=atl|pac`), deployed "Execute as: Me" / "Who has access:
  Anyone" so the sheet itself never has to leave "anyone in NOAA". Then set:

  ```bash
  export HF_EXPORT_URL="https://script.google.com/macros/s/AKfycb.../exec"
  export HF_EXPORT_TOKEN="<the shared secret the Apps Script checks>"
  ```

  or put the same two values in `tools/publish.local.json` (already
  gitignored - the token is a secret and must never land in a commit):

  ```json
  {"url": "https://script.google.com/macros/s/AKfycb.../exec",
   "token": "<the shared secret the Apps Script checks>"}
  ```

- **Export by hand.** Download each basin tab as CSV (File > Download > Comma
  Separated Values) into `data/hf_lows/` yourself, and always run with
  `--no-fetch`. No setup needed, and it works today even before the Apps
  Script exists.

Both modes feed the same build, review and deploy steps below.

### Normal workflow

```bash
python3 tools/publish.py                        # fetch, build, print what changed
python3 tools/publish.py --no-fetch              # same, but build from CSVs already on disk
python3 tools/publish.py --deploy /var/www/hf    # also publish, after you type y to confirm
python3 tools/publish.py --deploy /var/www/hf --yes   # publish with no prompt, e.g. from cron
```

Run it without `--deploy` first and read the report before deciding anything:
events added, removed or modified (with dates and basins for the additions),
any season whose event count moved, data-quality notes that appeared or
disappeared, and the total event/fix counts before and after. "No changes"
means the sheet hasn't moved since the last publish - that's the common case
and it says so in one line.

Only pass `--deploy PATH` once that report looks right. It copies `docs/`
into an existing web root as one atomic directory swap, so the live site is
never caught half-updated mid-copy, prints exactly what it wrote, and leaves
anything already in that directory that the site doesn't own untouched.
Without `--yes` it shows the delta report and waits for you to type `y`.

### Flat deploys (`--flat`)

Some web servers are only reachable through an upload UI that takes
individual files, not a directory tree - it cannot recreate `docs/`'s
`assets/` and `data/` subdirectories. `--flat` handles that: it writes every
file directly into the target with no subdirectories, and rewrites the
deployed copy of `index.html` so its `src=`/`href=` references point at the
bare filenames instead. `docs/index.html` itself is never modified - only the
copy written to the target.

```bash
python3 tools/publish.py --no-fetch --deploy /var/www/flat --flat --yes
```

Before writing anything, `--flat` re-checks the assumption that makes
flattening safe - no two files share a basename, and no CSS/JS outside
`index.html` hardcodes an `assets/...` or `data/...` path - and refuses to
deploy, naming exactly what it found, if either check fails.

A copy of that flattened build is committed to this repo as `flat/`, so the
files can be browsed and downloaded one at a time from GitHub without running
the tool. It is generated output: edit `docs/`, never `flat/`. Regenerate it
with

```bash
python3 tools/publish.py --no-fetch --deploy flat --flat --yes
rm -f flat/.awips-publish-manifest.json
cp docs/data/hf-lows.js docs/data/hf-lows.json docs/data/qc-report.txt flat/
```

The last line matters: a rebuild stamps a fresh `generated` timestamp into the
three generated data files, so copying `docs/`'s versions across keeps the two
trees byte-identical and the CI drift check quiet. That check compares `flat/`
against `docs/` on every push and fails if they diverge, since a stale `flat/`
would quietly hand someone the wrong files to upload.

Don't point a flat deploy and a normal deploy at the same directory. Each
mode leaves the other layout's files in place unless this tool's own manifest
in that directory already tracks them (i.e. this tool made the previous
deploy there in the *other* mode); mixing them can leave stale files sitting
next to the current site, and `--flat`/normal will warn if it finds files
that look like the other layout in the target. Use a dedicated directory
per layout.

### Moving to cron

Once you trust the report, drop the confirmation and let it run unattended:

```cron
0 6 * * * cd /path/to/awips-tools && python3 tools/publish.py --deploy /var/www/hf --yes >> /var/log/hf-publish.log 2>&1
```

It exits non-zero on any failure (a bad fetch, a bad deploy target) and 0
otherwise, whether or not anything changed - point cron's mail, or whatever
alerts on a non-zero exit, at it, and watch the log for a while before fully
trusting an unattended run.

## TCWind_JTWC - a gridded wind field for JTWC tropical cyclones

**EXPERIMENTAL. NOT OPERATIONALLY VETTED.** Every grid needs forecaster review
before it informs any product.

### The problem

When a tropical cyclone threatens the Atlantic or East Pacific, NHC issues two
things: the TCM text advisory, and a **gridded** TCM built from it. OPC ingests
that grid directly and blends it into the Fcst wind field.

JTWC issues only the text. For the NW Pacific there is no grid, so there is
nothing to ingest, and the forecaster is left constructing a tropical wind
field by hand, or doing without.

**This project builds the missing grid.** It reads the JTWC warning text and
constructs the wind field the bulletin describes, using NHC's own GTCM/WTCM
vortex model rather than inventing a new one, so a WestPac grid looks and
behaves like the Atlantic and East Pacific grids a forecaster already knows.

### What is here

```
GFE/procedures/TCWind_JTWC.py      the GFE procedure - the operational deliverable
web/TCWind_JTWC/                   Apps Script web app: live tool, archive, findings
tests/tcwind_jtwc/                 parser goldens, Python/JS parity, GTCM verification
.claude/skills/clasp/              how to deploy the web app
```

#### The GFE procedure

`TCWind_JTWC.py` fetches tropical cyclone forecast text from the AWIPS text
database, parses it, builds a wind field per forecast hour, and inserts it
over the background wind grid. It reads two products across four basins:

| Basin | Product | AWIPS PILs | Parser |
|---|---|---|---|
| WP | JTWC WTPN warning | `NFDTCPWP1-5` | `parseJTWC()` |
| AT | NHC TCM forecast/advisory | `MIATCMAT1-5` | `parseTCM()` |
| EP | NHC TCM forecast/advisory | `MIATCMEP1-5` | `parseTCM()` |
| CP | CPHC TCM forecast/advisory | `HFOTCMCP1-5` | `parseTCM()` |

Both parsers return the identical `(taus, header)` shape, so everything
downstream is shared and knows nothing about which product produced it.
`parseBulletin()` chooses the parser by inspecting the text, not by trusting
the bin the bulletin arrived in — an office can put anything in any PIL, and a
wrong guess would yield a confident parse of the wrong shape rather than an
error. The dialog's **Basins:** checklist starts with nothing ticked; tick
one or more, and every slot in each is read. A storm crossing between
basins is often in both centers' bulletins for a while; the newer one is
used and the status bar says so.

JTWC's WestPac is the case with no gridded alternative and the reason this
tool exists. **NHC and CPHC do publish a gridded TCM**, and AWIPS already
ships `TCMWindTool` to consume it — for those basins that grid stays
authoritative, and this is a text-only fallback and cross-check rather than a
replacement. `VORTEX_METHOD` selects `"gtcm"` (the shipped
default) or `"perquad"` (the retired per-quadrant construction, kept only for
comparison). Tunables are at the top of the file and are deliberately not
exposed in the dialog: none of them is a per-run decision.

The parser and vortex math have no AWIPS dependencies, so the file runs
standalone for testing.

The dialog's "Run test case" toggle runs the procedure end to end against a
bundled real bulletin, translated onto the office's own grid and rebased onto
"now" — useful for confirming the install and seeing example output with no
live storm in the text database (outside NW Pacific season, or between
storms). It always writes to the preview grid only, never Fcst Wind.

**Your background is left alone.** Inside a storm's 34 kt radius the
warning's winds replace the Fcst Wind. Outside it they fade to nothing by
1.5 times that radius and only raise the wind where yours is weaker - a
front's gales next to the storm, or another gale area, come through
exactly as you drew them. (An earlier version capped every wind of 30 kt
or more to 30 kt out to five times the 34 kt radius.)

#### pmsl: the storm where the warning has it

With **Also move the storms in pmsl to the warnings:** on (the dialog
default), the same run moves each storm in the Fcst pmsl grids, too. Before,
the Wind grids followed the warning but the isobars stayed wherever the model
had put the storm.

![pmsl preview](docs/img/tcwind_pmsl_preview.png)

*The real KROVANH warning, with a synthetic Fcst pmsl that has the storm
1.5 degrees northeast of it all along the track. Top: Fcst pmsl. Bottom: the
`pmslJTWC` preview the run wrote. At tau 0 the low is 994 mb, the
bulletin's.*

For every existing Fcst pmsl grid inside the warnings' valid periods, at its
own time:

1. The grid's own low near the warning position is found, at its center
   between gridpoints with the environment's tilt taken out, and the
   symmetric part of it removed. The ridge or trough around it stays.
2. The warning's vortex is implanted at the warning position, its pressure
   built through gradient-wind balance from the same fitted wind profile the
   Wind grids use, so the isobars and the winds agree.
3. One intensity scale per storm, fixed at the earliest grid so the tau-0
   central pressure is the bulletin's, is carried through the rest.

It writes where Wind writes: the `pmslJTWC` preview grid by default, or Fcst
pmsl behind the same acknowledgement as Fcst Wind. It only touches pmsl grids
that already exist, at their own cadence. Storm-times below 34 kt are left
alone, as in the Wind grids. A storm just south of the grid still has its
outer isobars moved, and CreateXML's gap fill moves the same storm the same
way south of the grid edge, so the two meet.

Things to know:

- **Later intensities follow the warning's winds.** The depth at every time
  comes from the forecast wind profile, through the tau-0 scale. A storm
  whose wind field broadens deepens with it, so it can come out deeper than
  a pressure-wind table would put it: in the picture, KROVANH at 45 kt with
  a 190 nm NE gale radius is 983 mb at tau 48.
- **A grid low on the domain edge is not removed**, because half a vortex
  cannot be removed symmetrically. The status bar names any storm for which
  no grid low was found, so a second low there can be looked for.
- **It is stable when run again.** A second run finds the first run's storm
  and puts it back where it was, to within 0.5 mb.
- **It needs `TCPressure.py`** installed as a GFE utility. Without it the
  Wind grids are built as before and the status bar says pmsl was left
  alone. The AWIPS export bundle ships it.

#### Days 6-7: forecaster points past the warning

![Days 6-7 extension](docs/img/tcwind_days67_extension.png)

*The real KROVANH warning ends at 120 h. Two forecaster points carry it to
168 h, the last extratropical at 985 mb with gales mostly east of the
center. The Wind and pmsl preview grids follow; the gale areas fall short
of the entered radii (see below).*

Warnings stop at 120 h. With **Forecaster points past the warning
(days 6-7):** set to **Edit**, a second dialog per storm takes up to four
points after the warning's end: valid time, position, max wind, the four
34 kt radii, an optional central pressure, and an **extratropical** flag.
They are appended to the warning's track, so the Wind and pmsl grids run to
the last point. They are saved per storm and pre-filled next time; **Use
saved** (the default) applies them without the dialog, and a point a newer
warning covers is dropped.

- **Central pressure** sets the pmsl depth at that point. From the warning's
  end it takes over gradually, so the depth does not jump.
- **Extratropical** lets the wind fit follow a one-sided gale field much
  further than a tropical storm's fit is allowed to. It still cannot make
  gales vanish on the weak side. It also flags the point the way a
  warning's own transition is flagged, so **Subtropical / extratropical
  systems: Skip** leaves it out, and **Include** (the default) now moves
  such storms in pmsl too, not just Wind.
- **Broad, weak gale fields come out too small.** This is a limit of the
  wind fit, not of the extension: a 35-45 kt storm whose gales reach far
  out cannot be fit, and its 34 kt extent falls well short (KROVANH at
  35 kt: 120 nm reported, about 40 nm built). Extratropical storms are
  often exactly this.
- The points live in `~/.TCWind_JTWC_extensions.json` by default; set
  `EXTENSION_STORE` to a shared directory so they survive a shift change.

#### The web app

Three pages, served from one Apps Script deployment:

| page | what it is for |
|---|---|
| `?page=live` (default) | the five live JTWC bulletins, parsed, on a map, with the fit diagnostics |
| `?page=archive` | 220 real storms across three basins, replayed through the same code, with a cross-storm comparison tab |
| `?page=findings` | a plain-language summary of what the verification shows, and the full technical detail behind it |

`Vortex.html` is the single client-side source of truth for the wind-field
math and the parser. `Theme.html` is the single source for the design system.
`Help.html` is the single source for the glossary that all three pages
hover-link technical terms to. Every page includes all three. This is not
stylistic: duplicated logic has caused several real bugs in this project,
including a second `resolveRmax()` that disagreed with the first and a second
colour palette. Do not add a new copy of anything already in one of these
files.

`Code.gs` must keep its own server-side parser, because Apps Script cannot
include an HTML file's script server-side. `parserFingerprint()` and
`checkParserParity()` exist to detect that copy drifting.

#### The archive

220 storms from IBTrACS post-season best track, browsable and comparable:

| basin | agency | seasons | storms |
|---|---|---|---|
| West Pacific | `jtwc_wp` | 2005-2024 | 100 |
| North Atlantic | `hurdat_atl` | 2004-2024 | 63 |
| East Pacific | `hurdat_epa` | 2004-2024 | 57 |

The season cutoffs are not arbitrary: 64 kt radii are reported as zero
everywhere before those years in the respective basins, so an earlier storm
would show the tool "failing" when there is simply nothing to compare against.

The archive exists so the tool can be evaluated on cases where the answer is
known. Best track carries what a live bulletin never does: observed RMW, ROCI,
the storm-nature flag, and distance to land.

### What the field is, and how it is built

The field is built with NHC's own GTCM/WTCM vortex model, implemented from the
*Gridded TCM Users Guide v1.9.1* (Santos & DeMaria, 4 Dec 2023): one symmetric
modified Rankine vortex plus a wavenumber-1 motion asymmetry (Schwerdt 1979),
with the size parameters fit by weighted least squares against the reported
quadrant radii. Using NHC's own construction rather than inventing one is the
point: structural consistency across basins is worth more here than any local
improvement.

Two things worth understanding before reading the output:

- **The field does not pass exactly through the reported radii, by design.**
  GTCM minimises *wind* error, not radius error, because forcing the radii
  produces unrealistic structure (the guide says so explicitly). The earlier
  per-quadrant construction did hit every ring exactly, and produced a field
  with a kink at each quadrant boundary; the trade toward a physically
  coherent field was made deliberately, and both halves of that trade are on
  the Findings page.
- **Reported radii are quadrant maxima; the vortex targets the quadrant
  average**, per the guide's own conversion factor. Modelled rings therefore
  sit inside the reported ones by design. That is the model working as
  specified, not an error, and it is the single most misread number in the
  output.

Two documented departures from the guide, both commented where they occur:

1. The profile is tapered beyond the modelled 34 kt radius so the GFE insert
   terminates. NHC's own grids are simply left missing out there.
2. The guide's boundary-layer / land-roughness reduction is **not**
   implemented. The field is marine exposure everywhere and is too strong
   over land.

### What the evidence actually shows

The `?page=findings` page is the source of truth for this, not this file.
Numbers are deliberately not repeated here: they change every time the
verification script is re-run against a refreshed archive, and a number
copied into this README would drift out of date silently. Read the Findings
page for the current figures behind each of these plain statements:

- The field is coherent, and built from the warning text alone, with no
  observations and no climatology beyond the guide's own fitted shape.
- It predicts withheld radii with real, measurable skill: fit to some of a
  bulletin's reported radii, it can predict a radius withheld from the fit.
- On that same held-out test it is **not** more accurate than the
  per-quadrant construction it replaced, and it misses a real share of 64 kt
  targets outright, something the per-quadrant construction never does.
- Modelled rings sit inside the reported radii by design, for the
  quadrant-maximum/quadrant-average reason above, not because of a fitting
  error.
- Accuracy is measurably worse for storms undergoing extratropical
  transition than for purely tropical ones.
- The field is untested over land and against any real observation (buoy,
  aircraft, scatterometer). Everything is measured against post-season
  best-track analyses, which are themselves a reanalysis product, not ground
  truth.

See Findings' "In one minute" section for the current numbers behind each
point above, and its "Technical detail" section for the estimator
definitions, the caveats, and this page's own list of what it asked for and
did not get.

### Known gaps

- No land-roughness reduction; the field is too strong over land.
- Forecast hours are unverified: every check scores against best-track
  analysis times, not forecast bulletins.
- The outer taper is a local heuristic, not a documented part of GTCM.
- No comparison against any real wind observation, of any kind.

### Running the checks and deploying

```bash
pip install numpy
python3 tests/tcwind_jtwc/test_parser_golden.py       # parser vs committed fixtures
python3 tests/tcwind_jtwc/compare_py_js.py            # Python vs both JS ports
python3 tests/tcwind_jtwc/validate_pages.py web/TCWind_JTWC/*.html
python3 tests/tcwind_jtwc/test_procedure_harness.py   # the GFE Procedure, end to end, outside AWIPS
python3 tests/tcwind_jtwc/verify_gtcm.py              # regenerates the findings data
```

The first four are hermetic: real bulletins are committed, so they need only
numpy and node, with no network. They are worth running before every push.
`verify_gtcm.py` regenerates `tests/tcwind_jtwc/data/gtcm_findings.json`,
which is what the Findings page displays; that page hardcodes no statistics
of its own.

See `tests/tcwind_jtwc/README.md` for the full suite (thirteen scripts, what
each one answers, and the fixtures behind them), and
`web/TCWind_JTWC/README.md` for the web app's own files, its "one copy of
everything" rule, and its own pre-push checks.

To deploy the web app, see `.claude/skills/clasp/SKILL.md` for the full
non-interactive `clasp` flow, including from a container. Briefly:

```bash
cd web/TCWind_JTWC
clasp login && clasp push
clasp list-deployments
clasp deploy -i <existing deployment id> -d "what changed"
```

`clasp deploy` **without `-i` mints a new deployment with a new URL**, leaving
everyone holding the old link on the old build.

`BestTrackData.gs` (~2 MB) is generated by `prep_besttrack_data.py`. Never
hand-edit it.

## CreateXML_WindHazards - warning wind polygons as PGEN XML

`GFE/procedures/CreateXML_WindHazards.py` writes **one** PGEN XML per run
holding, for each of the F000-024 and F024-048 periods, closed polygons for
the 34-47, 48-63 and 64+ kt wind bands, plus the mean sea level pressure
**Lows** and the **track** they trace. It appears under GFE's **Consistency**
menu.

Four layers, so each piece can be switched on or off in D2D on its own:

| Layer | What is in it |
|---|---|
| `F000-024` | that period's three overlapping band polygons |
| `F024-048` | the same for the second period |
| `Lows` | every plotted Low, with its pressure and forecast hour |
| `Track` | the line through the Lows that carry from one plot time to the next |

It is a background field to overlay in D2D while writing the High Seas text:
a guide to what the grids hold, on the same screen as the text, instead of a
second screen showing the grids themselves. The text is far coarser than the
grids - quadrants, semicircles and boxes around a low, not gridpoints - so the
outline is deliberately smoothed and simplified into something that can be read
off and written down. What that does not excuse is an area disappearing
quietly: every contour the noise filters drop is named, with its size, on the
status bar.

The band labels follow the **Marine Weather Forecast Viewer**'s warning
legend - Gale 34-47, Storm 48-63, Hurricane 64+ - so this overlay and the
viewer's rendering of the issued text read the same way, and the colors follow
the usual marine warning convention: yellow gale, orange storm, red hurricane
force. Sub-gale is not drawn; adding `("SubGale", "<34", 0.0)` to `WIND_BANDS`
would draw it.

It follows `CreateXML.py`: it subclasses `A2GraphicsFunctions` and leaves the
product, layer, pressure extrema and `storeXML` work to the site's own
`XmlUtils`/`MathUtils` and the `A2GraphicsConfig` dictionaries (`outDir`,
`pgenProd_dict`, `pgenAttr_dict["Features"]`).

![Synthetic case](docs/img/createxml_windhazards_synthetic.png)

*Both panels are drawn from the XML the procedure wrote, not from the fields -
see `tests/create_xml_windhazards/plot_synthetic_case.py`.*

### The cycle

`Cycle: Auto` takes the most recent 00/06/12/18Z cycle at or before now, so a
20Z run uses 18Z. Naming a cycle explicitly takes the most recent occurrence
of that hour at or before now - asking for `18z` at 05Z means yesterday's 18Z.

All times are UTC, and epoch seconds come from `calendar.timegm`, not
`datetime.timestamp()`, so the workstation's `TZ` cannot shift which grids get
read.

### The bands

Each period's polygons come from the **per-gridpoint maximum** Wind magnitude
over whatever grids the inventory holds in the window, so the grids set their
own cadence, and a polygon covers anywhere reaching that force at any point in
the period.

Grids are read **one at a time**, taking `wind[0]` explicitly the way
`CreateXML.py` does. A vector read is `(magnitude, direction)`, and direction
runs to 360 - so anything that maxes across that pair, or mistakes a
`(2, ny, nx)` array for two scalar grids, puts a direction into the contours
and reports hurricane force at every gridpoint. `MAX_PLAUSIBLE_WIND_KT` is a
tripwire for exactly that: a period peaking above it draws nothing and says so,
rather than banding the whole basin.

A band's polygon is the closed contour at its **lower** bound, so **the bands
overlap**: the 34-48 polygon is the whole gale-or-greater area, with the 48-64
and 64+ polygons nested inside it. A PGEN `Line` cannot carry a hole, and
overlapping closed contours are how these charts are drawn anyway.

That field is lightly smoothed (`SMOOTH_PASSES`), optionally zeroed over the
`Land` edit area, then contoured. Contours below `MIN_POLYGON_AREA_DEG2`
(1 sq deg, roughly a 60 x 40 NM box at high-seas latitudes) or
`MIN_POLYGON_POINTS` are dropped as noise **and reported**; longer ones are
decimated to `MAX_POLYGON_POINTS` so the result stays editable in PGEN.

A contour that comes back on itself is emitted `closed="true"`. **One that runs
off the edge of the domain is not** - closing it would join its two ends with a
chord straight across the chart, so it is drawn as an open line and kept on its
length (`MIN_OPEN_LINE_DEG`) rather than an area that means nothing for an open
line. A contour with an implausible jump in it, such as a wrap in the
longitudes, is split at the gap rather than drawn across it
(`MAX_POINT_JUMP_DEG`).

### The Lows and the track

**The pmsl inventory decides when Lows are plotted** - nothing is forced onto a
schedule. `getGridInfo` is asked what exists over the selected span and those
are the plot times, so a database with a gap simply yields fewer Lows instead
of a run of "missing grid" warnings. They are then thinned to no closer than
`LOW_INTERVAL_HRS` (6 h), so an hourly database doesn't put 49 Lows on the
chart. If a site has no working `getGridInfo`, it falls back to every 6 hours.
Highs are not plotted.

Three dialog options control what reaches the chart. **`Lows every:`** thins the
plotted Low *symbols* to 6, 12 or 24 h apart, or `Off` drops the Lows and track
entirely; **`Hour labels:`** drops the `F0xx` text beside each mark; and
**`Low track:`** drops the line while keeping the marks. The track is always
built from every position read (`TRACK_INTERVAL_HRS`), so drawing a mark once a
day still leaves a complete line through the low rather than three points in 48
hours.

The Lows are joined into **tracks** by nearest-neighbor matching from one plot
time to the next: shortest distance first, so two tracks never claim the same
Low, and anything unmatched starts a track of its own. A Low may move
`TRACK_MAX_MOVE_NM` (600 NM) between plots and still count as the same Low -
scaled up when a missing grid widens the gap - and a Low seen only once is not
a track. Lows weaker than `TRACK_MAX_PRESSURE` are plotted but not tracked.
Ranges are computed across the dateline correctly, for the Pacific.

The four layers collapse into one `Default` layer when the basin's
`pgenProd_dict["saveLayers"]` is false. Layer names are the `LAYER_NAMES`
constant.

### Telling the periods apart

`Color by:` chooses which dimension carries the color:

| Setting | Color | Period shown by | Band shown by |
|---|---|---|---|
| `Band` (default) | `BAND_COLORS` - yellow gale, orange storm, red hurricane force | line pattern (`PERIOD_LINE_TYPES`: solid vs dashed) | color |
| `Period` | `PERIOD_COLORS` - cyan and blue, kept clear of the warning colors | color | line width (`LINE_WIDTH`) |

`Hatch fill: On` additionally fills each polygon with its period's hatch
pattern (`PERIOD_FILL_PATTERNS`) instead of leaving it as an outline. Every one
of those tables is a module constant at the top of the file - retune without
touching the logic.

### The PGEN activity

A real OPC chart's `Product` carries **`type` and `name`** - the same string
in both - and no `subType`:

```xml
<Product outputFile="Atlantic_HS_Surface.F000.xml" useFile="false"
         saveLayers="false" onOff="true" status="UNKNOWN" center="OPC"
         forecaster="jason.krekeler" type="Atlantic_HS_Surface(F000)"
         name="Atlantic_HS_Surface(F000)">
```

So this one builds `basin_long + "_" + ACTIVITY_AREA + "_" +
ACTIVITY_PRODUCT + "(" + ACTIVITY_FHR + ")"` and passes it twice, giving
`Atlantic_HS_WindHazards(F048)`. **`ACTIVITY_NAME` overrides that** - it is
`"Default"` at the moment, so the chart lands in PGEN's stock activity with
nothing to register while testing; set it to `None` to use the built name once
that activity exists in your list. Either way the run prints the activity it
used on the status bar. `ACTIVITY_PRODUCT` is `WindHazards` rather
than `Surface` **on purpose**: an activity is identified by that name, so
reusing `Surface` would store this chart over the real one.

The output file follows the real charts too - `<Basin>_<Area>_<Product>.<Fhr>.xml`,
the forecast hour after a dot, with no cycle or database in it.

### The `Line` element

The site's `XmlUtils` has no polygon writer to borrow (`CreateXML.py` only ever
asks it for contours, barbs, symbols and text), so `addLineToXml` emits the
PGEN `Line` itself - matched attribute for attribute against a Line from a real
OPC `Isobars` layer:

```xml
<Line flipSide="false" fillPattern="SOLID" filled="false" closed="true"
      smoothFactor="2" sizeScale="1.0" lineWidth="3.0"
      pgenCategory="Lines" pgenType="LINE_SOLID">
  <Color alpha="255" blue="0" green="255" red="255"/>
  <Point Lon="-175.639999" Lat="59.009998"/>
</Line>
```

Two details matter and are easy to get wrong: the points are `<Point Lon Lat>`,
**not** `<linePoints>`, and the color is a single `<Color>`, **not** `<colors>`.
PGEN cannot deserialize an activity holding elements it does not recognize -
that is what `unable to deserialize PGEN activity. Name is null` means. An
unfilled Line still carries `fillPattern="SOLID"`; the hatch pattern only
appears when the polygon is filled. The tests assert every one of those, so a
regression fails locally rather than in CAVE.

### Checking it without AWIPS

```bash
python3 tests/create_xml_windhazards/test_windhazard_xml.py     # 123 checks
python3 tests/create_xml_windhazards/plot_synthetic_case.py     # writes a PNG
```

The first fakes the AWIPS and A2Graphics surface - including an inventory the
procedure has to read - and drives `execute()` the way GFE would. The second
reuses those fakes over a synthetic deepening low, then plots **the XML that
run wrote** - every polygon, Low and track vertex in the picture is read back
out of the file. See `tests/create_xml_windhazards/README.md`.

## CreateXML gap fill - isobars south of the GFE grid

The OPC charts run to 17N but the GFE grid stops near 30N, so every isobar and
every pressure center between them - which is where the WPAC tropical cyclones
are - had to be drawn by hand. `CreateXML.py` now fills that strip.

![Gap fill](docs/img/createxml_gap_fill.png)

*Synthetic case, drawn from the XML the procedure wrote. Grey isobars come from
the GFE grid, orange from the models. Top: seam-matched. Bottom: the same
models with no seam matching, jogging at every crossing.*

### How

`GFE/utilities/PressureGapFill.py` fetches pmsl for the strip from the models
picked in the dialog through the `DataAccessLayer` - the route `OutOfDomainSpot`
already uses, with the same `gfs0p25`, `ecmwf0p25`, `Canadian-NH` and
`gefs0p50` locations - and blends them with equal weight.

The blend is then **seam-matched**. Along the grid's southern edge the model
pmsl is corrected to equal the forecaster's grid exactly, and the correction
fades out over `SEAM_FADE_DEG` (5 degrees) southward. Isobars cross the seam
without a jog, the edited grids stay authoritative where they exist, and the
models govern the tropics.

The module writes no XML. `CreateXML.py` passes each gap piece through **the
site's own** `smoothPressure`, `makePressureContours` and
`xmladdPressureContour` into the same Isobars layer, and the gap's Highs and
Lows through `findPressureExtrema`, `plotPeakPressureLocations`,
`xmladdPressureSymbol` and `xmladdPressureExtremaLabel` into the Features
layer. So the gap comes out in exactly the schema the rest of the chart uses.

### The dialog

| Option | Effect |
|---|---|
| `Fill south of grid:` | `On` (default) or `Off`, which draws the chart exactly as before |
| `Gap models:` | any of GFS, ECMWF, CMC, GEFS; default GFS + ECMWF, blended with equal weight |
| `Match TC warnings:` | `On` (default): tropical cyclones go where the JTWC / NHC / CPHC warnings have them, as deep as the warning says. `Off`: as the models have them |

A model that cannot supply the field is skipped, with the reason on the status
bar - no run valid at that time, no pmsl parameter, nothing over the gap. With
none left, the chart goes out unchanged. The models actually used, and their
run times, are on the status bar too.

### Tropical cyclones: matched to the warning

The models rarely have a typhoon where the warning puts it, or as deep, and
it was the forecaster who had to make the isobars agree with the TCM. With
`Match TC warnings:` on, each chart's gap carries every warned storm at **the
warning's position for that chart's valid time, at the warning's central
pressure**.

![TC match](docs/img/createxml_tc_match.png)

*Synthetic case, drawn from the XML the procedure wrote. The models put a
40 mb typhoon 200 nm from the warning position. Left: as the models have it.
Right: matched - the model's vortex is gone and the warning's is in its place,
949 mb against the bulletin's 950.*

`GFE/utilities/TCPressure.py` does the work, in three steps:

1. **Read the warnings** from the text database - every warning slot
   `TCWind_JTWC` knows, in every basin - with `TCWind_JTWC`'s own parser.
   Warnings more than 12 hours old are dissipated storms and are skipped.
   Each warning's track is interpolated to the chart's valid time. A chart
   outside a warning's span leaves that storm out rather than extrapolating
   it, and so does a storm the warning has already flagged subtropical.
2. **Remove the models' vortex.** Its center is found within 360 nm of the
   warning position, and the symmetric part of its pressure anomaly is taken
   out, leaving the environment - the ridge, a monsoon trough - in place.
3. **Implant the warning's vortex** at the warning position. Its pressure
   profile is built, through gradient-wind balance, from the same wind
   profile `TCWind_JTWC` fits to the warning's wind radii, so the isobars and
   `TCWind_JTWC`'s Wind grids agree. Warnings give a central pressure only at
   tau 0; one scale per storm, set there, makes the tau-0 central pressure the
   bulletin's and carries through the forecast.

All of this happens on the model blend, worked on a margin of about 12
degrees beyond the gap so both vortices are whole, **before** the seam is
matched. So the matched storm still meets the GFE grid without a jog.

The status bar says what was done for each chart, for example:

```
F024 TC TESTER at 19.5N 137.5E, 949 mb - model low 207 nm off (21.5N 140.5E), moved
```

It also says when no model low was found near the warning (the vortex is
added to the background as it stands), when a storm's center is in the GFE
grid rather than the gap, and when the bulletin's pressure gave an anchor
outside the sane range, so the vortex went in unanchored.

**A storm north of the grid's edge is the grid's.** CreateXML still moves it
in the model field, so its outer isobars in the gap follow the warning, but
it does not edit the GFE grid. The isobars meet cleanly at the seam when the
grid has the storm at the warning position, too.

### Details worth knowing

- **Blending and tropical cyclones.** Averaging models that place a TC 100 NM
  apart gives a broader, shallower low than any one of them. With
  `Match TC warnings:` on, that no longer matters for a warned storm: its
  vortex is replaced. It still applies to a low with no warning.
- **Speed.** GFS, ECMWF and GEFS come on plain lat/lon grids and are
  interpolated bilinearly, in a fraction of a second. CMC's `Canadian-NH` is a
  projected grid and goes through a triangulation, which takes a few seconds
  more with a storm to move.
- **The dateline.** The gap follows the longitude convention of the GFE grid
  it is given. A grid in `0..360` gets a `0..360` gap in one piece. A grid in
  `-180..180` gets `-180..180`, split at the dateline into two pieces that
  share the 180 column, so contours meet. Highs and Lows are found on the
  unsplit field, so a typhoon on 180 is one center.
- **The seam.** A High or Low within `SEAM_MARGIN_DEG` (1 degree) of the grid
  edge is left to the GFE grid, so no center is drawn twice. One within
  `EDGE_MARGIN_DEG` of the gap's other edges is an edge artifact, not a center,
  and is dropped - except a warned storm's own center: a typhoon at 17.5N,
  half a degree inside the chart's edge, keeps its L.
- **Parameter names differ between models.** `PMSL`, `PRMSL`, `MSLP`, `MSL` and
  `MSLMA` are tried in that order, at `0.0MSL` then `0.0SFC`. Whichever the DAL
  offers first is used, and Pa are converted to mb.
- `GAP_SOUTH_LAT` (17N), `GAP_RES_DEG`, `SEAM_FADE_DEG` and `GAP_MODELS` are
  constants at the top of the module.

### Installing

`python3 tools/export_createxml.py` builds
`dist/CreateXML_GapFill_<date>.zip`: the four files below, `INSTALL.md`, and
`CreateXML_changes.diff` - every change against the CreateXML.py the site
uploaded, which is what the repo's copy started from.

1. Put `PressureGapFill.py` and `TCPressure.py` next to
   `A2GraphicsFunctions.py`, in the GFE `userPython/utilities` tree.
2. `TCWind_JTWC.py` must be installed as a procedure: `TCPressure` uses its
   parser. Without it, the gap is still filled, the storms stay where the
   models have them, and the status bar says why.
3. Carry the `CreateXML.py` change into your production copy. The file here
   was committed as uploaded first, so `git show` on the gap-fill commit and
   then on the TC-matching commit gives the exact diff. The gap-fill commit
   has seven small hunks, five of them marked `# --- Gap fill`, plus two
   import lines and a line in the modification history. The TC commit adds a
   dialog row, an import, the warning read before the forecast-hour loop,
   and the storms passed to `buildGapPressure`. The uploaded copy had
   Windows line endings from its trip through email; the file now has Unix
   ones, so diff with `git diff --ignore-cr-at-eol` to see only the real
   changes.

### Checking it without AWIPS

```bash
python3 tests/pressure_gap_fill/test_pressure_gap_fill.py
python3 tests/pressure_gap_fill/test_createxml_gapfill.py
python3 tests/pressure_gap_fill/plot_gap_fill.py
python3 tests/pressure_gap_fill/plot_tc_match.py
python3 tests/tc_pressure/test_tc_pressure.py
```

See `tests/pressure_gap_fill/README.md`.
