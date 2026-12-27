# Wear, oil and fatigue

    . ~/shop/env.sh
    python -m analysis.wear.wear        # 3 s: 26 rubbing places, wear.json, wear.csv
    node analysis/wear/oil.mjs          # 20 s: what oilYears means, oil_ageing.csv
    python -m analysis.wear.fatigue     # under 10 s: mainspring, a fall, click spring, fatigue.json

Loads and slides are computed. The wear rate K is not: it is known to a factor of 100 or more each way. So **the order of the table is worth more than its micrometres**, and one part of the order is wrong too (below).

## Headline

1. **The end of a balance pivot goes first**, on a watch that lies flat. Middle rate, oiled: the staff is 3 um shorter after ten years and its flat grows from 12 to 27 um. That costs 17 degrees of lying swing (329 to 312). Run dry, the flat takes the whole pivot, 46 degrees go, and lying swings hardly wider than hanging (283 against 279).
2. **Then the barrel arbor's hole in the bridge.** It is plain brass, not a jewel. 4 um in ten years, 16 in forty; at the bad end of the range 0.05 and 0.2 mm.
3. **Oil of ten years** is 1.3 times as thick, not twice. What costs swing is the places that have lost it: a fifth of them by then (ASSUMED law). The live engine then swings 293 degrees lying in place of 329, and 224 hanging in place of 279.
4. **A fall of one metre bends a bare balance pivot** (2780 MPa against a yield near 2290). With the shock setting it sees 315 MPa.

## What wears first

Depth in um of the part that wears more; low / middle / high K. All rows, 5, 10 and 40 years, oiled and dry: `wear.csv`.

| place | load | slide a year | oiled, 5 y | oiled, 10 y | oiled, 40 y | dry, 10 y, middle |
|---|---|---|---|---|---|---|
| balance pivot, end, always lying | 1.95 mN | 12 km | 0.2 / 1.8 / 62 | 0.5 / 3 / 119 | 1.5 / 8 / 460 | 350, not credible |
| balance pivot, side, always hanging | 0.98 mN | 83 km | 0.02 / 0.2 / 20 | 0.04 / 0.4 / 39 | 0.2 / 1.6 / 160 | 120, not credible |
| barrel arbor hole in the brass bridge | 2.95 N | 8.3 m | 0.1 / 1.9 / 26 | 0.2 / 3.9 / 51 | 0.8 / 16 / 210 | 19 |
| teeth of third, fourth, centre wheel (never oiled) | 0.061, 0.008, 0.36 N | 9, 59, 1.2 m | 0.05 / 1 / 13 | 0.1 / 2 / 26 | 0.4 / 8 / 100 | the same |
| drum's bore on its arbor | 2.1 N | 8.3 m | 0.01 / 0.3 / 4 | 0.03 / 0.6 / 7 | 0.1 / 2 / 29 | 2.8 |
| escape wheel tooth | 1.7 mN | 5.8 km | 0.001 / 0.01 / 1.4 | 0.003 / 0.03 / 2.8 | 0.01 / 0.1 / 11 | 8 |
| pallet stones | 1.8 and 1.7 mN | 43.7 km | 0.001 / 0.01 / 0.9 | 0.002 / 0.02 / 1.7 | 0.01 / 0.07 / 7 | 5 |
| escape pivots | 4 mN | 2.3 to 2.6 km | 0.001 / 0.01 / 1 | 0.002 / 0.02 / 2 | 0.01 / 0.08 / 8 | 6 |
| fourth pivot, lower; third pivot, upper | 0.040; 0.30 N | 459; 54 m | 0.001 / 0.01 / 0.7 | 0.001 / 0.01 / 1.4 | 0.006 / 0.06 / 6 | 4 |
| centre pivots; cannon pinion | 0.8 to 1.3 N; 27 N | 18 to 20; 0.9 m | under 0.2 | under 0.4 | under 1.5 | 1 |

Seventeen jewels: balance 4 and the impulse pin, two pallet stones, and two holes each for pallet arbor, escape, fourth, third and centre. So both centre pivots run in ruby and the barrel arbor runs in the brass of plate and bridge (`cad/parts.csv` has the same 17).

What it does to the watch, middle rate, forty oiled years: endshake of the balance 0.030 to 0.038 mm; the drum's teeth move 0.011 mm, which changes what the barrel mesh passes by 3 percent at most (`tolerances/train_depth.csv`);
2 um off the teeth in ten years is a fifth of the 0.01 mm that matters. At the high rate the drum moves 0.14 mm: it leans, rubs, and the mesh dips below 0.83 once a tooth.

## Hand checks

- **Pivot end.** Slide a cycle: 4 x 4.80 rad x 2/3 x 0.012 mm = 0.154 mm; 2.5 a second for a year is 12.1 km. Times 1.95 mN, over pi x 0.012^2 = 4.5e-4 mm2: 5.2e4 N m on each mm2. With K = 1e-8: 0.52 um in the first year.
  The flat grows as it wears, so radius^3 = 0.012^3 + 3 c t with c = K W (8/3) A f R / pi = 2.0e-14 mm3/s: after ten years 0.0274 mm. Lost: (0.0274^2 - 0.012^2) / (2 x 0.10) = **3.0 um**.
