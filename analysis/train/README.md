# The gear train: 88/12, 80/10, 60/8, 70/7

    . ~/shop/env.sh; python -m analysis.train.train      # about 45 s on a busy box: everything below, train.json, tolerances/train_*.csv
    python -m analysis.train.mesh                        # the four meshes alone, 5 s

`mesh.py` rolls the tooth and leaf outlines of `watch/gears.py` against each other. No cycloid formula is used in the rolling. `train.py`
adds friction, loads the ten bearings and repeats it for wrong depths. The live copy is `engine/train.js`; it draws and rolls its own teeth,
and the last step of `train.py` stops with an error if the two differ by more than half a percent (now 0.12 percent).

## Headline

**0.68 of the barrel's torque reaches the escape wheel; 0.62 to 0.75 for nine trains in ten.** The old hand figure was 0.72.
Teeth lose 6 percent a mesh, bearings 1.5 to 3.6 percent an arbor. Lying or hanging changes it by a thousandth.

| mesh | teeth pass | torque over one tooth | first touch, before the line | contact ratio | jams when too deep by |
|---|---|---|---|---|---|
| barrel 88 / 12 | 0.940 | 0.89 to 1.00 | none (+0.7 deg) | 1.54 | 0.064 mm |
| centre 80 / 10 | 0.941 | 0.89 to 1.00 | 2.8 deg | 1.41 | 0.060 mm |
| third 60 / 8 | 0.939 | 0.88 to 1.00 | 8.1 deg | 1.22 | 0.047 mm |
| fourth 70 / 7 | 0.937 | 0.87 to 1.00 | 11.5 deg | 1.16 | 0.036 mm |

Angles are the pinion's. "Contact ratio" counts pairs within 2 um of touching, as in a watch with real pitch errors. Efficiency is found twice, from
the forces and from the turned angles; the two agree to 0.0001. With an exact epicycloid the rolled ratio after the line of centres is
10.000 +/- 0.001, so the method finds the conjugate action without being told. The two arcs a side that the CAD uses move the speed ratio by up to 2 percent.

## Hand check, one mesh

Fourth wheel on escape pinion. After the line of centres the push passes through the pitch point, so with the pinion `a` past the line the
tooth passes 1 / (1 + mu (1 + zp/zw) tan a). It lets go at 39.5 deg and the next picks up 51.4 deg behind, at -11.5. With mu = 0.20:
mean of 0.22 tan a from 0 to 39.5 deg is 0.22 x ln(1/cos 39.5) / 0.689 = 0.0828; from -11.5 to 0 it is 0.22 x 0.101 = 0.022.
Weighted 0.77 and 0.23: 0.069 lost, less the second order 0.003: **0.934** against 0.937.
Bearing of the escape pinion: 0.0043 and 0.0044 N on pivots of 0.069 and 0.079 mm radius x 0.11 = 7.1e-5 N mm of 3.1e-3: 2.3 percent, as computed.
Whole: 0.985 x (0.940 x 0.965)(0.941 x 0.979)(0.939 x 0.968)(0.937 x 0.977) = **0.685**.

## What decides it

