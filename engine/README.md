# The engine

`engine.js` is the watch running: balance, lever and escape wheel as three rigid bodies that touch where their real outlines
touch. No dependencies, the same file in node and in the page.

    import { createEngine } from './engine.js';
    const sim = createEngine(params, geometry, { amplitude: 270 });   // build/params.json, build/geometry.json
    sim.set({ gravity: [0, -9.81, 0], windTurns: 4, beatErrorDeg: 0.5 });
    sim.step(1 / 60);          // or 1e-7: the same run to 1e-9 rad
    sim.state                  // angles, contacts with point, normal, force and sliding speed, amplitude, broken
    sim.events.splice(0)       // what happened since you last looked, in time order
    sim.settle()               // jump to the steady amplitude, return rate, amplitude, beat error (about 0.2 s of work)

`node engine/run.mjs --table all` prints the tables and writes `build/run_*.json`. `node tests/engine_basic.mjs` checks the
promises: the caller's dt does not matter, energy closes, halving the step moves the rate by less than 0.1 s/day.
`node tests/engine_failures.mjs` breaks the watch and checks that it fails and says so. Speed in node, one core of a crowded machine:
about 60 times real time.

## Settings

windTurns, gravity (m/s2, movement frame), oilYears or oil {balance, pallet, train}, temperature (C), poise {ug_cm, angle from the
jewel}, beatErrorDeg, stoneShift {entry_mm, exit_mm} (plus is deeper), freq, inertia, springBend_mm (a number, bent at 0.93 of the
length, or {at, mm}), indexDeg, pinGap_mm, pinningShift_deg (the place where the wire leaves the collet, turned; plus is more wire, and the wire is recut to
the beat), pinLean_mm (where the wire rests between the pins, plus is nearer the outer one), pressure_hPa, trainRipple (on: the push breathes as train teeth come and go; settle() and the
tables work on the mean). An unknown name is an error.

To break it: stoneFriction (0.30 is dry), springStrength (a factor), drawShift {entry_deg, exit_deg} (minus 13 leaves no draw), guardPin and
horns (false takes them away).

Anything that touches the wire (bend, index, pin gap, temperature, gravity) solves the hairspring again with `hairspring.js`, about
30 ms once warm, and the new torque takes over when the balance next turns round, as if you had bent it between two swings. To keep
a page smooth pass `solveSpring: (spec, done) => ...`: post `spec` to a worker, call `buildSpring(params, spec)` there, post the arrays
back, call `done(arrays)`. `sim.set({inertia})` is a heavier balance on the same wire, so the rate moves; `freq` is another watch and the
wire is cut anew for it.

## Events

jewel_strikes_notch, unlock, impulse_starts, jewel_impulse, drop, lock, bank are the ones every beat has. jewel_touch and
tooth_strikes are the small bounces after them. guard_pin, overbank and rebank mean trouble. `energy_J` is what the blow destroyed.

## Knocks from outside

`sim.shock({ g: 100, ms: 2, direction: [-1, 0, 0], spin: 0 })` is a half sine push on the case. In the frame of the plate it is a change of
gravity, so it acts on the lever, which is not poised, on the poise error of the balance and on every loaded pivot. `spin` is the peak of a
turning blow in rad/s2; every body feels it. A blow with g x ms over 1600 (a stop from 10 m/s) is refused: the watch runs on untouched and an event
`blow_refused` carries `why`, "No watch part survives this blow." The spring's own sag and the shock setting of the balance jewels are left out.
`sim.twist(rad_s)` is the turn of the wrist that starts a stopped watch.

## When it breaks

`sim.state.broken` is null or `{ kind, why }`, with `why` in plain words. `node engine/run.mjs --table failures` runs 19 cases.

| kind | what the model did |
|---|---|
| no_lock | stones 0.05 mm too far in: a tooth lands beside the locking face, the lever is pushed back on to the roller, it stops within ten seconds |
| rebanking | mainspring half again as strong: near 342 degrees the jewel hits the back of the fork. Clears itself when the swing comes down |
| overbanked | guard pin gone and a knock of 100 g: the lever crosses over while the balance is away and the balance is shut out |
| coils_touch | hairspring bent 0.3 mm: two coils meet. The push between them is not computed, so take no rate from here on |
| run_down, stopped, runs | spring spent; too little swing to unlock; more than one tooth in a swing |

Three things that did not stop it. Dry stones: friction 0.30 takes about 80 degrees off the swing. No draw: nothing at first, but after one knock of 100 g the
lever stays leaning on the roller, and the swing is down 60 degrees and the rate off by 100 s/day ten seconds later. No horns: the corners of the notch caught
the lever at all eight instants tried.

## Two amplitudes, and what 44 degrees means