- **Arbor hole.** 3.27 turns a day x 365 x pi x 2.2 mm = 8.3 m. 2.95 N x 8.3 m / (2.2 x 0.57 mm2) = 19.4 N m/mm2. Times 2e-5: 0.39 um a year, **3.9 in ten**.
- **Stones.** 16.6 mm of slide a wheel turn, half to each stone, 5.26 million turns a year: 43.7 km. Times 1.77 mN is 77 N m on 0.045 mm2: 1720. Times 1e-9: 0.0017 um a year.
- **Step check.** The cube root law taken in 200000 small steps gives 0.03875 mm against 0.03875. The meshes behind the loads: 48 positions against 144 change them by 0.1 percent (`analysis/train/README.md`).

## The wear rate K, mm3 for each newton and metre

| pair | oiled: low, middle, high | dry | from |
|---|---|---|---|
| steel on ruby | 1e-9, 1e-8, 1e-6 | 1e-6, 3e-6, 1e-5 | 1e-6 is the border between good and bad lubrication and under 1e-8 is what watchmaking aims at: Reymondin and others, Théorie d'horlogerie, p. 278. Dry: ASSUMED |
| brass | 1e-6, 2e-5, 2.65e-4 | 2e-5, 1e-4, 5e-4 | 2.65e-4 is measured, oil film broken: [Moshkovich and others, Wear 320, 2014](https://www.epfl.ch/labs/tic/wp-content/uploads/2018/10/A12_Friction-wear-and-plastic-deformation-of-Cu-and-brass-under-lubrication-conditions_2014_Wear.pdf), p. 36. The rest ASSUMED |
| ruby | 1e-10, 1e-9, 1e-7 | 1e-7, 3e-7, 1e-6 | ASSUMED, ten times under steel |
| steel leaf on brass tooth | 1e-8, 1e-7, 1e-6 | the same | ASSUMED |

For steel with a thin oil film [handbooks](https://www.sciencedirect.com/topics/engineering/specific-wear-rate) span 1e-10 to 1e-4 (read in a search excerpt only).

## What watchmakers say, and where Archard fails

| they say | we get |
|---|---|
| The end of a balance pivot cuts its cap stone once the oil has dried, "like having a small drill bit", and flattens, and the swing falls; the barrel arbor's hole wears ([a watchmaker on Omega Forums](https://omegaforums.net/threads/basic-watchmaking-tips-spotting-wear.81025/)) | first and second, and the swing falls. **Hit**, not tuned |
| The arbor in soft brass makes its hole egg shaped, seen on an ST36, the Chinese 6497 ([watchrepairtutorials](https://watchrepairtutorials.com/end-shake-and-why-its-important/)); Omega's 3861 now puts jewels there ([same watchmaker](https://omegaforums.net/threads/3861-initial-thoughts.98944/)) | **hit** |
| An ST36 after two years on the wrist: train and escapement good, wear on plate, screws and keyless work ([BHI article quoted here](https://www.watchrepairtalk.com/topic/27054-working-with-a-seagull-st36-movement/)) | under a micrometre in two years: hit. We do not model the keyless work |
| Train pivots: third, centre, fourth are the ones named, on another calibre ([same](https://omegaforums.net/threads/160780/), excerpt only; he does not call it a ranking). The third wheel's lower pivot "wears extremely easily" ([US 8167481](https://patents.google.com/patent/US8167481B2/en)). Escape pivots wear little | escape first, then fourth and third, centre last: **miss** |

**The miss is Archard's, and it teaches something.** The plain law says only load times distance counts, so the fast light escape pivot loses most. The bench says the slow loaded pivots do. The order turns round if K grows with pressure: a power of 0.12 puts the third over the escape,
0.30 the fourth, 0.54 the centre. With a power of 1 the order is third upper, centre upper, fourth lower, third lower. That fits oil being squeezed out where the push is high. We show the power that is needed; we do not claim it.

Do not trust the micrometres where
- a balance pivot runs **dry**: the law takes 0.1 to 1 mm off in ten years, more than the pivot has. If a dry pivot really loses no more than 20 um, K is below 1.8e-7, a fifth of our dry low;
- the **escapement** is meant: it wears by blows, and through a skin of worn dust between the faces ([Rolland, thesis, Lyon 2018](https://theses.fr/2018LYSEI024));
- there is **grit**: a hard grain stuck in brass grooves the steel leaf that rubs it, so the harder part wears ([csparks.com](https://www.csparks.com/watchmaking/CycloidalGears/index.jxl)). Clean parts only here;
- the pair is **new**: running in is not in it.

## Ten years of oil

`oilAge(years, temperature)` in `engine/train.js`; by year in `oil_ageing.csv`.

| years | thicker | gone dry | steel on ruby | train passes | swing lying | swing hanging |
|---|---|---|---|---|---|---|
| 0 | 1.00 | 0 | 0.110 | 0.684 | 329 | 279 |
| 5 | 1.15 | 4 % | 0.118 | 0.677 | 322 | 267 |
| 10 | 1.32 | 22 % | 0.152 | 0.651 | 293 | 224 |
| 15 | 1.52 | 50 % | 0.205 | 0.610 | 248 | 164 |
| 20 | 1.75 | 76 % | 0.254 | 0.575 | 205 | 115 |
| 40 | 3.06 | all | 0.300 | 0.543 | 161 | 77 |

The swing is the live engine's, fully wound less half a turn. Of the first ten years' fall the pallet stones take over half (0.30 dry in place of 0.12, ASSUMED), the train a third, the balance pivots the rest.

- **Thicker is sourced.** A stabilised PAO oil is 250 percent thicker after 32 days at 120 C on brass and steel ([Tillwich notes, 2020, quoted by Rio](https://www.rio-uhren.de/en/blog/2026/10/02/schmierstoffe-in-uhren/)). The same laboratory halves the speed for each 10 C less and says clock repairers' experience bears it out:
  five days in the oven are seven years at 30 C ([Beyer-Faiss, Dr. Tillwich GmbH, 2005](https://www.machinerylubrication.com/Read/716/oxidation-stability)). Hand: 32 days x 2^9 = 45 years for x3.5, so ten years give 3.5^(10/45) = **1.32**.
  Low end: +7 percent in 50 days at 95 C in the older Baader test ([table typed by a member](https://www.watchrepairtalk.com/topic/3421-watch-oil/)), which gives 1.06. Tillwich allows a factor of 2 to 4 for each 10 C; at 3 nothing would be seen in ten years. So 1.32 is the high side.
- **Dry is ASSUMED.** Synthetic oil leaves by creeping away: it loses under 1 percent of its weight at 100 C (same notes). Nobody we found counts dry bearings against years. Our curve (half after 15 years) hangs on service advice of 5 to 10 years, second hand. Opening twenty watches of known service date would settle it.
- **Dry friction 0.30 is ASSUMED** between 0.46 measured ([EP 2687580 B1](https://patents.google.com/patent/EP2687580B1/fr)) and the handbook's 0.15.

## Fatigue and falls

**Mainspring.** At full wind 19.65 N mm: 6 M / (b h^2) = 6 x 19.65 / (1.5 x 0.165^2) = 2890 MPa if it were elastic. It is not: the strip yields through, and the real stress is about two thirds, **1.9 GPa**. The tightest coil is strained h / 2r = 0.0825 / 2.23 = 3.7 percent.
Daily winding moves the strain by 0.31 percent, a full run down by 1.48. One published life exists: a Nivaflex spring broke after 1269 windings ([EP 2447387 A1](https://patents.google.com/patent/EP2447387A1/en)); in our model its strain moved by 1.30 percent (its barrel bore is ASSUMED).
So run down each time, ours lasts of the order of 300 to 1000 windings; wound daily, 13000 (37 years) at the very least and perhaps for ever. **Winding every day is kinder than letting it stop.** One test on another spring carries all of this.

**A fall.** ISO 1413 stands for one metre onto wood with a hammer of 3 kg at 4.43 m/s ([ISO 1413:1984](https://cdn.standards.iteh.ai/samples/6003/112a7c28b5a0487896eb1ea01a4a5171/ISO-1413-1984.pdf)), about 3100 g for 0.35 ms ([Wikipedia](https://en.wikipedia.org/wiki/Shock-resistant_watch), seen only there).

| balance 199 mg, measured | 3100 g | 5000 g, Incabloc's figure for a metre |
|---|---|---|
| push on each pivot | 3.0 N | 4.9 N |
| bending, bare jewels | 2780 MPa | 4480 MPa |
| bending with the shock setting | 315 MPa | 315 MPa |
| flat on the end after landing on it, bare | 12 to 17 um | 12 to 21 um |

Hand: 199e-6 kg x 3100 x 9.81 / 2 = 3.03 N; 32 F l / (pi d^3) = 32 x 3.03 x 0.12 / (pi x 0.11^3) = 2780 MPa. Steel of 700 HV yields near 2290, reached at 2550 g (1900 to 3400 g for a pivot foot 0.16 to 0.09 mm long; 0.12 is ASSUMED).
The setting gives way at about 35 grams ([Incabloc](https://www.incabloc.ch/en/shock-absorbers/)), after which the thick part of the staff takes the blow. That is 2 x 0.343 N / (199 mg x 9.81) = **350 g**; [US 10222754](https://patents.google.com/patent/US10222754B2/en) says 200 to 500 g. Hit, not tuned.

**Click spring.** 56 teeth x 3.27 turns = 183 clicks a day, 2.7 million in forty years. A 0.20 mm strip, 10 mm long, bent by 0.25 rad: 210000 x 0.25 / 10 x 0.10 = 520 MPa a click. That is half of what hard spring steel stands for ever, and nine tenths of it if the bending gathers in half the length.
Lift of the click, first bend and steel are ASSUMED.

Finer steps: four times as many pieces of mainspring change the strains by less than 0.01 percent.

## Weakest

K, above all for the balance pivot's end; then the share of dry bearings. One used staff of known age under a microscope would tell us more than this whole page.
