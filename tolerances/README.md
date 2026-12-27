# Tolerances: the hundredths that decide whether it runs

    . ~/shop/env.sh
    python tolerances/escapement_stack.py          # half a minute: the stack, and the live engine at three corners against the stored run
    python tolerances/escapement_stack.py --all    # five minutes: the live engine at every limit, writes escapement_stack.csv and .json
    node tolerances/climate.mjs                    # 10 s: 8, 23 and 38 C, 900 to 1050 hPa
    node tolerances/shock.mjs [--all]              # under a minute, or seven: a knock on the wrist, a fall, a turn of the wrist

The parts come from `watch/escapement_geometry.py` as drawn. Then they are bent as a workshop bends them (a hole a hundredth off, a stone a little
proud) and nothing is solved again. The angles are read off the bent parts, and the live engine runs them. The gear train's own stack is in
`analysis/train/README.md`, the files `train_depth.csv` and `train_efficiency.csv` here.

## Headline

**The distance between the escape wheel and the pallet arbor decides this watch.** One hundredth of a millimetre moves the lock by 0.50 and 0.61
degrees of the lever, a third of all there is (1.5). A hundredth on a stone moves half as much. Take this one error away and the share of
watches that fail untouched falls from 17 in a thousand to 9; no other single error saves as many.

What fails is not the lock. It is the **run to the banking**: with too little of it the lever is stopped by the wall before the tooth has let go, and the watch
stands. Drawn it is 0.5 degrees, 0.016 mm at the stone, and that figure is ASSUMED. After a watchmaker has set both stones by steps of
0.005 mm and the pin by 0.01, none of 200000 fails. That is why the stones sit in shellac and not in glue.

## The stack, in degrees of the lever

| what must stay above nothing | drawn | all errors at once, worst way | root of the squares | short, in a million | live engine at the worst |
|---|---|---|---|---|---|
| lock on the entry stone when the tooth drops | 1.50 | -0.45 | 0.75 | 0 | **knocks**: swings past 341, the jewel strikes the back of the fork |
| lock on the exit stone | 1.50 | -0.86 | 0.58 | 0 | **knocks** |
| run to the banking, entry | 0.50 | -1.12 | -0.02 | 1950 | **stands** |
| run to the banking, exit | 0.50 | -1.49 | -0.14 | 9540 | **stands** |
| lock left when a knock brings the guard pin to the roller | 1.50 | -0.22 | 0.97 | 0 | **knocks** |
| shake of the guard pin | 0.50 | -0.29 | 0.13 | 20 | |
| horn shake less guard shake | 0.26 | -0.44 | -0.05 | 5950 | runs |
| drop, entry to exit; exit to entry (wheel degrees) | 2.40 | 1.39; 1.76 | 1.97; 2.16 | 0 | knocks; stands, for want of run |
| jewel free in the notch | 0.015 mm | 0.009 | 0.011 | 0 | |

Limits are three standard deviations. At the likely corners (root of the squares) the watch runs in every row tried but the two for run: there it stands.

**Too little lock does not trip a tooth here. It gives too much swing.** A shallow tooth costs the balance less to unlock, so the swing climbs from 329 to 337 at the likely corner and past 341 at the worst, where the
jewel comes round and strikes the back of the fork: the watch gallops. Lying and fully wound there are 12 degrees to spare. Led by hand the tooth then lands on the slope of the
stone; running, it still finds the locking face, because the lever is moving. Such a watch must not leave the bench. In the corners that run, 16 strokes of 26 g each stopped none.

## Each error, as a person meets it

A 10x loupe shows 0.007 mm (one minute of arc at 25 cm, divided by ten). So "in the loupe" means: how many of the smallest things you can see.

