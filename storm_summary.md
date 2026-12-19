# Storm layers verification

Through 20261217 12 UTC. Rebuilt +24 to +120 h forecasts from the 12 UTC runs.

- **Peaks** (5x5 degree tiles): caught = share of tiles with storm force seen that had storm force forecast; false alarm = share of storm-force forecast tiles without it. `wind` is the live blend, `windcore` the blend + 5 kt where the core likelihood is 35%+. Study (Atlantic winter ASCAT): blend 15% caught / 4% false alarm, core lift 49% / 15%.
- **Hazard lines** (cells): inside = share of obs at 34/48/64+ kt inside the gale/storm/HF line; verified = share of outlined cells at the threshold; area = outlined cells / cells at the threshold. Study: gale 75% inside, 1.2x area; storm 77% inside, 1.7x; HF 57% inside.
- **Track**: mean distance from the ensemble low to the analysed low, and the share inside the cone (cone sized to hold it about 2 in 3).
- ASCAT barely covers the Pacific at 12 UTC; the analysis smooths peaks, so it sees fewer storm-force tiles than ASCAT.

## Last 7 days (7 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 67% | 0% | 100% | 80% | 3 |
| +48 h | 0% | - | 100% | 62% | 3 |
| +72 h | 67% | 0% | 100% | 67% | 3 |
| +96 h | 0% | - | 67% | 67% | 3 |
| +120 h | 0% | - | 67% | 60% | 3 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 69% | 61% | 1.1x | 61780 |
| storm | 82% | 1% | 86.4x | 65 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 12 | 93 km | 50% | -0.8 hPa | 0 |
| +48 h | 13 | 153 km | 62% | +0.7 hPa | 1 |
| +72 h | 15 | 302 km | 53% | +0.6 hPa | 1 |
| +96 h | 9 | 228 km | 78% | +0.3 hPa | 1 |
| +120 h | 10 | 207 km | 90% | +1.3 hPa | 0 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 74% | 12% | 100% | 68% | 19 |
| +48 h | 58% | 27% | 100% | 67% | 19 |
| +72 h | 53% | 33% | 89% | 60% | 19 |
| +96 h | 37% | 46% | 68% | 65% | 19 |
| +120 h | 11% | 80% | 47% | 61% | 19 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 75% | 62% | 1.2x | 115350 |
| storm | 92% | 8% | 11.0x | 3975 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 20 | 50 km | 80% | -0.1 hPa | 1 |
| +48 h | 19 | 118 km | 74% | +0.8 hPa | 1 |
| +72 h | 20 | 131 km | 75% | +0.5 hPa | 0 |
| +96 h | 24 | 208 km | 83% | +0.2 hPa | 0 |
| +120 h | 16 | 351 km | 62% | +0.3 hPa | 0 |

## Last 30 days (30 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 82% | 10% | 100% | 73% | 11 |
| +48 h | 45% | 17% | 91% | 70% | 11 |
| +72 h | 36% | 20% | 82% | 70% | 11 |
| +96 h | 9% | 50% | 36% | 71% | 11 |
| +120 h | 0% | 100% | 36% | 69% | 11 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 64% | 59% | 1.1x | 167570 |
| storm | 66% | 6% | 10.8x | 1425 |
| hf | 20% | 0% | 52.8x | 10 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 54 | 65 km | 61% | -0.5 hPa | 1 |
| +48 h | 51 | 123 km | 65% | +0.9 hPa | 1 |
| +72 h | 56 | 204 km | 64% | +1.1 hPa | 1 |
| +96 h | 54 | 194 km | 78% | +0.3 hPa | 2 |
| +120 h | 53 | 290 km | 66% | +0.6 hPa | 0 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 78% | 9% | 96% | 65% | 54 |
| +48 h | 59% | 29% | 96% | 63% | 54 |
| +72 h | 54% | 24% | 83% | 62% | 54 |
| +96 h | 28% | 35% | 69% | 55% | 54 |
| +120 h | 9% | 62% | 44% | 56% | 54 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 75% | 62% | 1.2x | 401520 |
| storm | 90% | 10% | 8.6x | 12065 |
| hf | 80% | 1% | 96.0x | 120 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 74 | 59 km | 73% | -0.4 hPa | 1 |
| +48 h | 76 | 115 km | 68% | -0.3 hPa | 2 |
| +72 h | 72 | 157 km | 71% | -0.1 hPa | 1 |
| +96 h | 74 | 219 km | 77% | +0.1 hPa | 1 |
| +120 h | 64 | 281 km | 72% | +0.6 hPa | 1 |

## All days (71 days)

### North Atlantic

**Peaks vs ascat**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 28% | 9% | 72% | 16% | 36 |
| +48 h | 21% | 0% | 59% | 0% | 34 |
| +72 h | 9% | 0% | 38% | 19% | 34 |
| +96 h | 5% | 0% | 24% | 31% | 37 |
| +120 h | 3% | 0% | 19% | 0% | 37 |

**Hazard lines vs ascat** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 58% | 60% | 1.0x | 89939 |
| storm | 54% | 32% | 1.7x | 7973 |
| hf | 39% | 34% | 1.1x | 530 |

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 79% | 15% | 98% | 67% | 43 |
| +48 h | 56% | 14% | 86% | 66% | 43 |
| +72 h | 40% | 29% | 72% | 68% | 43 |
| +96 h | 11% | 50% | 33% | 71% | 45 |
| +120 h | 9% | 50% | 22% | 70% | 46 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 63% | 61% | 1.0x | 393430 |
| storm | 68% | 8% | 8.9x | 6168 |
| hf | 30% | 3% | 10.8x | 245 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 121 | 70 km | 61% | -0.2 hPa | 2 |
| +48 h | 110 | 120 km | 65% | +0.9 hPa | 3 |
| +72 h | 115 | 196 km | 66% | +1.2 hPa | 4 |
| +96 h | 112 | 217 km | 73% | +1.1 hPa | 4 |
| +120 h | 109 | 274 km | 72% | +1.1 hPa | 4 |

### North Pacific

**Peaks vs ascat**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 41% | 0% | 82% | 26% | 17 |
| +48 h | 44% | 0% | 67% | 14% | 18 |
| +72 h | 22% | 20% | 56% | 29% | 18 |
| +96 h | 15% | 40% | 40% | 43% | 20 |
| +120 h | 5% | 80% | 5% | 83% | 20 |

**Hazard lines vs ascat** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 70% | 66% | 1.0x | 29577 |
| storm | 38% | 26% | 1.4x | 4480 |
| hf | 7% | 11% | 0.6x | 163 |

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 75% | 14% | 93% | 62% | 119 |
| +48 h | 62% | 29% | 89% | 59% | 117 |
| +72 h | 48% | 24% | 76% | 60% | 117 |
| +96 h | 22% | 38% | 53% | 62% | 116 |
| +120 h | 13% | 53% | 33% | 61% | 114 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 75% | 61% | 1.2x | 685456 |
| storm | 79% | 9% | 8.9x | 20087 |
| hf | 24% | 1% | 27.7x | 541 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 158 | 64 km | 68% | -0.3 hPa | 1 |
| +48 h | 153 | 118 km | 68% | -0.3 hPa | 2 |
| +72 h | 142 | 157 km | 71% | -0.1 hPa | 4 |
| +96 h | 153 | 226 km | 75% | +0.5 hPa | 3 |
| +120 h | 131 | 318 km | 68% | +0.0 hPa | 5 |

