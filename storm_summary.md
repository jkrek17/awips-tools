# Storm layers verification

Through 20261210 12 UTC. Rebuilt +24 to +120 h forecasts from the 12 UTC runs.

- **Peaks** (5x5 degree tiles): caught = share of tiles with storm force seen that had storm force forecast; false alarm = share of storm-force forecast tiles without it. `wind` is the live blend, `windcore` the blend + 5 kt where the core likelihood is 35%+. Study (Atlantic winter ASCAT): blend 15% caught / 4% false alarm, core lift 49% / 15%.
- **Hazard lines** (cells): inside = share of obs at 34/48/64+ kt inside the gale/storm/HF line; verified = share of outlined cells at the threshold; area = outlined cells / cells at the threshold. Study: gale 75% inside, 1.2x area; storm 77% inside, 1.7x; HF 57% inside.
- **Track**: mean distance from the ensemble low to the analysed low, and the share inside the cone (cone sized to hold it about 2 in 3).
- ASCAT barely covers the Pacific at 12 UTC; the analysis smooths peaks, so it sees fewer storm-force tiles than ASCAT.

## Last 7 days (7 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 100% | 0% | 100% | 33% | 4 |
| +48 h | 50% | 0% | 100% | 20% | 4 |
| +72 h | 25% | 0% | 75% | 25% | 4 |
| +96 h | 25% | 0% | 50% | 0% | 4 |
| +120 h | 0% | - | 50% | 0% | 4 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 42% | 60% | 0.7x | 17245 |
| storm | 84% | 12% | 6.8x | 350 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 10 | 52 km | 70% | -0.4 hPa | 0 |
| +48 h | 8 | 79 km | 75% | +0.9 hPa | 0 |
| +72 h | 9 | 162 km | 78% | +2.1 hPa | 0 |
| +96 h | 14 | 128 km | 100% | +1.1 hPa | 1 |
| +120 h | 14 | 309 km | 71% | +2.8 hPa | 0 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 100% | 6% | 100% | 58% | 16 |
| +48 h | 88% | 22% | 100% | 60% | 16 |
| +72 h | 88% | 18% | 94% | 62% | 16 |
| +96 h | 50% | 20% | 94% | 44% | 16 |
| +120 h | 19% | 0% | 56% | 50% | 16 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 85% | 68% | 1.3x | 96475 |
| storm | 95% | 16% | 6.0x | 5970 |
| hf | 80% | 1% | 56.1x | 120 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 16 | 48 km | 81% | -0.5 hPa | 0 |
| +48 h | 16 | 113 km | 69% | -0.4 hPa | 0 |
| +72 h | 14 | 146 km | 79% | -0.1 hPa | 0 |
| +96 h | 13 | 179 km | 92% | +1.4 hPa | 0 |
| +120 h | 11 | 288 km | 73% | +2.6 hPa | 0 |

## Last 30 days (30 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 77% | 23% | 100% | 70% | 13 |
| +48 h | 54% | 30% | 85% | 72% | 13 |
| +72 h | 23% | 50% | 62% | 75% | 13 |
| +96 h | 8% | 50% | 31% | 73% | 13 |
| +120 h | 0% | 100% | 15% | 75% | 13 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 62% | 60% | 1.0x | 145340 |
| storm | 65% | 7% | 9.6x | 1595 |
| hf | 20% | 0% | 54.7x | 10 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 50 | 67 km | 62% | -0.5 hPa | 1 |
| +48 h | 43 | 118 km | 65% | +0.6 hPa | 2 |
| +72 h | 50 | 186 km | 66% | +0.5 hPa | 1 |
| +96 h | 56 | 198 km | 77% | +0.2 hPa | 3 |
| +120 h | 51 | 304 km | 65% | +0.6 hPa | 2 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 80% | 18% | 96% | 66% | 46 |
| +48 h | 65% | 40% | 91% | 66% | 46 |
| +72 h | 54% | 31% | 80% | 68% | 46 |
| +96 h | 17% | 38% | 63% | 59% | 46 |
| +120 h | 7% | 0% | 37% | 64% | 46 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 74% | 61% | 1.2x | 377980 |
| storm | 86% | 10% | 8.7x | 10585 |
| hf | 80% | 1% | 79.5x | 120 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 73 | 60 km | 73% | -0.6 hPa | 0 |
| +48 h | 71 | 117 km | 65% | -1.0 hPa | 1 |
| +72 h | 63 | 169 km | 68% | -0.7 hPa | 2 |
| +96 h | 67 | 238 km | 75% | +0.7 hPa | 1 |
| +120 h | 61 | 283 km | 74% | +1.0 hPa | 1 |

## All days (64 days)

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
| +24 h | 80% | 16% | 98% | 66% | 40 |
| +48 h | 60% | 14% | 85% | 66% | 40 |
| +72 h | 38% | 32% | 70% | 68% | 40 |
| +96 h | 12% | 50% | 31% | 72% | 42 |
| +120 h | 9% | 50% | 19% | 71% | 43 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 62% | 62% | 1.0x | 331650 |
| storm | 68% | 8% | 8.1x | 6103 |
| hf | 30% | 3% | 10.3x | 245 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 109 | 67 km | 62% | -0.1 hPa | 2 |
| +48 h | 97 | 116 km | 65% | +0.9 hPa | 2 |
| +72 h | 100 | 180 km | 68% | +1.2 hPa | 3 |
| +96 h | 103 | 216 km | 73% | +1.2 hPa | 3 |
| +120 h | 99 | 281 km | 70% | +1.0 hPa | 4 |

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
| +24 h | 75% | 15% | 92% | 60% | 100 |
| +48 h | 62% | 30% | 87% | 57% | 98 |
| +72 h | 47% | 22% | 73% | 60% | 98 |
| +96 h | 20% | 34% | 49% | 62% | 97 |
| +120 h | 14% | 41% | 31% | 61% | 95 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 75% | 60% | 1.2x | 570106 |
| storm | 76% | 9% | 8.3x | 16112 |
| hf | 24% | 1% | 20.3x | 541 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 138 | 66 km | 66% | -0.3 hPa | 0 |
| +48 h | 134 | 118 km | 67% | -0.4 hPa | 1 |
| +72 h | 122 | 161 km | 70% | -0.2 hPa | 4 |
| +96 h | 129 | 229 km | 73% | +0.6 hPa | 3 |
| +120 h | 115 | 313 km | 69% | -0.0 hPa | 5 |

