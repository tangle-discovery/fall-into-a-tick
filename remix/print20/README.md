# The escapement at twenty times life size

A Swiss lever escapement to print, hang on a wall and drive with a weight: escape wheel 126 mm across, balance 280 mm, one beat a second.
It comes from the same `movement.yaml` and the same geometry code as the watch, with `variants/print-20x.yaml` on top.

**Nobody has printed it.** Every number below comes from a calculation, from our engine or from a paper. A list of every number with its source (`numbers.md`) was planned and is **not written**; `print20.yaml` says for each input whether it is published, computed or assumed.

![The machine as it hangs, and the same with balance, spring and bridges taken off](assembly.png)

The picture was drawn just before the last corrections: the three screws between roller and hub have since moved round by 60 degrees, and spacers, guard finger and pillar bolts changed a little.

## What the engine says

| | |
|---|---|
| Swing with 2.5 kg on the 10 mm drum | 151 degrees each way, 3635 beats an hour |
| Weight falls | 127 mm a minute, so the 1.4 m of cord on the drum lasts 11 minutes |
| Printed 0.2 mm wrong everywhere, in the 13 worst ways | still locks and swings, 145 to 162 degrees |
| The same 13 with friction 0.35, spring loss 0.03 and bearing drag 0.5 N mm | still swings, 79 to 101 degrees |
| Least weight that keeps it going | 0.1 kg swings 28 degrees, 0.05 kg stops. See the outside test before you trust that |

The outside test **failed**. We put a printed lever clock that really ran, Jacques Favre's, into the same engine. Its shape is measured on his 3D page, its beat and
weight are from his video, and friction, train losses, bolts and bankings are our guesses. We wrote three pass lines first (they are in `outside.mjs`):

* A, it keeps going in the middle of our guesses: **no**, it stops. In the first run too, where we had taken the plastic as solid and the train as too heavy.
* B, its swing there is 120 to 300 degrees: **no**. With a train that passes on 80 % instead of 65 % it runs, at 64 degrees. With twice the weight it swings 152.
* C, with less draw it does worse: **cannot be judged**, because it stops anyway at friction 0.25. At friction 0.15 less draw gave more swing, 83 against 71, the opposite of what he found.

Of 40 machines drawn at random from our guesses 12 kept going. So either the engine is too gloomy about a printed clock, or a guess about his is wrong. We do not know which, and every swing on this page carries that doubt.

## What does not scale

Angles stay the same at any size. These do not:

* **The beat.** Weight against inertia is the same as in the watch at 18000 / sqrt(20) = 4025 beats an hour. We took the nearest round number, one beat a second.
* **Room for error.** A printer is wrong by about 0.2 mm. In the watch that is 0.01 mm. The watch's lock (1.5 degrees) and run to the banking (0.5) disappear completely
  in the worst case, so lock is 2.7 here, run 1.8, and the lever turns 15.3 degrees in all.
* **Friction.** Oiled ruby on steel rubs at about 0.12, dry plastic at 0.25 to 0.35. The stones must pull the lever home against that, so the locking faces lean 22 and 19 degrees
  where the watch has 12.5 and 13.6. That is caution, not a proven need: an earlier shape of this escapement died in its worst prints with the watch's draw, but the present one, run with that draw at friction 0.25,
  kept going in all 13 worst prints and swung a little wider. At friction 0.35 this was not run. Favre settled on 15 to 20 degrees by trial.
* **The impulse pin** is half round. The watch's D shape leaves no room between a guard finger that must not rub and a horn that must not be hit.
* **The hairspring.** Thirteen turns of plastic would touch each other. This one has 4.5 turns, 2.94 mm thick, and we take its loss factor as 0.02 against an assumed 0.001 for steel.
* **The balance** gets its inertia from steel bolts in the rim, because plastic alone is too light.

## What to buy

