# Storm layers verification

Through 20261224 12 UTC. Rebuilt +24 to +120 h forecasts from the 12 UTC runs.

- **Peaks** (5x5 degree tiles): caught = share of tiles with storm force seen that had storm force forecast; false alarm = share of storm-force forecast tiles without it. `wind` is the live blend, `windcore` the blend + 5 kt where the core likelihood is 35%+. Study (Atlantic winter ASCAT): blend 15% caught / 4% false alarm, core lift 49% / 15%.
- **Hazard lines** (cells): inside = share of obs at 34/48/64+ kt inside the gale/storm/HF line; verified = share of outlined cells at the threshold; area = outlined cells / cells at the threshold. Study: gale 75% inside, 1.2x area; storm 77% inside, 1.7x; HF 57% inside.
- **Track**: mean distance from the ensemble low to the analysed low, and the share inside the cone (cone sized to hold it about 2 in 3).
- ASCAT barely covers the Pacific at 12 UTC; the analysis smooths peaks, so it sees fewer storm-force tiles than ASCAT.

## Last 7 days (7 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 88% | 5% | 96% | 45% | 24 |
| +48 h | 67% | 11% | 92% | 49% | 24 |
| +72 h | 46% | 8% | 79% | 44% | 24 |
| +96 h | 46% | 15% | 62% | 42% | 24 |
| +120 h | 33% | 20% | 62% | 42% | 24 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 75% | 76% | 1.0x | 108455 |
| storm | 90% | 15% | 5.9x | 6025 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 16 | 58 km | 75% | -0.4 hPa | 0 |
| +48 h | 15 | 78 km | 80% | +0.7 hPa | 0 |
| +72 h | 12 | 118 km | 92% | +3.9 hPa | 1 |
| +96 h | 14 | 157 km | 93% | +4.5 hPa | 0 |
| +120 h | 17 | 331 km | 71% | +3.4 hPa | 1 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 70% | 22% | 100% | 70% | 10 |
| +48 h | 70% | 36% | 90% | 79% | 10 |
| +72 h | 40% | 43% | 70% | 74% | 10 |
| +96 h | 30% | 50% | 50% | 81% | 10 |
| +120 h | 10% | 50% | 20% | 86% | 10 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 80% | 60% | 1.3x | 151960 |
| storm | 61% | 2% | 24.6x | 875 |
| hf | - | 0% | - | 0 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 15 | 51 km | 53% | -0.4 hPa | 0 |
| +48 h | 15 | 104 km | 60% | +0.4 hPa | 0 |
| +72 h | 14 | 195 km | 50% | +1.6 hPa | 0 |
| +96 h | 12 | 213 km | 67% | +1.9 hPa | 0 |
| +120 h | 14 | 356 km | 79% | +0.7 hPa | 0 |

## Last 30 days (30 days)

### North Atlantic

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 86% | 6% | 97% | 59% | 35 |
| +48 h | 60% | 12% | 91% | 56% | 35 |
| +72 h | 43% | 12% | 80% | 56% | 35 |
| +96 h | 34% | 14% | 54% | 51% | 35 |
| +120 h | 23% | 27% | 54% | 51% | 35 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 68% | 67% | 1.0x | 257345 |
| storm | 86% | 13% | 6.7x | 7450 |
| hf | 20% | 0% | 527.7x | 10 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 54 | 63 km | 61% | -0.5 hPa | 1 |
| +48 h | 52 | 109 km | 73% | +1.0 hPa | 1 |
| +72 h | 51 | 194 km | 71% | +2.2 hPa | 2 |
| +96 h | 52 | 187 km | 85% | +1.9 hPa | 2 |
| +120 h | 55 | 301 km | 67% | +2.0 hPa | 1 |

### North Pacific

**Peaks vs analysis**

| Lead | wind caught | wind FA | windcore caught | windcore FA | storm tiles seen |
|---|---|---|---|---|---|
| +24 h | 76% | 13% | 100% | 65% | 54 |
| +48 h | 63% | 31% | 96% | 67% | 54 |
| +72 h | 56% | 29% | 83% | 65% | 54 |
| +96 h | 33% | 38% | 74% | 61% | 54 |
| +120 h | 11% | 60% | 41% | 62% | 54 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 78% | 63% | 1.2x | 474860 |
| storm | 91% | 9% | 9.9x | 11405 |
| hf | 80% | 1% | 94.3x | 120 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 71 | 56 km | 69% | -0.4 hPa | 1 |
| +48 h | 72 | 111 km | 68% | +0.1 hPa | 2 |
| +72 h | 67 | 154 km | 66% | +0.6 hPa | 1 |
| +96 h | 66 | 216 km | 77% | +0.7 hPa | 0 |
| +120 h | 56 | 320 km | 68% | +0.9 hPa | 0 |

## All days (78 days)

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
| +24 h | 82% | 11% | 97% | 62% | 67 |
| +48 h | 60% | 13% | 88% | 61% | 67 |
| +72 h | 42% | 22% | 75% | 62% | 67 |
| +96 h | 23% | 30% | 43% | 62% | 69 |
| +120 h | 17% | 33% | 36% | 58% | 70 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 66% | 64% | 1.0x | 501885 |
| storm | 79% | 11% | 7.4x | 12193 |
| hf | 30% | 1% | 30.2x | 245 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 137 | 69 km | 63% | -0.2 hPa | 2 |
| +48 h | 125 | 115 km | 66% | +0.8 hPa | 3 |
| +72 h | 127 | 189 km | 69% | +1.4 hPa | 5 |
| +96 h | 126 | 210 km | 75% | +1.5 hPa | 4 |
| +120 h | 126 | 282 km | 71% | +1.4 hPa | 5 |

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
| +24 h | 74% | 15% | 94% | 63% | 129 |
| +48 h | 62% | 30% | 89% | 62% | 127 |
| +72 h | 47% | 26% | 76% | 62% | 127 |
| +96 h | 23% | 40% | 52% | 65% | 126 |
| +120 h | 13% | 53% | 32% | 64% | 124 |

**Hazard lines vs analysis** (all leads)

| Line | inside | verified | area | obs at threshold |
|---|---|---|---|---|
| gale | 76% | 61% | 1.2x | 837416 |
| storm | 78% | 8% | 9.5x | 20962 |
| hf | 24% | 1% | 28.3x | 541 |

**Ensemble low track vs analysis**

| Lead | lows matched | mean error | in cone | pressure bias | unmatched |
|---|---|---|---|---|---|
| +24 h | 173 | 63 km | 66% | -0.3 hPa | 1 |
| +48 h | 168 | 117 km | 67% | -0.2 hPa | 2 |
| +72 h | 156 | 160 km | 69% | +0.1 hPa | 4 |
| +96 h | 165 | 225 km | 74% | +0.6 hPa | 3 |
| +120 h | 145 | 321 km | 69% | +0.1 hPa | 5 |

