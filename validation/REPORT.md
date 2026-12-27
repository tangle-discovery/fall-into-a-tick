# The model against other people's measurements

Written by `node validation/compare_outside.mjs`, 2026-12-24T04:52Z, on commit 981234e with changes not yet committed in build/geometry.json. Do not edit by hand.

**6 hits, 0 of them through a narrow door; 7 misses; 15 not a fair test.** Of the 5 fair tests with a narrow door the model passes 0.

A **miss** lies outside the measurement by more than the measurement's own error; its size is counted from the nearest edge. **Not a fair test** means the number was set to that source, or was changed because it failed that test, or that one size nobody has measured decides the answer; the bracket says how it would have been scored. A number changed because a test, or one close to it, had missed cannot win a hit there; if the test still misses, it stays a miss. Nothing was tuned to make a miss go away. Few sources state an error; where it is ours, the line says so.

The **door** is how much room a test leaves: every answer that would pass (the measurement, its error on both sides, and the span of our own answer where we give a span) as a share of the middle of the measurement. We call it narrow at 20 percent or less, one rule for every test. A hit through a wide or an open door says little; a miss counts whatever the door.

**Two readings of 44 degrees.** A timing machine times from the first noise to the landing and turns that into a swing with the lift angle it is told. In the model the balance turns 44 degrees while the jewel is in touch, but 48.2 between the two noises. If ETA's 44 is the touch, which is how we read it, the machine prints 300 for a true 329. If it is the angle between the noises, which is how the makers of the machines define it, it prints the true swing, and our escapement has 4 degrees too much. ETA does not say. Every swing below is given both ways, and where the two would get different verdicts the test is not counted.

## Swing on the bench

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| Swing lying flat, fully wound | 300.2 or 329.5 | 271 to 316.5 ±3 | deg | 18 % | **not a fair test** (would be a hit) |
| Swing hanging, fully wound | 255.9 or 278.6 | 207.5 to 290 ±3 | deg | 36 % | **hit** |
| Swing lost when stood on edge | 44.2 or 50.9 | 15 to 67.5 ±3 | deg | 142 % | **hit** |
| Swing lost in 24 hours | 25.3 or 27.8 | 10 to 47.5 ±3 | deg | 151 % | **hit** |
| Swing of one new ETA watch, filmed | 329.5 | 192 | deg | none given | **not a fair test** |