| | |
|---|---|
| PLA, 0.7 kg. PETG, 20 g, for the two stones and the click | |
| Steel rod 3 mm, ground: 54, 30 and 70 mm long | escape wheel, lever, balance |
| 6 ball bearings 623 ZZ, 3 x 10 x 4 mm | wash the grease out of the two for the balance, one drop of thin oil |
| 12 bolts M6 x 16 and nuts, and 15 more for setting the beat | about 8.2 g a pair. Weigh yours |
| 2 bolts M5 x 80, 2 nuts | pillars |
| 1 bolt M4 x 20, nut, washer | hairspring stud |
| M3 countersunk: 3 of 25 mm, 5 of 20 mm, 3 of 12 mm, 8 of 10 mm. 2 M3 x 8 button head. 1 M3 x 12 pan head. 6 M3 nuts | see the order of assembly |
| 4 wall screws of 4 mm | into something solid |
| Braided cord 0.8 mm, 2 m. A weight of 2.5 kg | |
| Hot glue, superglue | hot glue holds the stones as shellac does in the watch: warm it and they move |

## What to print

Nozzle 0.4 mm, layers 0.2 mm, no support anywhere. Every part fits a bed of 256 x 256 mm. The files in `stl/` and `3mf/` already lie the right way up.
Turn on "elephant's foot compensation" (0.1 to 0.2 mm): a fat first layer on a stone or a tooth is a wrong stone.

| Part | Pieces | Plastic | Size, mm | How it lies |
|---|---|---|---|---|
| frame_plate | 1 | PLA | 188 x 214.4 x 22 | back on the bed |
| escape_wheel | 1 | PLA | 124.7 x 125.3 x 6 | back on the bed, tooth corners sharp, no elephant's foot |
| click | 1 | PETG | 21 x 32.3 x 4 | back on the bed |
| ratchet_cup | 1 | PLA | 42 x 42 x 7 | web on the bed, teeth up |
| drum | 1 | PLA | 36 x 36 x 20 | flange on the bed |
| lever | 1 | PLA | 97.7 x 105 x 8 | front face on the bed, notch and slots sharp |
| stone_entry | 1 | PETG | 9.7 x 25.2 x 10 | flat, so the tooth slides along the print lines and never across them |
| stone_exit | 1 | PETG | 22.5 x 22.6 x 10 | flat, so the tooth slides along the print lines and never across them |
| guard_finger | 1 | PLA | 9 x 74.2 x 3.6 | flat, sunk slots up |
| roller | 1 | PLA | 68.7 x 68.7 x 14 | table on the bed, pin and hub standing up |
| safety_roller | 1 | PLA | 28.1 x 26.3 x 4 | flat, screw heads up |
| balance_hub | 1 | PLA | 64 x 64 x 10 | wide face on the bed |
| balance_third | 3 | PLA | 139.9 x 209.8 x 12 | front face on the bed, nut pockets up |
| balance_splice | 3 | PLA | 86.5 x 24 x 4 | flat |
| spring_washer | 1 | PLA | 46 x 46 x 2 | flat |
| hairspring | 1 | PLA | 174.5 x 182.9 x 14.8 | flat, seam at the stud, no brim between the coils |
| pallet_bridge | 1 | PLA | 152 x 30 x 25 | front on the bed, legs up |
| escape_bridge | 1 | PLA | 180 x 20 x 8 | front on the bed |
| pillar_long | 2 | PLA | 18 x 18 x 42 | standing |
| pillar_short | 2 | PLA | 18 x 18 x 8 | standing |
| balance_cock | 1 | PLA | 180 x 197.4 x 8 | front on the bed |
| spacer_escape_back | 1 | PLA | 4.9 x 4.9 x 5.7 | standing, brim |
| spacer_escape_front | 1 | PLA | 4.9 x 4.9 x 2.2 | standing, brim |
| spacer_lever_back | 1 | PLA | 4.9 x 4.9 x 4.7 | standing, brim |
| spacer_lever_front | 1 | PLA | 4.9 x 4.9 x 4.7 | standing, brim |
| spacer_staff_front | 1 | PLA | 4.9 x 4.9 x 16.7 | standing, brim |
| spacer_staff_back | 1 | PLA | 4.9 x 4.9 x 0.7 | standing, brim |
| coupon_bearing | 1 | PLA | 70 x 16 x 8 | flat |
| coupon_spring | 1 | PLA | 180 x 14 x 12 | flat, same material, wall and settings as the hairspring |

