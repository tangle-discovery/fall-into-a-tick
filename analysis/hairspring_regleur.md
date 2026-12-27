# Why do real watches not show our gap between lying and standing?

Our watch runs 8 to 16 seconds a day faster lying than standing. Two real 6497s (W01 and W02 in `validation/outside/bench_readings.csv`) show +0.5 and -3.3
fully wound, W01 +1.6 after a day. Standing, our swing is about 45 degrees lower, and our watch loses at low swing. Which term does that, and can the place where the
spring leaves the collet take it back, as a régleur would?

## Prediction

Written by the spring physicist at 2026-12-24 03:22 UTC, before any run made for this question. **What I had already seen:** edge run C (rate against swing, hanging,
with and without pins, and the escapement's own share), and the rate against swing of the spring alone with 0.015 mm at the pins. The bench numbers above were also known to me.
The sum below is by hand: the pins by the school rule with a dead band, the pinning point by the first order side push of a flat spring held at both ends.
Swings used: 312 lying and 267 standing fully wound, 286 and 240 after 24 h.

1. **What makes ours slow at low swing.** Lying watch, 150 degrees against 312, seconds a day: index pins with 0.030 mm of play **-63**, escapement **-14**, the
   spring pushing on its pivots **-6**, oil and air **under 0.2**. The pins are the largest term at every swing. Their share goes nearly as the play: -42 at 0.020, -21 at 0.010, 0 closed.
2. **Lying minus standing as the watch is now, about +11.6:** pins +9.9, escapement +2.9, spring -1.3 (its side push, at 13.3 turns).
3. **Turning the pinning point** changes the gap by a cosine of **5.2 s/day** either way fully wound and 7.5 after 24 h. Best is a whole number of coils
   from the collet to the *pins*, worst is half a coil more.
4. **With the play we have, 0.030 mm, no pinning point brings it to between -3 and +2.** The best one gives about +10. At 0.020 about +6.5, at 0.010 about +3: still no.
5. **With the pins closed, yes:** 2 or 3 of the 8 steps do it, those within about 55 degrees of whole coils to the pins, the best near 0. The same place gives about -1 after 24 h, so it costs little.
6. So the answer I expect is: not the pinning point alone, the pins first. Weakest: the constant part of the spring's own share, which I took from a run, not from the sum.

It counts as a no for the page if 0.030 mm and any pinning point stay above +2, and as a full no if closed pins and any pinning point do.

## Second prediction: the third tool, a bend that makes the wire lean on one pin

Written 2026-12-24 03:27 UTC, **after** seeing steps 1 and 2 (at 0.030 mm of play the best pinning point leaves +9.0), before any run with a leaning wire. By hand: a dead band
that sits at rest costs less and less as the swing grows. Pushed out to an angle near the working swing it costs more as the swing grows, so it works the other way round.
The wire crosses 15 um at the pins in about 9 degrees of turn.

7. A lean within the play (up to 15 um) or a little past it (50 um) changes lying minus standing by **less than 2 s/day**.
8. To take back 10 s/day at 0.030 mm the free wire must want to stand **0.2 to 0.4 mm** beyond the pin. That is a bend anyone can see, so I expect it is not what régleurs did on purpose.

## What came out

Run 2026-12-24 after both predictions were committed (f3f86f2, 6fcb3da). `node analysis/hairspring_regleur.mjs`, under three minutes on a crowded machine, writes `build/hairspring_regleur.json`. All computed;
the only measured numbers here are the ones named as such. Swings in the running watch: 296.9 lying and 255.5 standing fully wound, 272.3 and 230.8 after 24 h.

**The answer.** With 0.030 mm of play at the index pins no pinning point brings lying minus standing to between -3 and +2; the best one leaves +8.7. With the pins closed three of the eight pinning points do it,
and with 0.010 mm one, at whole coils counted to the pins or a little short of them. After 24 h the same places give -1.7 to +2.4, so it costs little.

Lying minus standing, s/day, fully wound (after 24 h in brackets). The wire is retimed at every pinning point. Star: between -3 and +2 fully wound. Struck out:
two outer coils meet before the swing is reached, and their push is not in the number.

| coils, collet to stud | degrees past whole coils at the pins | closed | 0.010 mm | 0.020 mm | 0.030 mm |
|---|---|---|---|---|---|
| 12.800 | -131 | ~~+6.5 (+8.2)~~ | ~~+9.9 (+12.2)~~ | ~~+13.3 (+16.3)~~ | ~~+16.6 (+20.3)~~ |
| 12.925 | -86 | ~~+1.6 (+2.4)~~ | ~~+5.0 (+6.4)~~ | ~~+8.4 (+10.5)~~ | ~~+11.8 (+14.6)~~ |
| 13.050 | -41 | -1.7 (-1.7)* | +1.8 (+2.4)* | +5.2 (+6.6) | +8.7 (+10.7) |
| 13.175 | +4 | -1.4 (-1.7)* | +2.1 (+2.5) | +5.6 (+6.8) | +9.1 (+11.0) |
| **13.300, as ETA draws it** | +49 | +2.0 (+2.2)* | +5.5 (+6.5) | +9.0 (+10.8) | **+12.5 (+15.1)** |
| 13.425 | +94 | +6.4 (+7.7) | +9.9 (+11.9) | +13.4 (+16.1) | +16.9 (+20.4) |
| 13.550 | +139 | +9.4 (+11.4) | +12.8 (+15.5) | +16.3 (+19.7) | +19.7 (+23.8) |
| 13.675 | -176 | +9.3 (+11.3) | +12.6 (+15.4) | +16.0 (+19.5) | +19.4 (+23.5) |

Measured, other people's watches: W01 +0.5 fully wound and +1.6 after 24 h, W02 -3.3 with its wind not said.

**Which play do the two real watches point to? An inference, not a test passed.** Play of about 0.010 mm or less. At 0.020 and 0.030 nothing in the table reaches them. It rests on two watches whose pins and pinning nobody
measured, and a wire that leans on one pin would look the same. The adjusters' books point the same way without any watch of ours: Kleinlein (1920, p. 72) opened the pins until the mean rate lost
24 s/day, which is 0.011 mm in this model, and his outer limit of 48 is 0.022. Our 0.030 costs 67 and comes from a repairer's rule.

**Where it comes from.** Lying watch, s/day against its own rate at 312 degrees:

| swing | 150 | 180 | 210 | 240 | 270 | 300 | 330 |
|---|---|---|---|---|---|---|---|
| spring's side push, pins closed | +7.9 | +7.4 | +5.9 | +3.7 | +1.6 | +0.2 | 0.0 |
| play 0.010 mm | -22.1 | -15.1 | -10.0 | -6.2 | -3.2 | -0.8 | +1.1 |
| play 0.020 mm | -44.4 | -30.3 | -20.1 | -12.4 | -6.4 | -1.6 | +2.2 |
| play 0.030 mm | -66.6 | -45.4 | -30.1 | -18.6 | -9.6 | -2.4 | +3.3 |
| escapement | -8.4 | -5.6 | -3.7 | -2.2 | -1.2 | -0.3 | +0.4 |
| oil and air | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

The brake itself costs a steady 0.1 s/day, the same at every swing to 0.03. The spring without any pins gives -5.8 at 150.

**Does it turn the sign of the first day (faults.md, F03)?** Yes, the sign; not the size. The real W01 gains 7.7 lying and 6.5 standing (measured). At 13.3 coils and 0.030 mm ours loses 5.4 and 8.0. With closed pins and 13.05 or 13.175
coils it **gains 2.3 to 2.5 lying and 2.5 to 2.6 standing**, a third of the real gain. Most of the rest is the swing: W01 drops 47 degrees in a day, ours 25. Sent through W01's own swings the same spring gives +3.8 and +5.8.
W01's owner doubts its first reading, and we do not know how it is pinned.

**The third tool, a wire that leans on a pin.** At 0.030 mm and 13.3 coils, change of lying minus standing: -1.1 and -0.6 at 0.05 mm of lean (in and out), -4.2 and -3.2 at 0.10, -11.0 and -9.0 at 0.15, -34 and -29 at 0.20.
So about 0.15 mm does the whole job, but on a knife edge: 0.05 mm more overshoots by twenty.

**Against the predictions**

1. *Pins -63 at 150 degrees, in proportion to the play.* **Hit**, -66.6. *Escapement -14.* **Miss**, -8.4: I read it off the hanging watch, which needs more torque for the same swing. *Side push -6.* True without pins (-5.8);
   with the outer end held at the pins, as in the watch, it is +7.9. **Miss, wrong sign.** *Oil and air under 0.2.* **Hit.**
2. *+11.6 as the watch is.* **Hit**, +12.5: pins +10.5 for 9.9, escapement +4.2 for 2.9, side push -2.2 for -1.3.
3. *A cosine of 5.2 wound and 7.5 after 24 h, best at whole coils to the pins.* **Hit** wound (5.5), 6.6 after 24 h, best about 20 degrees short of whole coils.
4. *0.030 mm: no pinning point, best about +10.* **Hit**, +8.7. *0.020 about +6.5.* +5.2. *0.010 about +3, still no.* **Miss**, +1.8 just gets in.
5. *Closed: 2 or 3 of 8.* **Miss, on the safe side**: 4, one of them on the edge at +2.0. Best -1.4 where I said near 0.
6. *The pins first, then the pinning point.* **Hit**, and not new, see below.
7. *A lean of up to 0.05 mm changes it by less than 2.* **Hit**, 1.1.
8. *0.2 to 0.4 mm of lean to take back 10, so not what régleurs did.* **Miss twice.** 0.15 is enough, and the books describe leaning the wire on one pin on purpose.

**Corrected at 04:05 UTC, after the first version of this page.** The rows for 12.800 and 12.925 coils are struck out: there the outer coils meet at a swing of 277 to 293 degrees, short of the 297 the watch reaches lying. The solver had
said so, but for a wrong reason and in wrong places, so I had not trusted it; its search for the neighbouring coil is now right (within 6 um of a brute force check at rest and up to 200 degrees). That takes one star away. Point 5 would now read 3 of 8,
a hit. I leave it scored as a miss, because the prediction did not foresee coils that touch.

**The watch as it is now.** Because of this page movement.yaml has 0.011 mm at the pins (Kleinlein's 24 s/day) in place of 0.030. In the running watch, pinned as ETA draws it, that gives lying minus standing **+5.8** fully wound and +6.9 after 24 h, and a first
day of -1.7 lying and -2.8 standing. **It is still outside what the two real watches show, and the first day still has the wrong sign.** The value was changed after we had seen their readings, so this figure is not a fair test. The
fair test stays on record as the miss it was: +12.5 at 0.030.

**Checks**

| Check | Got |
|---|---|
| The running watch with the changed spring in it, not the sum of parts | closed, 13.175: -1.4 for -1.4. 0.010, 13.05: +1.8 for +1.8. 0.030, 13.05: +8.6 for +8.7 |
| Retimed by the wire's length instead of its thickness | 0.5 s/day apart (outer coil 3.822 mm instead of 3.73) |
| Pins closed, 200 to 400 elements | 0.13 s/day at 150 degrees |
| **Outside: Kleinlein 1920, p. 72 to 75.** Lying minus standing gained per second of mean rate lost when the pins are opened | his two watches 0.33 and 0.27, ours **0.16. Miss, by half.** If the loss goes as one over the swing, 0.30 needs a quarter of the swing lost when hung; ours loses a seventh. He gives no swings for these two watches, but as a general rule 270 lying (p. 60) and a sixth less hanging (p. 84), which makes 0.17 to 0.20. So a miss, a smaller one. He gives the mean loss only as "one" and "two seconds per hour": rounding could explain the first watch, not the second |

A mistake caught on the way: the first sweep did not retime the wire, though the script said it did. The table above is from after the repair, on an engine that had also got its new balance rim in between; the two sweeps differ by 1.2 s/day at most.
The script holds the play at 0.030 where the question was asked at 0.030, whatever movement.yaml says.

**Who knew.** That play at the pins makes a watch lose when hung, and that the pins come first, is in J. and H. Grossmann, Horlogerie théorique II, 1912, p. 131 to 145, with leaning the wire on one pin on p. 141 to 144. Whole
coils against slow small swings goes back to Louis Berthoud's rule, printed by Caspari (Congrès international de chronométrie, Paris 1900, p. 248), for cylindrical springs. Haag solved the pins with sliding and friction in 1930
(C. R. Acad. Sci. 190, p. 576); we have not seen it, and friction at the pins is left out here. What is ours is the numbers for this watch. All pages here were read by the old hand.

**Weakest.** The play itself. Nobody has measured it on a 6497-1.

## The registered prediction

Written down before this run: *"The escapement geometry and amplitude can be matched. Friction by position decides whether the rate can."*

**What came out: the first half holds, though the geometry has had no fair test. The second half names the wrong part.** The geometry agrees with ETA's papers: stones, fork and staff as drawn lift the balance 42 to 45 degrees where ETA prints 44, but nobody has measured the
lock that decides it, so we do not count it as passed. The swing agrees with other people's watches, and nothing was set to them: 296 degrees lying (271 on a timing machine, if ETA's 44 means what we think; eight watches show 271 to 316), 255 standing (235; seven show 207 to 290),
41 lost on the way (36; they show 15 to 67). Those ranges are wide. The rate by position did not agree. Our watch ran 12.5 seconds a day faster lying than standing; two real 6497s show +0.5 and -3.3. Over its first day the real one gains
and ours loses. Friction is not what decides it. Standing, the pivots rub on their sides and eat about five times as much as lying on their ends, and that takes the 41 degrees. But friction itself moves the rate by a tenth of a second
a day. What turns lost swing into lost time is the hairspring between the two index pins: while the wire is free between them the spring is a little longer and the watch a little slower, and the smaller the swing, the larger that share of
it. Of our 12.5 seconds the pins made 10.5. With the pins nearly closed, as a careful adjuster set them in 1920, 5.8 are left, and part of that is where the wire leaves the collet.

**To take home: friction decides how far the swing falls; the index pins decide what the fall costs. If a watch loses when it hangs, look at the pins before the pivots.** The Grossmanns wrote the same in 1912. We measured no watch ourselves.
