# NBM_Wx test

Offline check of `GFE/procedures/NBM_Wx.py` against the fake GFE in
`tests/blend_wind_gust_wave_pmsl/gfe_fakes.py` (numpy and scipy):

    python3 tests/nbm_wx/test_nbm_wx.py

Covers the thunder presets and slider ranges, the three ways of making the 6-h
thunder chance, the neighbourhood max, the Wx keys written (showers with
thunder, no "+" on T by default, rain as showers, snow cutoff, fog joins), one
6-h grid per period, the PoP6 shift, the TstmPrb6 fallback, selections shorter
than a 6-h block, and Enhance keeping two different existing 3-h grids.
It cannot check the site's Wx time constraints or weather-type table: that
needs a run on AWIPS.
