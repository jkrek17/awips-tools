# Marine wind page (global)

A public web page, served at `/marine-wind/` on the public site, that shows a
blended 10 m wind forecast for the whole globe (0.25°, shown to 85N and 85S) on a
map that pans and zooms, and where forecasters should look. Buttons jump to the
OPC Atlantic (18–67N, 95W–10E) and Pacific (18–67N, 135E–115W) chart areas. The
blend was tuned and tested only on 30–67N in those two basins; the readout flags
points outside it.

| Layer | What it shows |
|---|---|
| Blended wind | base + min(k × member spread, 5 kt); k = 0.25, 0.15 at +24 h and earlier |
| Model agreement | ride (all models < 30 kt), agree, focus (split across 34 kt or a 10 kt range near gale), high impact (split across 48 or 64 kt) |
| Member spread | standard deviation of about 80 GEFS + ECMWF ENS member speeds |
| Ensemble chance | share of members at 34, 48 and 64 kt or more: GEFS + ENS plus the 51-member AIFS ensemble (Brier score 6% better at 34 kt and 11% at 48 kt on 265 hindcast cases) |
| Single models | GFS, ECMWF, AIFS |

Overlays: sea-level pressure, wind arrows, and lone-model signals (one model at
48 or 64 kt that neither other model has within about 50 km). Hovering a point
lists every value there.

Taken off the page on 6 Nov 2026 to cut clutter: model base and added wind (the
two parts of the blend), change since the run 24 h earlier, the deterministic
blend and its difference from the blended wind, the 34 and 48 kt edges and the
tested-area outline. The build still writes `mean`, `boost`, `trend`, `nomem`
and `nomemdiff` (verification scores `nomem`); the page skips downloading them.
The side panel sums up what is in view.

## Why this blend

Averaging three models flattens the peaks: the plain average forecasts only
about 70% of the gale area that verifies. Adding a quarter of the ensemble
spread restores it. Weighting the models by member support,
rather than equally, trimmed the error at 25+ kt by about 0.1 kt more on the
200 out-of-sample cases. The recipe was tuned on 145 hindcast cases (fall 2026 and
winter 2025–26) and held up on 200 cases it never saw (Mar–Apr 2025, Oct–Nov
2025, Mar 2026), scored against the GFS and ECMWF analyses and against buoys
and ships. The experiment write-ups are in the project files under
`wind-focus/experiment/`.

In testing, a lone hurricane-force signal verified 3% of the time and a lone
storm-force signal 17%. A lone storm-force signal verified 54% of the time
when half or more of the members also reached 48 kt.

## How it runs

```
marine_wind/
  pipeline/build.py     fetch one cycle from the AWS mirrors, compute, write data/
  pipeline/fetch.py     byte-range GRIB fetch and decode to the domain
  pipeline/domain.py    the grids (global, and the two OPC boxes)
  pipeline/build_coast.py  regenerate page/land.json (Natural Earth 50m land)
  page/                 the static page (index.html, style.css, app.js, scorecard.js, land.json)
  page/lib/             MapLibre GL JS 5.24.0 (BSD-3-Clause, same build as /ndfd/), kept here so the page needs no CDN
```

`.github/workflows/marine_wind.yml` checks every hour (at :30) and runs
`build.py --domain glob` for every 00, 06, 12 and 18 UTC cycle once its models and
the ECMWF ensemble reach the last lead on AWS (+168 h for 00/12 UTC, +144 h for
06/18 UTC, where the ECMWF IFS and ENS stop; about 7-8 h after the cycle). When a
check finds a newer cycle that only lacks its ENS (it lands 6-10 min after the IFS,
00/12 UTC about 07:43/19:43 UTC), it waits for it (up to 30 min) rather than stopping
until the next hour, so the 12 UTC draft is out about 20:05 UTC. A cycle
already published is not rebuilt, and "Publish public site" skips the runs that
published nothing. One global build
replaces the two basin builds: the pipeline always downloaded each model's whole
global GRIB record and cropped it, so the build time is set by the download and
the globe costs about what one box did (about 2 minutes a lead, 2.6 GB of memory).
The workflow force-pushes the output to the orphan branch `marine-wind-live`
under `latest/` (the globe in `latest/global/`, the two boxes cut from it in the
older format in `latest/` and `latest/npac/`). "Publish public site"
(`site_publish.yml`) then copies `page/` to `/marine-wind/` and `latest/` to
`/marine-wind/data/`.

