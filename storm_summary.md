# Storm layers verification

Through 20261203 12 UTC. Rebuilt +24 to +120 h forecasts from the 12 UTC runs.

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
| +48 h | 0% | - | 0% | 100% | 1 |
| +72 h | 100% | 0% | 100% | 90% | 1 |
| +96 h | 0% | - | 0% | 100% | 1 |
| +120 h | 0% | - | 0% | 100% | 1 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 68% | 57% | 1.2x | 42400 |
| storm | 40% | 1% | 44.7x | 50 |
| hf | - | - | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 12 | 45 km | 50% | -0.6 hPa | 0 |
| +48 h | 11 | 74 km | 73% | -0.2 hPa | 0 |
| +72 h | 11 | 112 km | 64% | +0.1 hPa | 0 |
| +96 h | 11 | 192 km | 73% | -0.4 hPa | 0 |
| +120 h | 11 | 285 km | 45% | -0.9 hPa | 0 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 67% | 33% | 100% | 79% | 3 |
| +48 h | 0% | 100% | 67% | 78% | 3 |
| +72 h | 0% | 100% | 67% | 82% | 3 |
| +96 h | 0% | - | 33% | 75% | 3 |
| +120 h | 0% | - | 0% | 100% | 3 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 73% | 60% | 1.2x | 78335 |
| storm | 50% | 1% | 56.0x | 105 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 14 | 58 km | 50% | -0.7 hPa | 0 |
| +48 h | 18 | 97 km | 67% | -0.8 hPa | 0 |
| +72 h | 13 | 168 km | 54% | -0.1 hPa | 0 |
| +96 h | 14 | 251 km | 71% | -1.1 hPa | 0 |
| +120 h | 13 | 289 km | 62% | -0.5 hPa | 0 |

## Last 30 days (28 days)

### North Atlantic

**Peaks vs ascat**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 0% | - | 0% | - | 2 |

**Hazard lines vs ascat** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 68% | 27% | 2.5x | 134 |
| storm | 0% | - | 0.0x | 2 |
| hf | - | - | - | 0 |

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 67% | 33% | 100% | 76% | 9 |
| +48 h | 56% | 38% | 78% | 79% | 9 |
| +72 h | 22% | 60% | 56% | 82% | 9 |
| +96 h | 0% | 100% | 22% | 85% | 9 |
| +120 h | 0% | 100% | 0% | 100% | 9 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 64% | 60% | 1.1x | 130818 |
| storm | 60% | 6% | 10.4x | 1245 |
| hf | 20% | 0% | 47.4x | 10 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 46 | 74 km | 59% | -0.4 hPa | 1 |
| +48 h | 40 | 125 km | 65% | +0.6 hPa | 2 |
| +72 h | 44 | 194 km | 66% | +0.3 hPa | 1 |
| +96 h | 43 | 230 km | 67% | +0.0 hPa | 2 |
| +120 h | 37 | 302 km | 62% | -0.3 hPa | 2 |

### North Pacific

**Peaks vs ascat**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 0% | - | 50% | 50% | 2 |

**Hazard lines vs ascat** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 74% | 78% | 0.9x | 1039 |
| storm | 98% | 35% | 2.8x | 63 |
| hf | - | - | - | 0 |

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 67% | 19% | 93% | 66% | 43 |
| +48 h | 54% | 44% | 86% | 67% | 37 |
| +72 h | 39% | 36% | 75% | 68% | 36 |
| +96 h | 0% | 100% | 44% | 67% | 34 |
| +120 h | 0% | - | 26% | 72% | 31 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 72% | 59% | 1.2x | 312375 |
| storm | 74% | 6% | 12.4x | 5041 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 74 | 65 km | 68% | -0.6 hPa | 0 |
| +48 h | 72 | 122 km | 62% | -0.9 hPa | 1 |
| +72 h | 59 | 179 km | 66% | -0.7 hPa | 2 |
| +96 h | 61 | 246 km | 72% | +0.1 hPa | 1 |
| +120 h | 52 | 288 km | 73% | +0.6 hPa | 1 |

## All days (57 days)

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
| +24 h | 78% | 18% | 97% | 68% | 36 |
| +48 h | 61% | 15% | 83% | 69% | 36 |
| +72 h | 39% | 33% | 69% | 70% | 36 |
| +96 h | 11% | 56% | 29% | 75% | 38 |
| +120 h | 10% | 50% | 15% | 77% | 39 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 63% | 62% | 1.0x | 314405 |
| storm | 67% | 8% | 8.1x | 5753 |
| hf | 30% | 3% | 10.0x | 245 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 99 | 69 km | 62% | -0.1 hPa | 2 |
| +48 h | 89 | 119 km | 64% | +0.9 hPa | 2 |
| +72 h | 91 | 182 km | 67% | +1.2 hPa | 3 |
| +96 h | 89 | 230 km | 69% | +1.2 hPa | 2 |
| +120 h | 85 | 276 km | 69% | +0.7 hPa | 4 |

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
| +24 h | 70% | 17% | 90% | 61% | 84 |
| +48 h | 57% | 32% | 84% | 56% | 82 |
| +72 h | 39% | 24% | 70% | 60% | 82 |
| +96 h | 14% | 42% | 41% | 66% | 81 |
| +120 h | 13% | 47% | 25% | 65% | 79 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 73% | 59% | 1.2x | 473631 |
| storm | 65% | 7% | 9.7x | 10142 |
| hf | 9% | 1% | 10.1x | 421 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 122 | 68 km | 64% | -0.3 hPa | 0 |
| +48 h | 118 | 119 km | 67% | -0.4 hPa | 1 |
| +72 h | 108 | 163 km | 69% | -0.2 hPa | 4 |
| +96 h | 116 | 235 km | 71% | +0.5 hPa | 3 |
| +120 h | 104 | 315 km | 68% | -0.3 hPa | 5 |

