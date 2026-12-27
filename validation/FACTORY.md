# Two factory papers against our solids

Written by `python validation/factory_sheets.py` from build/movement.glb and movement.yaml. Do not edit by hand.

**137 printed or drawn numbers: 105 the same in ours, 11 different, 21 with nothing to hold against them.**

A is the [FHF/Unitas data sheet of 1981](http://www.clubderelojeria.com/comunicaciones/F/FHF/FHF%206497,%206498.pdf), sheet UT 6.1, read on the scan. B is [ETA IH 6497-1 version 10](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf), 25.01.2012; its page 8 prints few numbers, so the heights there were measured on the drawing, to 0.02 mm. What counts as the same is our choice: 0.03 mm for sizes, 0.006 for holes and pivots, 0.05 for outlines and floors. Heights run from the face of the plate that carries the bridges. A number that is an input of the model agrees by itself and proves nothing.

## Different

| Part | What | Printed | Ours | Ours less printed | Sheet | Note |
|---|---|---|---|---|---|---|
| stud | length | 1.80 mm | 1.08 | -0.720 | A p2 | for a movable stud holder |
| collet | height | 0.60 mm | 0.42 | -0.180 | A p2 |  |
| collet | height under the spring | 0.30 mm | 0.18 | -0.120 | A p2 |  |
| heights | tip of the seconds pivot | -3.00 mm | -2.895 | +0.105 | B p8 |  |
| hands | seconds pivot out of the plate, all fittings | 0.75 mm | 0.645 | -0.105 | A p1 |  |
| stud | diameter | 0.70 mm | 0.604 | -0.096 | A p2 | for a movable stud holder |
| escape pinion | diameter over the leaves | 0.985 mm | 0.924 | -0.061 | A p2 |  |
| mainspring | moment Mo, about 2100 p mm | 20.59 N mm | 19.65 | -0.940 | A p1 | outside number and no input: validation/REPORT.md |
| hands | seat of the seconds hand, thick end of the cone | 0.30 mm | 0.284 | -0.016 | A p1 |  |
| escape wheel | hole | 0.65 mm | 0.695 | +0.045 | A p2 |  |
| roller | distance of the jewel (distance de cheville) | 1.15 mm | 1.19 | +0.040 | A p2 | outermost point of our jewel from the staff; the sheet does not say which point it means |

## The same

| Part | What | Printed | Ours | Ours less printed | Sheet | Note |
|---|---|---|---|---|---|---|
| case | casing diameter | 36.60 mm | 36.6 | +0.000 | A p1 | for information only |
| case | overall diameter | 37.20 mm | 37.237 | +0.037 | A p1 | for information only |
| case | diameter over the bridges | 36.50 mm | 36.417 | -0.083 | A p1 | for information only |
| case | total height | 4.50 mm | 4.5 | -0.000 | A p1 |  |
| case | height over the bridges | 4.20 mm | 4.2 | -0.000 | A p1 |  |
| case | flange, height h4 | 0.50 mm | 0.5 | +0.000 | A p1 |  |
| case | flange, thickness h3 | 0.50 mm | 0.5 | +0.000 | A p1 |  |
| case | stem axis over the flange | 1.35 mm | 1.35 | -0.000 | A p1 |  |
| stem | body of the stem | 1.40 mm | 1.4 | +0.000 | A p1 |  |
| mainspring | width | 1.50 mm | 1.5 | +0.000 | A p1 | input of the model |
| mainspring | thickness | 0.165 mm | 0.165 | +0.000 | A p1 | input of the model |
| mainspring | length | 540 mm | 540 | +0.000 | A p1 | input of the model |
| hands | seat of the hour hand | 2.00 mm | 2 | +0.000 | A p1 |  |
| hands | seat of the minute hand | 1.15 mm | 1.15 | +0.000 | A p1 |  |
| hands | seat of the seconds hand, thin end of the cone | 0.27 mm | 0.273 | +0.003 | A p1 |  |
| hands | A, length of the hour wheel, fitting 1 | 1.65 mm | 1.65 | +0.000 | A p1 | fittings 2 and 3 print 2.00 and 2.15 |
| hands | B, length of the cannon pinion, fitting 1 | 2.65 mm | 2.65 | -0.000 | A p1 | fittings 2 and 3 print 3.00 and 3.15 |
| hands | E, hour wheel out of the plate, fitting 1 | 1.30 mm | 1.3 | +0.000 | A p1 | fittings 2 and 3 print 1.65 and 1.80 |
| hands | F, cannon pinion out of the plate, fitting 1 | 1.80 mm | 1.8 | +0.000 | A p1 | fittings 2 and 3 print 2.15 and 2.30 |
| barrel | inside diameter | 14.65 mm | 14.65 | +0.000 | A p2 | input of the model |
| barrel | core of the arbor | 4.30 mm | 4.3 | +0.000 | A p2 |  |
| barrel | height for the spring | 1.65 mm | 1.65 | -0.000 | A p2 |  |
| balance | diameter | 14.00 mm | 14 | +0.000 | A p2 | ETA's smooth rim is 14.00 across, and so is the plain model measured here, build/movement.glb. The whole machine in crew/ is not the same: its rim is 13.00, with timing screws out to 14.0, our finish |
| balance | hole for the staff | 1.10 mm | 1.095 | -0.005 | A p2 |  |
| balance | height of the rim | 0.68 mm | 0.68 | +0.000 | A p2 |  |
| balance | thickness of the arms | 0.30 mm | 0.3 | +0.000 | A p2 |  |
| balance | inertia | 63 mg cm2 | 63 | -0.000 | A p2 | the width of our rim is worked out from it, so it is no check |
| escapement | lift angle | 44 deg | 44 | +0.000 | A p2 | input of the model |
| escapement | wheel to pallets | 3.62 mm | 3.62 | -0.000 | A p2 |  |
| escapement | pallets to balance | 4.95 mm | 4.95 | +0.000 | A p2 |  |
| escape wheel | diameter | 6.30 mm | 6.3 | +0.000 | A p2 |  |
| roller | height | 1.00 mm | 1 | +0.000 | A p2 |  |
| roller | hole | 0.48 mm | 0.475 | -0.005 | A p2 |  |
| collet | diameter | 1.40 mm | 1.4 | +0.000 | A p2 |  |
| collet | hole | 0.68 mm | 0.676 | -0.004 | A p2 |  |
| staff | pivots | 0.11 mm | 0.11 | +0.000 | A p2 |  |
| staff | length | 3.57 mm | 3.57 | +0.000 | A p2 |  |
| staff | thin parts behind the pivots (tigerons) | 0.34 mm | 0.34 | +0.000 | A p2 | ours at the upper end; below, ours goes straight to the roller seat, 0.48 |
| escape pinion | pivots | 0.13 mm | 0.13 | +0.000 | A p2 |  |
| escape pinion | between the shoulders | 2.95 mm | 2.95 | +0.000 | A p2 |  |
| pallet arbor | pivots | 0.13 mm | 0.13 | +0.000 | A p2 |  |
| pallet arbor | between the shoulders | 1.20 mm | 1.2 | -0.000 | A p2 |  |
| jewels | balance, hole | 0.12 mm | 0.12 | -0.000 | A p2 |  |
| jewels | balance, block driven in the plate | 2.50 mm | 2.5 | +0.000 | A p2 |  |
| jewels | pallet, hole | 0.14 mm | 0.14 | -0.000 | A p2 | both jewels alike |
| jewels | pallet, outside, plate | 1.00 mm | 1 | +0.000 | A p2 |  |
| jewels | pallet, outside, bridge | 1.00 mm | 1 | +0.000 | A p2 |  |
| jewels | pallet, thick, plate | 0.25 mm | 0.25 | +0.000 | A p2 |  |
| jewels | pallet, thick, bridge | 0.25 mm | 0.25 | +0.000 | A p2 |  |
| jewels | escape, hole | 0.14 mm | 0.14 | -0.000 | A p2 | both jewels alike |
| jewels | escape, outside, bridge | 1.80 mm | 1.8 | +0.000 | A p2 |  |
| jewels | escape, thick, bridge | 0.36 mm | 0.36 | -0.000 | A p2 |  |
| jewels | escape, outside, plate | 1.00 mm | 1 | +0.000 | A p2 |  |
| jewels | escape, thick, plate | 0.25 mm | 0.25 | +0.000 | A p2 |  |
| jewels | fourth, hole, bridge | 0.26 mm | 0.26 | -0.000 | A p2 |  |
| jewels | fourth, outside, bridge | 2.00 mm | 2 | +0.000 | A p2 |  |
| jewels | fourth, thick, bridge | 0.36 mm | 0.36 | -0.000 | A p2 |  |
| jewels | fourth, hole, plate | 0.31 mm | 0.31 | -0.000 | A p2 |  |
| jewels | fourth, outside, plate | 1.20 mm | 1.2 | +0.000 | A p2 |  |
| jewels | fourth, thick, plate | 0.30 mm | 0.3 | +0.000 | A p2 |  |
| jewels | third, hole, both | 0.26 mm | 0.26 | -0.000 | A p2 |  |
| jewels | third, outside, bridge | 2.00 mm | 2 | +0.000 | A p2 |  |
| jewels | third, thick, bridge | 0.36 mm | 0.36 | -0.000 | A p2 |  |
| jewels | third, outside, plate | 1.20 mm | 1.2 | +0.000 | A p2 |  |
| jewels | third, thick, plate | 0.30 mm | 0.3 | +0.000 | A p2 |  |
| jewels | centre, hole, bridge | 0.66 mm | 0.66 | -0.000 | A p2 |  |
| jewels | centre, outside, bridge | 2.20 mm | 2.2 | +0.000 | A p2 |  |
| jewels | centre, thick, bridge | 0.45 mm | 0.45 | -0.000 | A p2 |  |
| jewels | centre, hole, plate | 1.01 mm | 1.01 | -0.000 | A p2 |  |
| jewels | centre, outside, plate | 2.00 mm | 2 | +0.000 | A p2 |  |
| jewels | centre, thick, plate | 0.45 mm | 0.45 | +0.000 | A p2 |  |
| case | total height, +0.1 and 0 | 4.50 mm | 4.5 | -0.000 | B p6 |  |
| case | plate | 2.25 mm | 2.25 | -0.000 | B p6 |  |
| case | bridges | 1.95 mm | 1.95 | -0.000 | B p6 |  |
| case | shock setting over the bridges | 0.30 mm | 0.3 | +0.000 | B p6 |  |
| case | flange | 0.50 mm | 0.5 | +0.000 | B p6 |  |
| stem | axis over the dial face, +/-0.03 | 1.85 mm | 1.85 | -0.000 | B p6 |  |
| dial | centre to small seconds | 10.25 mm | 10.249 | -0.001 | B p7 |  |
| heights | top of the lower train jewels | -1.65 mm | -1.65 | +0.000 | B p8 |  |
| heights | underside of the upper train jewels | 1.35 mm | 1.35 | +0.000 | B p8 |  |
| heights | fourth arbor, endshake as drawn | 0.05 mm | 0.05 | +0.000 | B p8 |  |
| heights | centre jewel in the plate, underside | -1.15 mm | -1.15 | -0.000 | B p8 |  |
| heights | centre jewel in the plate, top | -0.70 mm | -0.7 | +0.000 | B p8 |  |
| heights | centre jewel in the bridge, underside | 1.30 mm | 1.3 | +0.000 | B p8 |  |
| heights | centre jewel in the bridge, top | 1.75 mm | 1.75 | -0.000 | B p8 |  |
| heights | centre arbor, endshake as drawn | 0.10 mm | 0.1 | +0.000 | B p8 |  |
| heights | plate round the centre jewel, underside | -1.15 mm | -1.15 | -0.000 | B p8 |  |
| heights | plate round the centre jewel, top | -0.67 mm | -0.67 | -0.000 | B p8 |  |
| heights | floor of the plate round the fourth jewel | -1.64 mm | -1.64 | +0.000 | B p8 |  |
| heights | barrel bridge round the centre jewel, underside | 1.28 mm | 1.28 | +0.000 | B p8 |  |
| heights | train bridge round the fourth jewel, underside | 1.30 mm | 1.3 | -0.000 | B p8 |  |
| heights | centre pinion, leaves from | -0.50 mm | -0.489 | +0.011 | B p8 |  |
| heights | centre pinion, leaves to | 0.90 mm | 0.901 | +0.001 | B p8 |  |
| heights | centre wheel, from | 0.90 mm | 0.907 | +0.007 | B p8 |  |
| heights | centre wheel, to | 1.14 mm | 1.137 | -0.003 | B p8 |  |
| heights | fourth wheel, from | -0.15 mm | -0.123 | +0.027 | B p8 |  |
| heights | fourth wheel, to | 0.15 mm | 0.173 | +0.023 | B p8 |  |
| heights | fourth pinion, leaves from | -1.45 mm | -1.422 | +0.028 | B p8 |  |
| heights | fourth pinion, leaves to | -0.15 mm | -0.125 | +0.025 | B p8 |  |
| heights | cannon pinion from | -4.05 mm | -4.05 | +0.000 | B p8 |  |
| heights | cannon pinion to | -1.40 mm | -1.4 | -0.000 | B p8 |  |
| heights | cannon pinion, leaves from | -1.90 mm | -1.9 | -0.000 | B p8 |  |
| heights | hour wheel pipe from | -3.55 mm | -3.55 | -0.000 | B p8 |  |
| heights | hour wheel, plate from | -2.20 mm | -2.2 | -0.000 | B p8 |  |
| heights | hour wheel, plate to | -1.90 mm | -1.9 | +0.000 | B p8 |  |

## Nothing to hold against them

| Part | What | Printed | Ours | Ours less printed | Sheet | Note |
|---|---|---|---|---|---|---|
| stem | thread, S | 1.20 mm |  |  | A p1 | the thread is a plain cylinder in ours |
| plate | holes for the dial feet | 1.20 mm |  |  | A p1 | no dial in the model |
| hairspring | CGS number | 7.3  |  |  | A p2 | what the number means is not on file |
| case | diameters 37.2, 36.6 and 36.3: the smallest | 36.3 mm |  |  | B p6 | not looked up in ours |
| stem | travel, winding to setting | 0.90 mm |  |  | B p6 | the travel in ours is set by the page and not a row |
| stem | end of the stem from the centre, pushed in | 16.15 mm |  |  | B p6 | where on the stem the sheet measures is not certain |
| case screws | thread S | 1.1 mm |  |  | B p6 | the model has no case screws |
| case screws | head across | 2.5 mm |  |  | B p6 | the model has no case screws |
| case screws | head thick | 0.5 mm |  |  | B p6 | the model has no case screws |
| case screws | length | 2.75 mm |  |  | B p6 | the model has no case screws |
| case screws | first, from the centre (at 43 deg 54 min 31 s) | 17.447 mm |  |  | B p6 | the model has no case screws |
| case screws | second, from the centre (at 50 deg 12 min 10 s, other side) | 17.467 mm |  |  | B p6 | the model has no case screws |
| dial | thickness | 0.4 mm |  |  | B p7 | no dial in the model |
| dial | feet across, 0 and -0.014 | 1.15 mm |  |  | B p7 | no dial in the model |
| dial | feet long, 0 and -0.1 | 2 mm |  |  | B p7 | no dial in the model |
| dial | first foot from the centre (9.73, 12.3) | 15.683 mm |  |  | B p7 | no dial in the model |
| dial | second foot from the centre (11.62, 10.25) | 15.495 mm |  |  | B p7 | no dial in the model |
| dial | centre hole | 2.6 mm |  |  | B p7 | no dial in the model |
| dial | seconds hole | 1.0 mm |  |  | B p7 | no dial in the model |
| stem | whole length of a raw stem | 27.97 mm |  |  | B p9 | cut to the case; ours is cut already |
| stem | gap between crown and case, 0.02 to | 0.10 mm |  |  | B p9 | no case in the model |
