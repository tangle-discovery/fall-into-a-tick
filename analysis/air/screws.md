# What 18 screw heads cost the balance

The drawn balance carries 18 gold screws round its rim (`crew/parts/balance.py`), our own finish. The engine and `analysis/air` have a smooth rim, 7.0 mm outside.
This page asks what the heads take from the swing and the rate. Nothing in the running watch uses it: **the running watch is computed without the screws.**

## By hand, and what I expect. Written 2026-12-24 06:01 UTC, before any run (18166e3)

**The heads** (`crew/parts/balance.py`, `build/crew/balance.json`): 0.56 mm across, standing 0.44 mm proud of a rim of 6.50 mm (12 timing screws, to 6.93) or 0.51 mm (6 mean time
screws, to 7.00). Middle at 6.72 mm. Round the circle that is one head every 2.35 mm: **spacing over diameter 4.2**.

**The air they meet.** At 329 degrees of swing the rim's fastest is 90 rad/s, so 0.61 m/s at the heads and a Reynolds number of 23, under 10 for a third of the time. One swing carries a
head 77 mm, 140 diameters, and the air round it settles in 0.02 s against 0.1 s for a quarter swing. So a steady drag figure may be used at each moment.

**The drag figure.** A long round bar across a stream, measured by Tritton: 2.926 at Reynolds number 10, 2.103 at 20, 1.605 at 40. Read in Table I, p. 19, of
[arXiv 2007.07347](https://arxiv.org/pdf/2007.07347), beside four computed sets within 9 percent. Short bars with one free end: no table found that I could open.

| each head alone in still air | |
|---|---|
| push at 0.61 m/s | 1/2 x 1.2 x 0.61^2 x 0.56 mm x 0.445 mm x 2.0 = 1.1e-7 N |
| 18 of them at 6.72 mm | 1.3e-8 N m at 90 rad/s |
| over a swing, as one drag | **1.4e-10 N m s**, half as much again as all the air on the smooth balance (2.7e-10) |

**They are not alone.** Four diameters behind another bar, and 0.4 mm over a rim that drags a layer of air 1.4 mm thick with it, a head meets air that already moves with it. I put the
speed between head and air at 0.45 of the full speed, which leaves 0.3 of the drag, and the heads in turn carry air that spares the rim behind them.

So I expect the heads to add **0.35e-10 N m s, between 0.15 and 0.7**: a swing smaller by **15 degrees lying (6 to 30) and 11 hanging (4 to 20)**, and a rate lower by about 1 s/day
lying and 2 hanging. The rim under the heads is drawn 0.5 mm smaller than the engine's, which gives back about 0.5e-10. So the balance as drawn should come out close to the smooth one.

## What came out

Run 2026-12-24 06:02 to 06:08 UTC: `screws.py` (air) and `screws.mjs` (engine), numbers in `screws.json`. The air is solved with the second code's solver over the bridges, 45 of 72 directions, each head a bar that pushes
the air it meets, with a drag number within 4 percent of Tritton's. The engine is not changed: it is handed a larger drag. Half a turn down, true swing; hanging is the mean of four positions.

| | added drag, N m s | lying | hanging |
|---|---|---|---|
| smooth rim, as the watch runs | | 329.5 deg, -3.0 s/day | 278.6 deg, -9.4 s/day |
| **with 18 heads** | **0.09e-10** | **-4.0 deg, -0.5 s/day** | **-2.9 deg, -0.4 s/day** |
| least: drag number x 0.6 | 0.06e-10 | -2.7, -0.3 | -1.9, -0.3 |
| most: the gaps between the heads filled solid | 0.49e-10 | -19.5, -2.4 | -14.1, -2.0 |
| cannot be: each head alone in still air | 1.35e-10 | -47, -5.7 | -34, -5.4 |

**So: about 4 degrees and half a second a day, at most 19 degrees and two and a half seconds.** I had expected 15 degrees and was too high: below my own range. The heads shelter
better than I thought. They sit inside the layer the rim drags along and feel an eighth of what they would alone, and they take 0.07e-10 off the rim behind them.
In a real watch the shift of the mean rate is set right at the index; only the change between lying and hanging, 0.1 s/day, would stay.

**The balance as drawn is not the smooth one plus screws.** Its rim is 0.5 mm smaller, which saves 0.6e-10. With its heads it loses 0.48e-10 *less* than the engine's smooth
rim. Handed that, the engine swings **342 degrees lying and knocks** (rebanking, past about 340), and 295 hanging. With the gaps filled solid it would be back at about 329. So the drawn balance swings
between 329 and 342 lying, not less than the watch on the page. Its inertia is the same 63 mg cm2.

**Weakest.** The push of the heads is spread evenly round the circle, so the thin wake between one head and the next is not in it. That makes the shelter too good, and is why the range reaches up to the solid
ring. No table was found for bars this short with one free end. One half plane stands for the whole circle. Nothing here was measured.