Walls 4, filling 40 %, except:

* **hairspring and coupon_spring: seven walls 0.42 mm wide, no filling, slow (30 mm/s), seam at the stud.** The strip must be solid.
* **stones: 100 % filled.** The tooth then slides along the print lines, not across them.
* **thirds of the balance: exactly the same settings and the same spool for all three**, or the balance has a heavy side.

### Print these two first

1. **coupon_bearing**: four seats, 9.9 to 10.2 mm. The bearing should go in with a firm thumb. The parts have 10.1. If another seat fits you better, change `bearing_seat` in `print20.yaml` and run `build.py` again.
2. **coupon_spring**: a bar of the same strip as the hairspring. Clamp the block at the table's edge with the bar flat side up, so that it bends the thin way, and hang 100 g at the mark, 150 mm out.
   The drop tells you how stiff your plastic is, and that sets the beat:

| Drop from 100 g | Stiffness | Beats an hour with 0, 3, 6, 9, 12 and 15 extra bolts in the rim |
|---|---|---|
| 21.7 mm | 2.0 GPa | 2977, 2850, 2738, 2638, 2548, 2467 |
| 17.4 mm | 2.5 GPa | 3327, 3185, 3060, 2948, 2848, 2757 |
| 14.5 mm | 3.0 GPa, what we assume | 3643, 3488, 3351, 3229, 3119, 3020 |
| 12.4 mm | 3.5 GPa | 3935, 3767, 3619, 3487, 3368, 3261 |
| 10.9 mm | 4.0 GPa | 4206, 4026, 3868, 3727, 3600, 3486 |

It does not have to beat exactly 3600. It is not a clock: 0.1 mm more or less on the strip's 2.94 mm changes the beat by about 5 %.

## Order of assembly

Work on a table, frame on its back.

1. **Frame.** Push three bearings into the pockets in the plate. Put the two M5 bolts in from behind.
2. **Escape wheel.** Screw the click to the front of the wheel with three M3 x 10 and nuts in the back of the wheel. Its two springy arms must point *against* the hands of a clock, as the picture shows.
   Glue the wheel to the 54 mm rod with one drop of superglue, its back 12 mm from the rod's end, and turn it: the teeth must run true within 0.3 mm. This is worth ten minutes.
   Screw the ratchet cup to the drum (three M3 x 12). Knot the cord through the hole in the drum. Slide the drum on the rod, over the click. It must turn freely one way and carry the wheel along the other way: with the hands of a clock, seen from the front.
3. **Lever.** Slide the stones into their slots until the back of each stone touches the end of the slot. Red in the picture. Fix them with a dab of hot glue on the front.
   Screw the guard finger to the back with two M3 x 8, not tight. Glue the lever to the 30 mm rod.
4. Put the short spacer rings on the rods, back and front. Wheel into its bearing, lever into its bearing, **pallet bridge** over the lever, two M3 x 20 from behind.
   The wheel's arms let you reach the two keyholes later.
5. **Check the escapement before the balance goes on.** Hold the frame upright, pull gently on the cord, push the fork from side to side with a finger. Each time one tooth must drop, the next must stop on the
   *side* of the other stone, about 1.7 mm up from its corner, and the lever must then run on by itself to its post. If it does not run on by itself, stop: see the table below.
6. **Balance.** Screw the roller to the hub (three M3 x 10), the safety roller to the back of the roller (two M3 x 10, it fits one way only). Lay the three thirds on the hub, hub side down, with M3 x 20 and nuts.
   Join them with the three splice plates and twelve M6 bolts, nuts in the pockets. Push the 70 mm rod through, one M3 x 12 sideways into the hub to hold it.