| error | limit | lock moves | swing | seconds a day | hand and eye |
|---|---|---|---|---|---|
| escape wheel to pallet arbor | 0.010 mm | 0.50 and 0.61 deg | 3.2 deg | 1.1 | not seen as such. The lock shrinks from 0.048 to 0.030 mm: seven loupe steps to four |
| escape pivot in its hole | 0.0075 | 0.37, 0.46 | 2.4 | 0.9 | the wheel rocks a little under a touch |
| pallet pivot in its hole | 0.005 | 0.25, 0.31 | 1.5 | 0.6 | the lever gives sideways; just felt |
| each stone in its slot | 0.005 | 0.15 on both sides | 1.0 | 0.3 | half a division of the setting tool; under what a loupe shows |
| tooth that lands is long | 0.005 | 0.16 | 4.2 | 0.8 | seen as one deeper lock in fifteen |
| stones tilted | 1 deg | 0.15, 0.18 | 2.7 | 0.7 | seen against the slot |
| both banking walls | 0.010 | run 0.25 | 3.1 | 0.7 | one and a half loupe steps |
| pallet arbor to balance | 0.010 | guard shake 0.16 | 0.1 | 0.0 | the pin rubs, or does not |
| guard pin length | 0.010 | guard shake 0.15 | 0 | 0 | one stroke of the stone |
| jewel place; horns | 0.010 | horn room 0.18 | 0.6; 0 | 0.0; 0 | |
| notch or jewel | 0.003 | none | 0.7 | 0.1 | the jewel rattles or binds: felt at once |
| endshake, all three arbors | 0.03 to 0.04 | none | 0 | 0 | felt with tweezers. Heights use 0.055 of 0.105 mm at the stones and 0.065 of 0.160 at the guard pin, tilt included |

Seconds a day are what the escapement alone does to the rate before regulating. The index takes them out. What stays is the swing: 8 degrees either way, all errors as root of the squares. Limits marked in `escapement_stack.csv`: hole clearances are published, the rest is ASSUMED.

## More run?

| run to the banking | 0.50 | 0.75 | 1.00 | 1.25 |
|---|---|---|---|---|
| fail untouched, in a thousand | 17 | **6** | 24 | 207 |
| swing | 0 | -4 | -8 | -10 deg |
| rate before regulating | 0 | -0.8 | -1.5 | -2.2 s/day |

More run saves the watches that stand, until the jewel can meet the horn after a knock. With the horns as ETA draws them **0.75 would be the better drawing**. We have not changed it: it is a choice for the
escapement's owner. Another workshop sets 1.7 on another calibre.

## Hand check

A stone moved by a hundredth turns the lever by 0.01 / 1.83 = 0.31 deg. For the centre distance, 3.62 mm: move the wheel 0.01 away. The locking corner of the entry stone, 0.99 below the arbor and 1.54 to
its side, meets the tooth again after sinking 0.01 x (3.62 - 0.99) / 3.62 = 0.0073 mm, which is 0.0073 / 1.54 = 0.27 deg of the lever. The exit stone's last corner, 1.03 below and 1.79 aside, lets go 0.0072 / 1.79 = 0.23 earlier. Together **0.50**.
The other way round 0.28 + 0.33 = **0.61**. Computed 0.499 and 0.613.
Brute search on the bent outlines (`--outline`): lock 1.691 and 1.732 against 1.702 and 1.748 by formula, run 0.389 and 0.288 against 0.386 and 0.285; its own step is 0.02.

**Against another workshop's 3D model** of another watch ([rio-uhren.de, 2026](https://www.rio-uhren.de/en/blog/2026/10/28/schweizer-ankerhemmung/teil-2/)), not tuned:

| one change | they get | we get |
|---|---|---|
| exit stone 0.01 out | lock entry +0.26, exit +0.32, run entry -0.26 | +0.28, +0.31, -0.28 |
| entry stone 0.01 in | lock entry -0.30, exit -0.36, run exit +0.36 | -0.31, -0.36, +0.36 |
| one tooth 0.005 long | lock about +0.15 | +0.16 |
| both stones, how far in and out it runs | 0.025 in, led by hand; 0.045 out, with 1.7 of run | led by hand 0.024 in; running, clean at 0.020, knocks from 0.025 to 0.035. Out 0.010, with 0.5 of run |

