# The air on the balance, solved

Fault F01 and the scout's miss: our balance brakes too hard. Two set-ups, one solver. (a) the bench of Naperkoski's thesis, where a bare balance spun down with
nothing round it but the main plate and the balance cock. (b) our watch, swinging at 2.5 Hz with everything in place.

## What I expect, written 2026-12-24 03:41 UTC before any run

**What I had already seen:** the measured curve (4.45 rad/s2 at 100 rad/s, 1.21 at 20, at rest after 62 s), our old law (6.28 at 100, 1.33 at 20), the second code's
thin layer sum (43 percent of what grows with speed), the thesis photographs, and the walls cut from our own CAD (`walls.png`). Inertia 63 mg cm2, balance 199 mg.

By hand, (a) at 100 rad/s, in rad/s2:

| part | sum | expect |
|---|---|---|
| under the rim | film sheared across a gap of 0.335 mm over three quarters of the circle, much deeper elsewhere | 0.75 |
| top, outside and inside of the rim | the layer of a disc turning in open air, 0.39 mm at this speed, half as much again for a narrow ring; inside the ring the air goes round with it | 1.5 |
| three arms | a bar across the stream at a Reynolds number of 8, and the air between the arms already going round at a good part of their speed | 0.75 |
| pivot end and oil | positions.js, not touched here | 0.36 |
| **together** | | **3.4, somewhere from 2.8 to 4.2** |

So I expect to come out **below** the measured 4.45, with the old law 40 percent above it. At 20 rad/s I expect 0.75 against 1.21, and a run-down that lasts
longer than the measured 62 s, about 85 s.

(b) At 2.5 Hz only the film under the rim and at the wall works hard, the open faces drag a layer 1.4 mm thick. I expect 1.7e-10 N m s for the rim, 1.3 to 2.1, against
2.96e-10 in the engine today, and a swing wider by 10 to 20 degrees.

**One thing the plain equation leaves out.** dw/dt = nu (lap w - w/r2) lets the air only go round. At 100 rad/s the turning ring throws air outward, as any spinning disc
does, and fresh air comes in from above. The Reynolds number is 100 x 7 mm x 7 mm / nu = 330, so this is not small. In the watch the balance swings through five
radians, so it is not small there either. So I solve both: the plain swirl, and the whole flow in the r, z section with the throwing in it.

## What came out

Run 2026-12-24 04:02 to 04:48 UTC. `results.py` puts it together from `bench_*.json` and `watch_*.json`; nothing was set to the measured curve.

**(a) The bench.** Whole flow, with the pivots of `positions.js` (0.25 rad/s2 for the rubbing end, 0.11 at 100 rad/s for the oil) added:

| | measured | solved | plain swirl only | old hand law | I had expected |
|---|---|---|---|---|---|
| brake at 100 rad/s, rad/s2 | 4.45 | **4.69** | 3.93 | 6.30 | 3.4 (2.8 to 4.2) |
| at 80 | 3.64 | **3.64** | 3.17 | | |
| at 60 | 2.84 | **2.67** | 2.42 | | |
| at 20 | 1.21 | **0.98** | 0.96 | 1.33 | 0.75 |
| at 10 | 0.80 | **0.60** | 0.60 | | |
| from 100 to rest, s | 58 | **74** | 76 | | 85 |

It is 5 percent too strong at the top, right at 80, and **misses below: about 0.2 rad/s2 too little from 60 rad/s down**, 20 percent at 20 rad/s, and the balance runs a quarter too long.
The gap hardly changes with speed. Air fades with speed, rubbing does not, so the likely place is the pivots, whose friction and worn flat are assumed; but the bench
does not say which, and we changed neither. My own expectation was too low at every speed: I had the throwing of the air down as a note, and at 100 rad/s it is 16 percent of the whole.
The swirl is solved in 24 directions, the whole flow in four: under the cock, over the floor of the plate (two) and over the pallet window, where the throwing matters most (the rim there drags 1.7 times the plain swirl).
With the step halved the whole flow over the floor changes by 0.4 percent; with the grid halved it has not been checked.

**(b) The watch, swinging.** In N m s: rim **2.34e-10** (expected 1.7, 1.3 to 2.1: too low again; the hand law had 2.96), arms 3.5e-11 at 300 degrees and 2.7e-11 at 150. The air
turns round five times a second and has no time to be thrown: at 300 degrees that adds 0 to 4 percent. Most of the drag is plain shear of the films under the rim and, over 29 percent of the
circle, under the cock and its neighbours; a section with metal above takes half as much again as an open one. These are the four rows `air` in movement.yaml.

The engine's swing, half a turn down, went from 296 to **329** degrees lying and from 255 to **279** hanging. Expected: 10 to 20 degrees wider. It is 33 and 24.

**How much is guessed**, in percent of the watch's rim and arm drag (`spread.json`, plain swirl, six directions):

| changed | rim | arms |
|---|---|---|
| grid 0.05 to 0.025 mm | +0.7 | +0.4 |
| rim 0.05 mm lower, higher (its height is assumed) | +3, 0 | +5, -4 |
| roof of the cock over the rim at 0.90 in place of 0.725 mm (ours is assumed; four of the 24 directions run under it) | -4 | -1 |
| case back 0.2 or 1.0 mm over the movement (0.5 assumed) | 0 | 0 |
| drag number of an arm x 0.7, x 1.4 | 0 | -26, +30 |

- **The arms** are the one guessed law: the drag number of a round bar, 1 + 10 Re^(-2/3), on three rectangular bars, spread evenly round the circle. They are 13 percent of the air, so 40 percent wrong
  there is 4 or 5 percent of the air. `arm_drag.py` would replace the guess by a solved bar; it has not finished a run.
- **Round the circle** each direction is solved as if its walls went all the way round. Air dragged from a tight place into an open one is not in this.
- Left out: hairspring, roller and the wheels' own turning.
- **The solver** gives a drum turning in a tube to 0.0 percent. A thin disc in open air comes out 4 to 11 percent over the formula for a disc without an edge; ours has one, so that test is only a rough one (`test_air.py`).

Warmth and pressure: the hand laws in positions.js carry the solved numbers to other weather. Against the solver at 8 C, 38 C and 800 hPa the rim agrees within 0.5 percent, the carried air within 2.

`analysis/positions_air.py`, which gave the old rim figure, is superseded.

## Against the second code

`analysis/second_code/air2.py`, written apart, with three half planes in place of 24 sections. It shares the arms' drag number and our cut of the walls, so it says nothing about those.

| | second code | here |
|---|---|---|
| watch, 270 degrees, rim and arms as one drag, N m s | 2.66e-10 | 2.67e-10 |
| bench at 100 rad/s, rim + arms, 1e-9 N m | 22.9 + 3.6 | 23.8 + 3.5 |
| rim, section under the cock, N m s | 2.59e-10 | 3.27e-10 |

The last line looked like a miss. It is the drawing: the second code has the cock's roof at 0.9 mm, from an earlier cut; the cock has since come down to 0.725, 0.195 mm over the rim.
With the roof at 0.9 and the wall at 7.6 mm our solver gives 2.65e-10, 2 percent off. The same change of the drawing had left one stale section (330 degrees) in our own bench; it is run again.

Both codes leave the same gap on the bench: some 2 to 3e-9 N m below 60 rad/s, where our pivot end rubs with 1.56e-9. A worn flat of 0.023 mm in place of the assumed 0.012 would close it. The watch would then swing
321 degrees lying in place of 329, and hang as before. We have not taken it: a number set from this bench can no longer be tested on it.