7. **Poise it.** Rest the rod's ends on two level knife edges. The heavy side goes down. Take it off there or add a washer under a bolt on the other side until it stays anywhere.
8. **Hairspring.** Beat disc on the hub, spring on top, three M3 x 25 through the slots, not tight yet.
9. Weight off. Hold the lever exactly upright, and the balance so that the pin points down at the fork and the hollow in the safety roller at the guard finger. Lower the rod into its bearing. In any other position the horns are in the way.
10. **Escape bridge** on the long pillars, then the short pillars, then the **cock**, with bearings in both. Nuts on. Bolt the spring's stud under the slot in the cock's right leg, M4 x 20.
11. **Guard finger.** Lever against one post: 0.8 to 1.4 mm of air between finger and safety roller. The same on the other side. Now tighten its screws.
12. On the wall: two screws in the keyholes. The weight hangs 38 mm off the wall and tips the frame outward, so drill two more 4.5 mm holes through the plate, 34 mm left and right of the lever's rod and 38 mm above it,
    before you assemble anything. The files do not have them yet. It must sit as firm as a shelf. The balance pushes back on the frame at every swing.

## Putting it in beat

With the weight off the balance comes to rest by itself. The lever must then stand exactly between the two posts. If it leans, loosen the three screws in the slots of the spring's middle, hold the spring, turn the balance
until the lever is upright, tighten. The slots give 18 degrees each way. Listen afterwards: tick and tock must be equally far apart.

Then hang the weight, turn the balance half a turn by hand and let go. In the engine a push of 45 degrees is enough and 35 is not.

To wind it, turn the front flange of the drum against the hands of a clock. The wheel has no drive meanwhile, and the balance carries on for a while.

## What goes wrong first, and how you see it

We expect trouble in this order. It is our judgement from the engine and from what two people who built such things wrote, not what we saw.

| You see | It is | Do |
|---|---|---|
| The lever stops halfway to its post, the swing dies in half a minute | the stones rub too much, or a print line crosses the locking face | rub the locking faces along the lines with fine paper, then a trace of dry PTFE. No oil on PLA |
| Now and then the wheel runs through two teeth, always at the same tooth | wheel out of round. One maker's printed wheel ran 0.7 mm out and skipped | true it on its rod, or print it again |
| A tooth lands on the slanted end of a stone, the lever is kicked back | too little lock | warm the glue, pull that stone out 0.3 mm |
| The lever touches its post before the tooth has dropped, everything stops | too much lock, or a post too thick | push the stone in 0.3 mm, or file the post |
| It ticks well, but the swing is under 90 degrees | bearings with grease in them, or a rod that binds | wash them. The balance alone, without lever, should swing for about a minute (Q about 45, computed) |
| A scraping sound once a swing | the guard finger rubs, or coils of the spring touch | step 11. The coils are clear to 240 degrees |
| The swing is large, then a hard knock and a gallop | too much weight: above about 330 degrees the pin hits the outside of the fork | less weight |
| It gets slower week by week | the plastic spring creeps. Printed PLA held under load for a week kept 56 % of its data sheet stiffness | let it rest unwound, shade |

## Where it fails when pushed

One thing made worse at a time, the rest as drawn. Swing in degrees each way, all from `out/run.json`.

