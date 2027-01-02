# Storm layers verification

Through 20261231 12 UTC. Rebuilt +24 to +120 h forecasts from the 12 UTC runs.

- **Peaks** (5x5 degree tiles): caught = share of tiles with storm force seen that had storm force forecast; false alarm = share of storm-force forecast tiles without it. `wind` is the live blend, `windcore` the blend + 5 kt where the core likelihood is 35%+. Study (Atlantic winter ASCAT): blend 15% caught / 4% false alarm, core lift 49% / 15%.
- **Hazard lines** (cells): inside = share of obs at 34/48/64+ kt inside the gale/storm/HF line; verified = share of outlined cells at the threshold; area = outlined cells / cells at the threshold. Study: gale 75% inside, 1.2x area; storm 77% inside, 1.7x; HF 57% inside.
- **Track**: mean distance from the ensemble low to the analysed low, and the share inside the cone (cone sized to hold it about 2 in 3).
- ASCAT barely covers the Pacific at 12 UTC; the analysis smooths peaks, so it sees fewer storm-force tiles than ASCAT.

## Last 7 days (7 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 0% | - | 100% | 89% | 1 |
| +48 h | 0% | - | 100% | 88% | 1 |
| +72 h | 0% | - | 0% | 100% | 1 |
| +96 h | 0% | - | 100% | 89% | 1 |
| +120 h | 0% | - | 0% | 100% | 1 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 81% | 59% | 1.4x | 80505 |
| storm | 90% | 0% | 392.6x | 10 |
| hf | - | - | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 16 | 65 km | 88% | -0.7 hPa | 0 |
| +48 h | 15 | 85 km | 87% | -0.1 hPa | 0 |
| +72 h | 12 | 155 km | 67% | -0.6 hPa | 0 |
| +96 h | 10 | 184 km | 80% | -0.3 hPa | 0 |
| +120 h | 13 | 333 km | 62% | +3.1 hPa | 0 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 84% | 11% | 100% | 65% | 19 |
| +48 h | 74% | 26% | 89% | 65% | 19 |
| +72 h | 47% | 18% | 84% | 58% | 19 |
| +96 h | 21% | 50% | 58% | 66% | 19 |
| +120 h | 16% | 0% | 26% | 55% | 19 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 76% | 62% | 1.2x | 163345 |
| storm | 71% | 9% | 8.2x | 4175 |
| hf | 20% | 0% | 168.4x | 20 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 29 | 84 km | 76% | -0.3 hPa | 0 |
| +48 h | 27 | 108 km | 74% | +1.0 hPa | 0 |
| +72 h | 20 | 140 km | 80% | +2.3 hPa | 0 |
| +96 h | 23 | 249 km | 74% | +6.7 hPa | 0 |
| +120 h | 28 | 326 km | 75% | +5.5 hPa | 2 |

## Last 30 days (30 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 84% | 4% | 97% | 58% | 32 |
| +48 h | 56% | 10% | 94% | 53% | 32 |
| +72 h | 44% | 7% | 78% | 57% | 32 |
| +96 h | 38% | 14% | 62% | 53% | 32 |
| +120 h | 25% | 20% | 59% | 46% | 32 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 73% | 65% | 1.1x | 287315 |
| storm | 90% | 12% | 7.4x | 6450 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 57 | 64 km | 72% | -0.6 hPa | 0 |
| +48 h | 53 | 98 km | 75% | +0.5 hPa | 1 |
| +72 h | 51 | 186 km | 71% | +1.3 hPa | 2 |
| +96 h | 50 | 164 km | 90% | +1.5 hPa | 2 |
| +120 h | 57 | 296 km | 70% | +2.8 hPa | 1 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 83% | 13% | 100% | 65% | 66 |
| +48 h | 70% | 27% | 94% | 67% | 66 |
| +72 h | 56% | 27% | 85% | 63% | 66 |
| +96 h | 33% | 41% | 67% | 64% | 66 |
| +120 h | 14% | 50% | 38% | 62% | 66 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 78% | 62% | 1.3x | 555145 |
| storm | 85% | 9% | 9.1x | 15085 |
| hf | 71% | 1% | 103.8x | 140 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 84 | 62 km | 73% | -0.3 hPa | 1 |
| +48 h | 83 | 110 km | 70% | +0.4 hPa | 1 |
| +72 h | 73 | 151 km | 71% | +1.0 hPa | 0 |
| +96 h | 76 | 219 km | 80% | +2.5 hPa | 0 |
| +120 h | 71 | 331 km | 73% | +2.8 hPa | 2 |

## All days (85 days)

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
| +24 h | 81% | 11% | 97% | 63% | 68 |
| +48 h | 59% | 13% | 88% | 62% | 68 |
| +72 h | 41% | 22% | 74% | 64% | 68 |
| +96 h | 23% | 30% | 44% | 64% | 70 |
| +120 h | 17% | 33% | 35% | 58% | 71 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 68% | 63% | 1.1x | 582390 |
| storm | 79% | 10% | 7.7x | 12203 |
| hf | 30% | 1% | 30.2x | 245 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 153 | 68 km | 65% | -0.3 hPa | 2 |
| +48 h | 140 | 112 km | 69% | +0.7 hPa | 3 |
| +72 h | 139 | 186 km | 68% | +1.2 hPa | 5 |
| +96 h | 136 | 209 km | 76% | +1.4 hPa | 4 |
| +120 h | 139 | 286 km | 71% | +1.5 hPa | 5 |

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
| +24 h | 76% | 15% | 95% | 63% | 148 |
| +48 h | 64% | 30% | 89% | 62% | 146 |
| +72 h | 47% | 25% | 77% | 61% | 146 |
| +96 h | 23% | 41% | 53% | 65% | 145 |
| +120 h | 13% | 49% | 31% | 63% | 143 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 76% | 61% | 1.2x | 1000761 |
| storm | 77% | 8% | 9.3x | 25137 |
| hf | 24% | 1% | 33.3x | 561 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 202 | 66 km | 68% | -0.3 hPa | 1 |
| +48 h | 195 | 115 km | 68% | -0.1 hPa | 2 |
| +72 h | 176 | 158 km | 70% | +0.3 hPa | 4 |
| +96 h | 188 | 228 km | 74% | +1.3 hPa | 3 |
| +120 h | 173 | 322 km | 70% | +1.0 hPa | 7 |