`readout().amplitude_deg` is how far the balance really turns. A timing machine cannot see that. It times from the first noise (jewel on
notch) to the loudest (tooth landing), is told a lift angle, and prints lift / (2 pi f t).

In the model the balance turns 44.0 degrees from the first touch of the jewel until the tooth lets go, and the tooth lands about 0.9 ms
later, so between the two noises it turns 48. That leaves two readings of ETA's 44, and we do not know which one ETA means:

* **44 is the geometry**, touch to letting go. Then a machine set to 44 prints too little: 300 for a true 329. This is how the drawing was
  read, and the drawn parts give 43.7 with an assumed lock of 1.5 degrees.
* **44 is the angle between the noises**, as the makers of timing machines define it. Then a machine prints the true swing, and our escapement has 4
  degrees too much.

`readout().machine` gives both to a page: `amplitude_deg` with the lift angle as set (`readout({ lift: 48 })` turns the knob on the machine), and
`angle_between_noises_deg`. Set the first to the second and the machine prints the true swing to within a degree. `sim.noises()` lists the
knocks of the last two beats.

The efficiency of the train is 0.684 while the wheel goes forward. The table prints 0.654, because it also counts what is lost when the lever
makes the wheel recoil.

## Taking things out

`createEngine(P, G, { escapement: false })` is a balance swinging free on its spring; add `spring: noSpring(P)` for a balance spinning down
with no spring. `spring: perfectSpring(P)` is a wire whose torque is exactly proportional to the angle. `train_efficiency: 0.4` replaces the
computed train. For another balance or beat change `params.balance.inertia`, `params.balance.mass`, `params.beat.beats_per_hour` before
calling; the wire is cut to suit.

## Where the numbers come from

Nothing has been tuned to a watch. In particular nothing was tuned to ETA's 320 and 180, or to `validation/outside/bench_readings.csv`.

| what | rests on |
|---|---|
| outlines, lift, drop, draw | ETA's vector drawing, `analysis/escapement_from_drawing.py`; the lock of 1.5 deg is assumed |
| mainspring | shape computed (`mainspring.js`); height set by one published number, ETA's 19.13 N mm half a turn down. ETA's 15.40 after 24 h is then a check: 16.1 |
| train | teeth and pivots computed (`train.js`) from two friction numbers, 0.20 dry teeth and 0.11 pivots, middles of published ranges, **assumed** for this watch |
| air | solved round our own rim, plate and cock (`analysis/air`, rows `air` in movement.yaml); `positions.js` scales it with warmth, pressure, beat and size. On the one bench there is: 5 percent over the measured brake at 100 rad/s, 20 percent under at 20 |
| balance pivots, oil | `positions.js`, friction 0.10 and the worn flat of the pivot end **assumed**. The same bench says they rub more than this |
| weight of the fork 14.2 mg | weighed on a real 6497-1 (Naperkoski 2022). His escape wheel with pinion weighs 20.1 mg, ours 12.6 as drawn: unexplained |
| age of the oil | `oilAge()` in `train.js`; dry stone 0.30 **assumed** |
| wire's own friction | 1/8000 a radian, published for Ni-Span-C 902, **assumed** the same for Nivarox |
| tooth on stone 0.12, jewel on notch 0.12, lever pivots 0.12 | **assumed** |
| bounce 0.35, guard pin's shake 0.5 deg | **assumed**; the horns are as drawn, and the shake must stay under the 0.76 deg at which the jewel would catch them |
| rate at 270 deg dial up without escapement | set to zero by cutting the wire; every other rate is left to fall |

## Two things the model says that a watch may not

**A knock in the middle of the lift.** The push passes from the slope of the stone to the slope of the tooth. Where the two are not parallel the wheel must
change speed at a stroke, leaves the stone for a tenth of a millisecond and lands on it again, with 16 to 28 nJ against 125 for the landing at the end. The
mechanism is real. Its size hangs on how much higher the heel of the tooth stands than the toe: 0.0996 mm read off the drawing, good to
about 0.015. At 0.13 the knock is gone (`analysis/escapement_handover.py`). One recording is quiet at that moment, so the real tooth is probably a little
steeper than we read it. We kept the drawing. Do not make a feature of this sound.

**The first day.** Watch W01 gains 9 s/day dial up from 2 to 24 hours, ours loses about 2 since the pins stand closer (0.011 mm) and the air is solved. Nothing in the escapement turns the sign: alone, on a perfect spring, it gives
-0.6, and -0.6 to -0.9 with more draw, more friction, more bounce, a heavier wheel or 3 degrees of beat error. The rest is the spring and its index pins:
with the play closed the whole watch gives -0.6, at 0.05 mm it gives -9. A wire pressed 0.3 mm against the inner pin gives +2, still not +9. Open.

Left out: bending of lever, teeth and arbors (a knock is instant here, some 10 us in steel), grease dragged by the stones, air on lever and
wheel.