| Made worse | Still runs | Fails |
|---|---|---|
| Friction of stones and pin | 0.15: 189, 0.25: 151, 0.35: 110 | 0.45 and more: misses beats, the swing wanders |
| Weight | 1.5 kg: 119, 1 kg: 97, 0.5 kg: 68, 0.1 kg: 28 | 0.05 kg stops |
| Drag of the two balance bearings | 1 N mm: 129, 2: 106, 4: 76 | 8 stops |
| Loss factor of the spring | 0.03: 129, 0.05: 103, 0.08: 84, 0.25: 51 | not found |
| Both stones too short | 1.0 mm: 165, 1.2 mm: 89 | 1.4 mm, teeth no longer lock |
| Wheel too small, on the radius | 1.0 mm: 144, 1.2 mm: 69 | 1.4 mm, teeth no longer lock |
| All 15 sizes wrong at once, against the lock | 0.3 mm: 161, 0.4 mm: 63 | 0.5 mm, no lock |
| **All 15 sizes wrong at once, against the run to the posts** | 0.2 mm: 145 | **0.25 mm stops at once** |
| Spring out of beat | 90 degrees: 156, but tick and tock 0.39 s off | not found |
| First push by hand | 45 degrees | 35 does not start |
| One knock sideways, 5 ms | 32 times gravity, at one moment of the swing only | not found |

The run to the posts is the thin place: 0.28 mm is left at the worst 0.2 mm, and none at 0.25. If your printer is worse than 0.2 mm, file the posts.
Lying flat was run only with an earlier, less lossy spring: no difference.

## A steel spring instead

Steel strip about 3.2 x 1.5 mm (electrician's fish tape is sold in that size), 3.5 m in 12.5 turns between 22 and 95 mm, has nearly the stiffness of the plastic one: 0.052 against 0.046 N m a radian. That is close to the watch's
own hairspring times twenty, 3.70 m in 13.3 turns. It does not creep and loses almost nothing, so the engine wants less weight. With the plastic spring's stiffness and a loss factor of 0.001 (assumed) it swings 167 degrees on 0.5 kg and 111 on 0.25 kg. A run at 1 kg gave 238 degrees but counted no teeth, so do not use it. The steel spiral itself was not run in the engine.
It is work: the strip must be bent into an even spiral by hand, and its coils nearly touch at 200 degrees. We did not draw a holder for it.

## Files

| | |
|---|---|
| `shape.py` | the watch's geometry times 20, and the numbers that do not scale, from `print20.yaml` |
| `build.py` | draws, weighs and checks every part, writes `stl/`, `3mf/`, `step/`. No two parts overlap in the three positions it checks. The STEP files of the escape wheel and of the whole machine (19 MB together) are left out here; it writes them again |
| `tolerance.mjs` | what 0.2 mm in 15 places does to 13 clearances |
| `run.mjs` | runs the machine in `engine/`: as drawn, `--corners`, `--push` |
| `outside.mjs` | Favre's clock in the same engine |
| `picture.py` | the picture above |

```
. ~/shop/env.sh            # python with build123d and shapely
python remix/print20/build.py && python remix/print20/shape.py
node remix/print20/run.mjs
```

## Papers and catalogues we read for the inputs

* Friction of printed PLA, 0.25 to 0.37 against a ceramic ball: https://www.mdpi.com/2073-4360/18/7/855 . On steel, at rest, about 0.30 for PLA and 0.27 for PETG, worked out from the forces in https://tribology.rs/journals/2024/2024-1/9-1546.pdf . We found no value for PETG sliding on PLA; 0.25 is assumed.
* Loss factor of PLA about 0.03 at 20 to 40 degrees C and 3 Hz: https://pmc.ncbi.nlm.nih.gov/articles/PMC11548368/ . Lower values, from 0.012, we saw only in a search excerpt.
* Creep of printed PLA: https://arxiv.org/pdf/2302.11240
* Starting drag of a 623 bearing, 0.016 N mm with thin oil and 10 to 40 times that with grease: GRW catalogue, table 4, https://irp-cdn.multiscreensite.com/4de0347a/files/uploaded/GRW-Bearings-Catalog.pdf
* Favre's clock: https://www.youtube.com/watch?v=_UerMt-mUqg (we read the transcript) and https://jacprog.github.io/swissLever/mov.xhtml

The printed tourbillon on cults3d that states a Q of 40 and an efficiency of 25 % is no measurement: its page calls them assumed losses and says that version has not been test printed.