**Swing lying flat, fully wound.** *Dial up and dial down, half a turn down from full. Error: ours, for machine and pick-up.*
Watches: W01 316.5, W02 275, W06 275, W08 271, W10 300, W11 300, W12 305, W13 280. The span takes in much of what a healthy watch can do, so it is just inside our rule for a narrow door. If 44 is the angle between the noises, our 329 is wider than any of the eight.
*Set to this source or its kin?* No. The readings came in while friction and air were still being written, so the team had seen them, but no number was set to them. [Owners on watchrepairtalk.com, 2016 to 2025, topics 34934, 5200, 30705](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Swing hanging, fully wound.** *Mean of four hanging positions, half a turn down from full. Error: ours, as above.*
Watches: W01 281.8, W02 237.5, W06 207.5, W10 240, W11 235, W12 290, W13 255.
*Set to this source or its kin?* No, as above. [Owners on watchrepairtalk.com, 2016 to 2025, topics 34934, 5200, 30705](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Swing lost when stood on edge.** *Mean lying less mean hanging, fully wound. Error: ours, as above.*
Watches: W01 34.8, W02 37.5, W06 67.5, W10 60, W11 65, W12 15, W13 25. Errors common to one machine cancel here, so this is a better test of the pivots than either swing alone.
*Set to this source or its kin?* No, as above. [Owners on watchrepairtalk.com, 2016 to 2025, topics 34934, 5200, 30705](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Swing lost in 24 hours.** *Mean lying, fully wound less 24 h. Error: ours, as above.*
Watches: W01 47.5, W06 10. Only two, and the owner of W01 suspects its first reading is high. Hanging, W01 loses 45.5 and the model 25.3.
*Set to this source or its kin?* In part: the mainspring curve behind it is fitted to ETA's torque at half a turn. Nothing was set to these watches. [Owners on watchrepairtalk.com, 2016 to 2025, topics 34934, 5200, 30705](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Swing of one new ETA watch, filmed.** *Dial down, fully wound, true swing on both sides. Error: none that can be given, see below.*
Taken as printed it is a miss by 137 degrees, and that is how we first counted it; but it was read from the angle between two arms of the balance in two pictures at rest, 24.71 degrees, and the balance has three equal arms, so swings of 192, 228, 252, 288, 312 fit the pictures alike (ours lies near one of them, which proves nothing: they are 25 to 35 apart). With everything the thesis measured put into the engine our swing goes to 328, not down to 192; that would take 53 percent of our torque. By the thesis's own run-down of the balance the lever would pass on 14 percent of its work at 192 and 33 at 312, and the books say 36 to 43 (validation/filmed_watch.mjs).
*Set to this source or its kin?* No. [B. Naperkoski, thesis, Virginia Tech, 2022, PDF p45 to p48](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/de16823f-d950-46e5-997c-22a892498e8f/content)

## Rate on the bench

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| Rate, best to worst position | 7.4 to 10.1 | 4.5 to 19 ±2 | s/day | 180 % | **not a fair test** (would be a hit) |
| Rate change over the first day | -2.3 | 9.3 ±1.5 | s/day | 32 % | **miss by 11.6** |
| Rate lying less rate standing | 6.4 | -3.3 to 0.5 ±1 | s/day | 414 % | **miss by 5.9** |

**Rate, best to worst position.** *Six positions, fully wound; the model's range is every place on the rim where the poise error can sit. Error: ours, 1 s/day a reading.*
Watches: W01 4.5, W02 19, W06 10, W17 16, W18 11. After 24 h the watches give W01 8.6, W06 12, W17 16 and the model 10.1. W18 came down from 11 to 2 after poising in motion, so the size depends on the hand that poised it.
*Set to this source or its kin?* In part: the play at the index pins was changed from 0.030 to 0.011 mm, for a published rule (Kleinlein, 1920), after these readings had been seen. With 0.030 the model gave 12.7 to 16.8, a hit then. The poise error, 8 ug cm, is the middle of three watches weighed by Rolex. [watchrepairtalk.com topics 34934, 30705; omegaforums.net thread 75013](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Rate change over the first day.** *Dial up, 24 h less fully wound. Error: ours, 1 s/day a reading.*
The real watch gains as it runs down, the model loses. Mean of six positions: watch 6.9, model -2.4. It is one watch, its owner doubts the first reading, and how its spring is pinned is not known, so we cannot say why.
*Set to this source or its kin?* In part, through the play at the pins, as above: a hit would not have counted, and the miss stands. With 0.030 mm the change was -5.4. The mean rate is set by construction, its change is not. [watchrepairtalk.com topic 34934, watch W01, 25 and 26 January 2024](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Rate lying less rate standing.** *Mean of two lying positions less mean of four hanging ones, fully wound. Error: ours, 1 s/day.*
Watches: W01 0.5, W02 -3.3. The first run of this test, with 0.030 mm of play at the pins, gave 12.5, and that miss stays on record. A heavy spot on the rim cancels over four hanging positions, so what is left is the pins, the spring and the pivots.
*Set to this source or its kin?* In part, through the play at the pins, as above: a hit would not have counted. [watchrepairtalk.com topic 34934, watches W01 and W02](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

## The balance alone

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| How freely the bare balance turns | 349 | 331 ±17 | Q | 10 % | **miss by 18** |
| Time for the bare balance to stop | 75.3 | 61.9 ±3 | s | 10 % | **miss by 13.4** |

**How freely the bare balance turns.** *No hairspring, no escapement, lying dial down, speed as in a swing of 270 degrees. Error: ours, 5 percent; the source gives only R2 0.9997.*
Q is how slowly a swing dies: 6.28 times the energy held over the energy lost in one swing. At 100 rad/s the real balance slows by 4.45 rad/s2 and ours by 4.69, at 20 by 1.21 and 0.98: the air is right when it turns fast, and something that does not fade with speed is too small in ours, most likely the rubbing at the pivots.
*Set to this source or its kin?* In part: the air round the balance was solved afresh because this test had missed (255 with a hand law). Nothing in it is set to the measured curve, and what was expected stands written before the run (analysis/air/README.md), but a hit would not have counted. The weight of the balance, 199 mg, comes from the same thesis, but from its scale and not from this run. [B. Naperkoski, thesis, Virginia Tech, 2022, PDF p70 and p78, Table 6](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/de16823f-d950-46e5-997c-22a892498e8f/content)

**Time for the bare balance to stop.** *From 109 rad/s, no hairspring, lying dial down. Error: ours, 5 percent.*
The last seconds are all rubbing at the pivot end, the part of our friction with the weakest source, and that is where ours runs on too long.
*Set to this source or its kin?* In part, as above. With the hand law it came to 63.7 s for a thin rim, a hit then, and 58.4 for the true one. It also leans on the weighed balance. [B. Naperkoski, thesis, Virginia Tech, 2022, PDF p70 and p78, Table 6](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/de16823f-d950-46e5-997c-22a892498e8f/content)

## Ten oils in another watch

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| Loss on edge over flat, thick oil | 1.02 to 1.16 | 1.21 ±0.01 | times | 13 % | **miss by 0.05** |
| Loss on edge over flat, 9010 | 1.15 to 1.58 | 1.31 ±0.01 | times | 34 % | **not a fair test** (would be a hit) |
| Flat loss, thickest oil over 9010 | 1.33 to 2.75 | 1.49 ±0.01 | times | 97 % | **not a fair test** (would be a hit) |

**Loss on edge over flat, thick oil.** *Rolex 3130 balance, 4 Hz, 280 degrees, oil of 12.9 St; model over nine guesses of the balance's size and pivot. Error: rounding of the printed figures; the source gives no error.*
In the model thick oil lifts the pivot off the jewel, and the difference between lying and hanging goes away. In ten real watches it stays, so the pivots go on rubbing. With the thin oil a watch really gets, the model rubs too, so the 6497-1 runs above do not lean on this.
*Set to this source or its kin?* No. Seen by the team after the friction law was written. [Rolex SA, US 11392091 B2, description of figures 3 to 8](https://patents.google.com/patent/US11392091B2/en)

**Loss on edge over flat, 9010.** *As above, Moebius 9010, 1.2 St. Error: as above.*
The size, weight and pivot of the 3130's balance are not on file, and they decide the answer. A micrometer on one 3130 balance would make it a test.
*Set to this source or its kin?* No. [Rolex SA, US 11392091 B2, description of figures 3 to 8](https://patents.google.com/patent/US11392091B2/en)

**Flat loss, thickest oil over 9010.** *As above, 44 St over 1.2 St. Error: as above.*
The guessed sizes decide this one too. All ten oils, thinnest first, flat loss as a multiple of 9010, measured then model: 9010 1.00 then 1 to 1; A (PAO) 0.99 then 1 to 1; HP500 1.07 then 1.03 to 1.13; B (PAO) 1.07 then 1.03 to 1.19; HP750 1.09 then 1.04 to 1.2; HP1000 1.12 then 1.05 to 1.29; C (PAO) 1.13 then 1.07 to 1.41; HP1300 1.16 then 1.07 to 1.41; D (PAO) 1.22 then 1.14 to 1.77; E (PAO) 1.49 then 1.33 to 2.75.
*Set to this source or its kin?* No. [Rolex SA, US 11392091 B2, description of figures 3 to 8](https://patents.google.com/patent/US11392091B2/en)

## The tick

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| Middle noise of the tick | 2.6 | 3.9 ±0.3 | ms | 15 % | **miss by 1.3** |
| Last noise after the landing | 10.7 | 11.8 to 12.9 ±0.3 | ms | 14 % | **miss by 1.1** |
| Middle noise on Witschi's screen | 0.26 | 0.33 ±0.02 | share | 12 % | **not a fair test** (would be a miss by 0.07) |

**Middle noise of the tick.** *Dial up, wound so that a timing machine prints 277 degrees; from the first noise to the start of the second. Error: reading the picture.*
Ours comes too early, and the weight of the parts explains only some of it: with the masses of our own solids it comes at 2.6 ms, with wheel and fork scaled up to the weights measured on a real 6497-1 (20.1 and 14.2 mg, a 2022 thesis) at 2.9, with the turning masses that thesis gives (0.77 and 0.51 mg cm2, ours 0.40 and 0.47) at 3. The recording is quiet from 6.2 to 9.3 ms, where the model strikes a second time at 7.7 and 6.9 ms.
*Set to this source or its kin?* No. The first noise and the landing agree because the swing was matched through them; the noise between is free. [watchrepairtalk.com topic 34934, scope screen, watch W02, 2.12.2025](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Last noise after the landing.** *As above, from the first noise. Error: reading the picture.*
The model's last blow is the wheel bouncing on the stone. We do not know whether the late noise in the recording is a blow or the case ringing.
*Set to this source or its kin?* No. [watchrepairtalk.com topic 34934, scope screen, watch W02, 2.12.2025](https://www.watchrepairtalk.com/topic/34934-amplitude-delta-differences-between-wristwatches-and-pocket-watches/)

**Middle noise on Witschi's screen.** *Share of the time from first noise to landing, at 297 degrees. Error: reading the picture.*
Another calibre, 28800 beats and 52 degrees of lift. It still points the same way as W02, whose share is 0.39: real middle noises come later than ours.
*Set to this source or its kin?* No. [Witschi training course 71.1010D35e, October 2010, p11](https://www.welwynwatches.co.uk/uploads/9/1/4/3/9143536/witschi_training_course.pdf)

## ETA's own limits

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| ETA's limit on the swing, wound | 303.2 or 332.8 | at most 320 | deg | open | **not a fair test** (would be a hit) |
| ETA's limit on the swing, 24 h | 230.6 or 250.9 | at least 180 | deg | open | **hit** |
| ETA's limit between positions | 10.1 | at most 30 | s/day | open | **hit** |
| ETA's limit on rate change, 24 h | 2.3 | at most 20 | s/day | open | **hit** |
| ETA's limits on the rate | -3 | 0 to 24 | s/day | none given | **not a fair test** (would be a miss by 3) |
| Running time, ETA's least | 51.8 | at least 46 | h | open | **not a fair test** (would be a hit) |
| Running time of four watches | 51.8 | 47.9 to 53.3 ±0.5 | h | 13 % | **not a fair test** (would be a hit) |
| Torque after 24 h, from full wind | 16.06 | at least 15.4 | N mm | open | **not a fair test** (would be a hit) |
| Torque after 24 h, from half a turn down | 15.33 | at least 15.4 | N mm | open | **not a fair test** (would be a miss by 0.07) |
| Mainspring torque, 1981 sheet | 19.65 | 20.59 ±0.49 | N mm | 5 % | **not a fair test** (would be a miss by 0.94) |

**ETA's limit on the swing, wound.** *Dial up, 1 h after winding, the hardest of ETA's 1 to 3.*
With the machine's reading at 303 the limit is kept, with the true swing of 333 it is broken, so it all hangs on what ETA means by 44 degrees.
*Set to this source or its kin?* In part: the torque comes from the same sheet, and it was looked up again when an early run seemed to break this limit, its true swing having been compared by mistake. With the older torque, 21.08, today's engine gives 312 and passes too. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**ETA's limit on the swing, 24 h.** *6 up, 24 h.*
A wide limit: passing it proves little.
*Set to this source or its kin?* In part, through the torque. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**ETA's limit between positions.** *Fully wound, all six positions, worst place for the poise error.*
The tighter of ETA's two grades; the plain one allows 40. Kept with either play at the pins, 0.030 or 0.011 mm.
*Set to this source or its kin?* No. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**ETA's limit on rate change, 24 h.** *Dial up, wound less 24 h, either sign.*
The tighter grade; the plain one allows 30. The size passes, the direction is the miss reported above.
*Set to this source or its kin?* No. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**ETA's limits on the rate.** *Dial up, fully wound.*
Set by construction.
*Set to this source or its kin?* Yes: the hairspring is cut to keep time at 270 degrees. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**Running time, ETA's least.** *Dial up, until the swing falls under 65 degrees.*
At 46 h the model still swings 187 degrees by the machine.
*Set to this source or its kin?* Yes: the mainspring's size was looked up again because the first one failed this test and the one on torque below. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**Running time of four watches.** *As above. Error: ours.*
Sold as Swiss, on a page about copies, and one was still running when its owner wrote.
*Set to this source or its kin?* Nothing was set to these four, but see the line above. [forum.replica-watch.info 12097, four owners, 2007](https://forum.replica-watch.info/threads/12097)

**Torque after 24 h, from full wind.** *At the barrel, 24 h after the last turn of the crown.*
The size now used, 0.165 x 540 mm, is on the 1981 Unitas sheet and at a parts dealer, so it is not a fit. But we went looking because this test failed.
*Set to this source or its kin?* Yes: the curve is fitted to ETA's 19.13 on the same page, and the spring's size was looked up again because 0.175 x 440 mm gave 14.38 here. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**Torque after 24 h, from half a turn down.** *At the barrel, 24 h after the point where ETA reads its first torque.*
ETA gives a most half a turn down, 19.13, and a least after 24 h, and does not say from where the 24 h count. We set our spring to the most, so from there the least should be easy, and it is not.
*Set to this source or its kin?* Yes, as above. [ETA IH 6497-1 version 10, 25.01.2012, p3 and p4](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

**Mainspring torque, 1981 sheet.** *At the barrel, ours at full wind; the sheet does not say how far it was wound. Error: the sheet says "about"; half of its last round hundred.*
Three factory papers print three torques for one spring: about 2100 p mm in 1981 (20.59 N mm), 2150 in 2010 (21.08) and 1950 in 2012 (19.13, called a correction). Ours goes through the last and reaches 19.65 at full wind, 5 percent under 1981. With the 2010 figure our swing would be 312 by the machine where it is now 303.
*Set to this source or its kin?* No, but our curve is set to another print of the same thing, 19.13 half a turn down (ETA, 2012). [FHF/Unitas data sheet 6497 6498, 1981, sheet UT 6.1, page 1](http://www.clubderelojeria.com/comunicaciones/F/FHF/FHF%206497,%206498.pdf)

## Sizes

| Test | Model | Measured | Unit | Door | Verdict |
|---|---|---|---|---|---|
| Thickness of the hairspring | 44.3 to 47.2 | 44 ±2 | um | 16 % | **not a fair test** (would be a hit) |
| Lift angle from ETA's drawn stones | 42.2 to 45.1 | 44 ±0.5 | deg | 9 % | **not a fair test** (would be a hit) |

**Thickness of the hairspring.** *As the solver cuts it to beat 18000 with a balance of 63 mg cm2, for a stiffness of the alloy from 165 to 200 GPa. Error: reading the drawing.*
Until now we counted this as a hit, at our assumed 190 GPa, which gives 45. The stiffness of Nivarox 2 is not on file; a sister alloy, Ni-Span-C 902, is printed at [165 to 200 GPa](https://www.specialmetals.com/documents/technical-bulletins/ni-span-c-alloy-902.pdf) (p6), and the soft end would miss. Turned round, it measures the alloy: ETA's 44 um asks for 204 GPa, with 14 percent either way for 2 um.
*Set to this source or its kin?* In part: the spring's height and length come from the same drawing, the thickness does not. [ETA CT 6497-1, 08.02.2016, p1, p6 and p16, vector drawing](https://portal.eta.ch/en/technicaldocuments/index/pdf/id/1792/)

**Lift angle from ETA's drawn stones.** *Stones, fork and staff as drawn, for a lock of 1 to 2 degrees. Error: ETA prints a whole number.*
Until now we counted this as a hit, at a textbook lock of 1.5, which gives 43.7. Nobody has measured the lock, and at 1.5 the drawn stones share it badly, 0.59 degrees on the entry stone and 2.41 on the exit. The sheet also shows both stones the wrong way round for this wheel; they were turned and pushed out by 0.16 and 0.05 mm before measuring.
*Set to this source or its kin?* No, but both papers are ETA's. The engine's own 44.0 is no test: its impulse jewel is placed to give 44. [ETA IH 6497-1, 2012, p2; stones from ETA CT 6497-1, 2016, p6](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf)

## The forum topics by name

The forum turns some plain requests away; the topics can be found by their titles. All read on 24 December 2026.

* 34934, "Amplitude delta differences between wristwatches and pocket watches", watchrepairtalk.com, readings of January 2024, posts of December 2025
* 5200, "Proper amplitude for Unitas 6497", watchrepairtalk.com, posts of September 2016: <https://www.watchrepairtalk.com/topic/5200-proper-amplitude-for-unitas-6497/>
* 30705, "Bring down amplitude on Unitas 6498", watchrepairtalk.com, posts of September 2024: <https://www.watchrepairtalk.com/topic/30705-bring-down-amplitude-on-unitas-6498/>
