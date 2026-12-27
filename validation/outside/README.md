# Measurements by other people

These files hold what the model is checked against, and what it was built from. Mixing the two would make a test worthless, so each row
says which it is. **Test** files must never be used to choose a number in movement.yaml. **Input** files already were.
Every file opens with its source, date read, how it was read and its error.

`node validation/compare_outside.mjs` runs the engine against all the test files and writes validation/REPORT.md.

## Tests: keep the model away from these

| File | What it holds | Why it is a fair test | What would spoil it |
|---|---|---|---|
| bench_readings.csv | Rate and amplitude of real 6497 and 6498 watches, by position and hour | Other people's watches and machines; none was used to set a number | Changing friction, poise or escapement values after looking at W01 or W02. W01 is the best (six positions, 0 and 24 h) but its lift angle was set to 48: use the amplitude_at_44 column. Never score X rows: those pages were not read |
| pivot_quality_factor.csv | Losses of a balance flat and hanging, ten oils, ten movements | Measured without an escapement by Rolex on another calibre, so it tests the pivot friction law alone | Setting the pivot friction or the oil law from it. Put the 3130's balance and beat in first: 14 mg cm2, 4 Hz. Its pivot size is not on file, so test the ratio flat to hanging and the trend with oil, not the level |
| spin_down_6497.csv | Balance of a real 6497-1 slowing with no hairspring | Same calibre, no escapement and no spring: air and pivots alone | Fitting the air or pivot terms to it. Lying, dial down; oil not stated |
| tick_6497_W02.csv | Sound of one beat of a real 6497 at 277 degrees | A recording of the calibre itself | Setting lock, drop or restitution to match the peaks. Compare times; the ringing belongs to the case and microphone |
| tick_witschi_28800.csv | Sound of one beat at 28800 beats an hour, 297 degrees, lift 52 | A maker's example with a printed scale in milliseconds | As above. Not a 6497 |
| thesis_6497.csv | Everything one thesis weighed, timed and filmed on one new 6497-1 | One watch, one author, before us | The weighed balance (199.0 mg) is now an input. The filmed swing cannot be told from others 60 degrees away: `node validation/filmed_watch.mjs` |
| losses.csv | Quality factor, air's share, escapement and train efficiency | Separate laboratories and textbooks | Read the kind column: only "measured" rows can test anything. The Swiss lever efficiencies are all calculated or stated |
| limits.csv | ETA's delivery limits and ISO 3159 | Set by makers, not by us | Wide limits: passing them proves little. ETA's 0 h means 1 to 3 hours after winding |

First to last noise, by the machine's own formula, t = 2 / w x asin(lift / 2A), gives 10.1 ms for W02 and 7.0 ms for the Witschi screen. The traces read
10.2 (printed) and 6.7. That is the same formula on both sides, so it checks our reading, not the watch. The middle noise is the free
information: it peaks 4.7 to 5.3 ms after the first in W02 and starts at 2.2 ms on the Witschi screen.

## Inputs: already used in movement.yaml, so not a test

| File | Used for |
|---|---|
| arbor_positions.csv, wheel_diameters.csv, part_profiles.csv | positions, tooth counts, sizes |
| escapement_drawing.json, hairspring_drawing.json | escapement and hairspring shape |
| oils.csv | oil thickness against temperature |
| friction_ruby_steel.csv | range for steel on ruby; no measurement with 9415 is on file |
| common_statements.md | things commonly said about this watch, checked |

ETA's torque, lift angle, running time and beat are inputs too, and so is the 1981 inertia. The thesis inertia (55.6 mg cm2) was not used.

## Not on file

- Steel on ruby with 9415, measured. Settled by: the full text of Eggli 2020, or a friction test.
- Unlocking, impulse and drop timed by camera. Settled by: the full text of Rolland 2017.
- Efficiency of a Swiss lever escapement, measured rather than calculated.
- A measured torque curve of the 6497-1 mainspring. Settled by: one new spring in a barrel on a torque bench.
- Rate against temperature for Nivarox 2 with a brass balance; rate after a magnetic field for any 6497.
- Amplitude hour by hour. Only 0, 8 and 24 h are here, plus four running times.