## Temperature and air

| against 23 C and 1013 hPa, lying | rate | swing |
|---|---|---|
| 8 C; 38 C | -0.1; -0.3 s/day | -0.2; -2.5 deg |
| 900 hPa; 1050 hPa | +1.5; -0.5 | +0.9; -0.3 |

- **Air pressure: -0.0134 s/day per hPa.** Published 0.0075 to 0.015 ([US 11347187](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11347187)): a **hit**, right sign. By hand: the balance drags 0.0186 mg cm2 of air along (solved, `analysis/air`), on 63 of its own: 43200 x 0.0186 / 63 = 12.8 s/day for a
  whole atmosphere, 0.0126 per hPa. Before that air was solved, two rougher guesses gave 0.0065 and 0.0078, a miss and a bare hit. The solution was made for the drag, not for this figure.
  A storm of 30 hPa: 0.4 s/day. A flight in a cabin at 800 hPa: 2.9.
- **Temperature: -0.006 s/day per degree, inside the chronometer's 0.6. Not a prediction.** Two things cancel. The wire's stiffness against heat is ASSUMED at +9 parts in a million per degree: 43200 x (9 + 3 x 8 - 2 x 17) in a million = -0.043. Warm air is thinner, the balance carries less of it: +0.043, computed.
  One part more or less in the wire is 0.043 s/day per degree, so the limit of 0.6 allows the alloy 14 parts each way. No figure for Nivarox 2 is on file.

## A knock and a fall

The lever is not poised: its weight sits 0.71 mm off its arbor, so a blow turns it. By hand: the tooth holds it with 0.97 mN x 2.2 (the train must be pushed backwards) x 1.83 mm x sin(10.5 + 6.8 deg), against 12.95 mg x 0.71 mm:
it lifts off its banking at **13.0 g**. Engine: 13.9 for a long blow, on a ladder of 12 percent.

| length of the blow | guard pin first touches | without the pin the balance is shut out from |
|---|---|---|
| 0.35 ms (a fall on wood) | 64 g | 115 g |
| 1 ms | 30 | 48 |
| 3 ms | 19 | 24 |
| 10 ms (a stroke at tennis) | 13 | 17 |
| 30 ms | 14 | 15 |

Worst of 8 moments, across the line from arbor to centre of weight; along that line nothing happens. Lying flat, 329 degrees.

With the pin in place the watch was never shut out, up to a stop from 10 m/s. It can still be stopped: at 1 ms and 1400 g or more, a blow at just the wrong moment leaves the balance leaning on the lever. A shake starts it again.

- **A tennis forehand** is 26 g at the wrist, +/-12 ([Sensors 25, 2025, 4569](https://www.mdpi.com/1424-8220/25/15/4569); 10 ms is ASSUMED). Without the guard pin 6 of 16 such strokes shut the watch out. With it none, and it costs 3 degrees of swing.
- **A fall of one metre**, 3100 or 5000 g: the pin holds in all 16 tries, the swing falls by 15 degrees at most. That is the lever alone. The engine does not let the balance shift in its shock settings, and a bare pivot would bend (`analysis/wear/README.md`).
- **Turning the wrist** matters more than knocking it. If the case gains 5 radians a second in 20 ms, the swing lands anywhere from 311 to 340, and at 340 the jewel strikes the back of the fork (2 of 8 moments; 3 of 8
  at 10 radians a second, where the low end is 295). It needs a full spring and a flat dial: hanging, the swing is 50 degrees lower.

## Weakest

The run to the banking (0.5) and most limits are ASSUMED. One real 6497-1 under a microscope, lever led by hand, gives lock, run and guard shake in ten minutes and settles more than anything here.