1. **Friction of brass on steel, dry** (65 percent of the spread). Watch teeth are not oiled. 0.20 is our middle and it is ASSUMED between sources:
   - leaded brass CuZn39Pb3 dry, 7 N, 100 mm/s: about 0.25, measured, but on an alumina ball, not steel ([Proc. Estonian Acad. Sci. 74, 2025, p. 257](https://kirj.ee/wp-content/plugins/kirj/pub/proc-2-2025-253-259_20250520155728.pdf));
   - steel on brass, at rest: 0.35 dry, 0.19 mineral oil, 0.11 castor oil (CRC Handbook, quoted by [TimeZone, 2002](https://www.timezone.com/2002/09/28/coefficients-of-friction-for-various-horological-materials/); handbook not seen);
   - brass on steel, oil film broken: close to 0.2, measured ([Moshkovich and others, Wear 320, 2014, p. 36](https://www.epfl.ch/labs/tic/wp-content/uploads/2018/10/A12_Friction-wear-and-plastic-deformation-of-Cu-and-brass-under-lubrication-conditions_2014_Wear.pdf)).
   Range run: 0.11 to 0.30. A torque reading at the fourth wheel against the barrel would settle it.
2. **Depth of the four meshes** (23 percent). See below. Centre distances are given a standard deviation of 0.007 mm, ASSUMED.
3. **Friction of the pivots** (11 percent). 0.07 is measured: 20AP steel at 900 HV on ruby with fresh 9010, 10 N, 10 mm/s; dry the same test gave 0.46
   ([EP 2687580 B1](https://patents.google.com/patent/EP2687580B1/fr), test II). 0.15 is the CRC figure, clean or oiled. We take 0.11. HP1300 itself has not been found measured.

Reading the table of friction: teeth 0.11 and pivots 0.07 give 0.80; 0.30 and 0.15 give 0.58.

## A hundredth of a millimetre

This is the part a drawing does not say. At the exact depth, drive passes from one tooth to the next almost on the line of centres. Set the wheels
0.01 mm further apart and the next tooth takes over 9 to 14 degrees earlier; the mean loss falls by 1 to 3 percent a mesh, but the push dips. Set them 0.01 mm closer
and the teeth stay together too long, the mean falls by 2 percent, and the wheel then hands the leaf over with a surge.

All four meshes 0.01 mm deep give 0.63 for the whole train, all four 0.01 mm shallow 0.75: the same parts, the same oil.

| fourth on escape pinion | 0.04 deep | 0.02 deep | right | 0.02 shallow | 0.04 shallow | 0.10 shallow |
|---|---|---|---|---|---|---|
| teeth pass | jams | 0.901 | 0.937 | 0.949 | 0.946 | 0.936 |
| torque over a tooth | - | 0.81 to 1.18 | 0.87 to 1.00 | 0.77 to 1.01 | 0.70 to 1.02 | 0.56 to 1.09 |
| first touch before the line, deg | - | 1 | 11 | 23 | 23 | 24 |

So too deep stops a watch at once (0.036 mm on the escape pinion) and too shallow makes it weak and uneven once a leaf. All rows: `tolerances/train_depth.csv`.

## Against other people

| what | they say | we get | tuned? |
|---|---|---|---|
| too deep: the push rises and the wheel runs ahead ("chute"); too shallow: the push falls, can stop ("arc-boutement") | Reymondin and others, Théorie d'horlogerie, p. 97 | the same signs, table above | no |
| a pinion of 6 meets its tooth early | "about 18 degrees", Kelly, A Practical Course in Horology, 1944, p. 65 | 15.8 | no |
| pinion of 10: contact begins on the line; 8: slightly before | Kelly p. 62, figures 1 and 2 | 2.8 and 8.1 deg | no |
| pinion of 7 begins with a third of the leaf still to come, about 6 deg | Goodrich, The Modern Clock, p. 214 | 11.5: **miss**. His own tooth height gives 13 by the same sum | no |
| whole train | 0.9 a stage, 0.66 in all, a rule: Reymondin p. 90 | 0.68 | no |
| | 0.69 calculated, a 4 Hz watch (validation/outside/losses.csv) | | |
| | "around 70 percent", stated ([Velociphile, 2026](https://velociphile.substack.com/p/from-barrel-to-balance-wheel)), who reports about 80 from Seiko Epson | | |
| torque at the escape wheel swings by up to 25 percent on a steady spring, simulated, other teeth | [TU Dresden](https://tu-dresden.de/ing/maschinenwesen/imm/me/forschung/mehrkoerpersystem-simulation/Mechanische_Kleinuhren_MKS?set_language=en) | nine tenths of the time within 0.88 to 1.12 of the mean | no |

None of the whole-train figures is a measurement we could read. That is the weakest point: **nobody we found has published a measured train efficiency.**

## Pressure on the teeth (full wind, 19.8 N mm)

Barrel tooth on centre leaf: push 2.34 N over 0.77 mm. Hand: E* = 78.8 GPa, radius 0.835 mm: sqrt(2.34/0.77 x 78800 / (pi x 0.835)) = 302 MPa; on the first arc of the tooth, radius 0.317: 490.
Computed 301 to 492 MPa on the flat of the leaf. In the first degree or two, where the rounded edge of the leaf takes the load, 955 MPa. Hard brass (yield 450 to 550 MPa, handbook)
starts to flow under a line contact near 1.7 x yield, 750 to 930. So a new barrel tooth is bedded in at one line near its pitch circle, and the pinion shows it as a bright band. Centre wheel on third pinion is as bad
(434, and 878 on the edge) because the wheel is only 0.24 mm thick. The earlier hand sum (613) used a guessed width of 0.4 mm. An exact epicycloid has zero radius at the pitch circle and would be worse: a reason why watch teeth are cut as arcs.

## Finer steps

48 positions and 200 points a face: 0.6849. 144 and 600: 0.6840. The live module: 0.6841.

## Not in it

Teeth bend by well under a micron and share the load at the hand-over; pitch errors from the cutter; dirt; the drag of oil in the bearings (under a ten thousandth of the torque even at 0 C, so cold oil slows the balance and not the train);
the friction of the coils, which is in `engine/mainspring.js`. Out of round is in the live module only: 0.010 mm for a wheel and 0.005 for a pinion, ASSUMED.