Run it locally:

```
pip install -r marine_wind/pipeline/requirements.txt
python3 marine_wind/pipeline/build.py --domain glob --out marine_wind/page/data/global --boxes marine_wind/page/data
python3 -m http.server -d marine_wind/page 8000
```

`page/data/` is ignored by git.

## Data format

`data/global/manifest.json` lists the cycle, the grid (with the tested boxes),
the fields (name, scale, unit, offset) and the lead times, with the H and L
centres for each. `data/global/fFFF/NAME.gz` holds one field: 721 × 1440 uint8
(90N to 90S, 180W to 179.75E), row-major, north row first, each row stored as
differences from the cell to its west (mod 256) and gzipped. The page fetches
the 19 fields of a lead (about 3.5 MB) and undoes the differences with a running
sum. The stored value is `round((value + offset) × scale)`, except `msl`, which
is hPa − 900.

The older per-basin files (`data/manifest.json` + `data/fFFF.bin`, and the same
under `data/npac/`) hold every field of a lead in one file, ny × nx per field in
manifest order.

## The map

`page/app.js` draws on a MapLibre GL JS (WebGL) globe over the Esri World Ocean
basemap, styled like the site's `/ndfd/` page (top bar with the valid time,
layers panel, legend card, timeline). MapLibre, the shared look, the map setup,
the overlay canvas, the timeline rail and the land outline come from the globe
kit (`globe_kit/`, published at `/globe-kit/` and loaded as `../globe-kit/`; to
run the page locally, serve a folder with `marine-wind/` and `globe-kit/` side by
side). The page loads no map fonts. The field is
coloured in the browser into 256 px raster tiles made on demand from the grid (a
`mwfield://` tile protocol), with land (the kit's `land.json`) cut out of each tile so the
basemap's land and a sharp coast show; the GPU wraps them onto the globe.
Isobars, the hazard and warning lines and the lone-model outlines are contoured in the
browser once per lead and drawn as line layers. Text (H and L, isobar values,
lone-model labels, graticule labels) and the wind arrows go on a 2D canvas over
the map, leaving out anything on the far side of the globe or crowded on its rim.
The storm layers (from `storm.py`, live since #97) add two map layers (Best Wind,
the blend with storm cores ramped in from 6 Nov 2026 (Core Lifted before, still the storm warning line), storm core chance), the gale/storm/HF possible
lines contoured from the `hazard` bits, and the ensemble low tracks from
`tracks.json`: solid to the shown lead, dashed beyond, with the cone. The view is kept in the link (`#layer/lead/zoom/lat/lon`); older `?basin=npac`
links open the Pacific area. The Model scorecard opens for the basin the map is centred on.

## Outside the tested area (Oct 2026)

The blend, the storm-chance recalibration and the lone-model rule are applied
everywhere unchanged. `p48` and `p64` use each basin's table inside its OPC box
and the average of the two tables elsewhere. Nothing outside 30–67N in the two
basins has been tested; tropical cyclones are beyond what the recipe was built
for. The daily verification scores the tropics (18S–18N) and the Southern Ocean
(30–67S) alongside the two boxes so evidence builds up.

## North Pacific, recalibrated chances, run-to-run change (Oct 2026)

- `?basin=npac` shows the North Pacific (18–67N, 135E–115W, longitudes kept
  0–360 across the date line). The data workflow builds it from the same run
  into `latest/npac/`, published at `/marine-wind/data/npac/`. A hindcast on
  733 cases per basin (Sep 2025–Oct 2026) found the blend works there without
  retuning.
- `p48` and `p64` are the member shares recalibrated by basin and lead
  (`pipeline/calibration.json`, fitted on that hindcast against the GFS+IFS and
  IFS analyses). Raw shares stay in `p48raw` and `p64raw`. On months it was not
  fitted to, the recalibration cut the day 1–2 storm-force Brier error by about
  15% and later leads by 2–7%. `p34` stays the raw share, because buoys and
  ships say it is already about right.
- `trend` is the 3-model mean minus the run 24 h earlier at the same valid time.
  In the hindcast the truth fell back about a fifth of this change.
- Fields can carry an `offset` in the manifest: value = byte / scale − offset.
- The hindcast write-up is in the project files under `wind-focus/basins/`.

## Wider boxes (Oct 2026)

Both boxes now match the OPC 48 h surface chart areas: 18–67N, 95W–10E and
18–67N, 135E–115W (`pipeline/domain.py`; the Atlantic runs −95 to 10 across the
prime meridian). The blend, the storm-chance recalibration and the lone-model
rule were tuned and tested on 30–67N, 75W–0 and 30–67N, 160E–115W; the added
strips (subtropics, Gulf of Mexico, Caribbean, NW Europe, Sea of Japan) use them
untested. Tropical cyclones are outside what the recipe was tuned for.

## Daily verification

Daily scores are on the verification page (below). The older "Marine wind
verification" job (`verify/verify.py`, `marine_wind_verify.yml`) was retired in
Oct 2026 because the page covers the same scores; its last results stay on the
orphan branch `marine-wind-verify`.

## Model scorecard

The "Model scorecard" button opens how GFS, ECMWF and AIFS have handled the
pattern over the last 7 and 30 days, for the page's basin, by forecast day
(1 to 5). It is for awareness only and does not feed the blend: in a winter
2025–26 test on 151 North Atlantic runs, the model that had led over the past
3, 7 or 15 days was no more likely to lead the next run than its season-long
ranking already said, and weighting the blend by recent skill did not help.

| Field | Area | Scores |
|---|---|---|
| Sea-level pressure | the high seas the blend was tested on: 30–67N, Atlantic 75W–0, Pacific 160E–115W | RMSE; position and central-pressure error of analysed lows under 1000 hPa (matched within 800 km) and the share missed; 34 and 48 kt hit scores (CSI) for 10 m wind on open water |
| 500 mb height | 25–75N, Atlantic 130W–10E, Pacific 100E–110W (the basin plus upstream) | anomaly correlation against the ERA5 1990–2019 climatology, and RMSE |

Truth is the mean of the GFS and ECMWF analyses at 12 UTC, so no model is
scored against its own. The hit scores sit next to the pressure scores because
AIFS's smooth fields score well on pressure error but have the weakest storm
cores. A 30-day strip of the headline score shades days when all three models
did worse than their own usual, which points to a hard pattern rather than one
bad model.

```
marine_wind/scorecard/
  scorecard.py     score one 12 UTC valid day (or --backfill N days) into scores.json
  make_climo.py    one-time build of z500_clim.npz from WeatherBench 2's ERA5 climatology
  z500_clim.npz    500 mb height climatology, 12 UTC, 18–82N, 1.5 deg, by day of year
page/scorecard.js  the scorecard sheet
```

`.github/workflows/marine_wind_scorecard.yml` runs at 21:45 UTC. It rescores
the last three days into `scores.json` (newest 60 days kept; 30 days are
backfilled the first time) and force-pushes it as the single commit of the
orphan branch `marine-wind-scorecard`. Publish public site copies it to
`/marine-wind/data/scorecard.json`.

```
pip install -r marine_wind/pipeline/requirements.txt
python3 marine_wind/scorecard/scorecard.py --backfill 30 --scores marine_wind/page/data/scorecard.json
```

## Verification page (Oct 2026)

A separate page, `/verification/`, shows forecasters how every model and blend
on this page has verified: Best Wind (the page's main wind from 6 Nov 2026), Core Lifted (blend + storm cores, the main wind before), the blend before
the core lift, the deterministic blend, the plain 3-model average, GFS, ECMWF,
AIFS and the GEFS, ENS and AIFS ENS means. Truth: the GDAS + IFS analysis mean
(or either alone), ASCAT, moored buoys, and ships + buoys. Both basins valid
at 00, 06, 12 and 18 UTC, each from the runs of the same hour 1 to 5 days earlier
(before mid-October 2026 only Atlantic 12 UTC and Pacific 00 UTC were scored; the page's
Valid hour selector defaults to All, which pools the hours that exist). ASCAT cells a day:
Atlantic ~22,000 at 00 UTC, ~23,000 at 12; Pacific ~7,600 at 00, ~17,600 at 06, ~700 at 12,
~9,100 at 18. Scores: bias, average miss at 25+ kt, gale/storm/HF caught, false alarms and
area, storm peaks in 5 x 5 degree boxes and the error of each box's strongest
wind, the chances' reliability and Brier skill, and the storm layers' hazard
lines and low track. Any period from March 2025 (all models on AWS) can be
pooled, by lead, week by week or month by month.

```
marine_wind/
  verify/page_scores.py     score one basin, valid day and hour (--hour 00|06|12|18)
  verify/page_data.py       merge day files into the tables; write the page's JSON
  verification_page/        the static page (index.html, style.css, app.js)
```

`.github/workflows/verification_page.yml` ("Verification page data") runs at
23:15 UTC and scores the day two days back (so the ASCAT day is complete) plus
any missing (basin, hour, day) of the week before, all four hours of both basins. Run it by hand with a start (and end) date
(and an optional hours list, default 00 06 12 18) to backfill: the days are split into chunks scored in parallel jobs. The tables
(`tables/*.csv.gz`) and the page data (`data/*.json`) are the single commit of
the orphan branch `verification-data`; Publish public site serves `data/` at
`/verification/data/`.

The forecasts it scores are the page's own: every Marine wind data run keeps the
+24 to +120 h leads (all page fields, ensemble means and stats, global, about
58 MB per lead) as Actions artifacts `forecast-record-YYYYMMDDHH-fLLL` for 14
days (`build.py --record`, `pipeline/record.py`). The scorers read those and
rebuild a forecast from AWS only when there is no record (backfills, a failed
upload). The chance rows also carry the storm core likelihood (thr `core`, ASCAT only: ASCAT 48+ kt
within ~50 km, the core model's training target) and the members' raw 48/64 kt shares
(`48raw`, `64raw`); `lowbins_*.csv` / `lowbins.csv.gz` count the chances under 10% in finer
bins (0-1, 1-2, 2-5, 5-10%). The page shows only the 34/48/64 rows.

A record cut to a basin can differ slightly from a rebuild on the basin
box in the Core Lifted wind and storm layers near the box edge, because the page
computes them on the whole globe; the record is what the page showed.

```
pip install -r marine_wind/pipeline/requirements.txt pandas
cd marine_wind/verify
python3 page_scores.py --basin natl --valid 20261012 --hour 12 --out /tmp/day
python3 page_data.py --tables /tmp/tables --add /tmp/day --json ../verification_page/data
python3 -m http.server -d ../verification_page 8000
```

## Hosting this page inside another page

wxmap.pro's map (jkrek17/wxmap.pro `map/`) runs this page unchanged inside its own
shell. The host copies this page's body in, sets
`<meta name="marine-wind-base" content="../marine-wind/">` so `app.js` and
`scorecard.js` find their data there (the default is beside the page), and listens for
three events `app.js` dispatches on `document`: `mw:ready` `{map}` once the map has
loaded, `mw:step` `{valid, step, cycle}` on every forecast hour shown, and
`mw:overlay` `{ctx, proj, font, width, height}` each time the text overlay is drawn.
Keep the element ids and these events stable, or change the host in the same breath.
