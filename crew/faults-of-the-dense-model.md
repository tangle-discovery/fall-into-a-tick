# Faults of the dense model, as found when it had 309 pieces

24 December 2026, 06:00 to 06:32 UTC. Measured with `crew/kit.py` on build/crew as it lay then; parts were being rebuilt at the same time, so each row says what was read then. What became of each row stands at the end; rows 1 to 8 and 10 to 12 are mended or left out in the last model. Real thing: ETA CT 6497-1 (2016), ETA IH 6497-1 (2012), and the microscope photographs of a 6498-1 by watchmaking.io (same wheels, click and balance). Every command starts with `python crew/peek.py /tmp/x.png`. What stands in faults.md is not repeated.

| no | what | where, and the command that shows it | why a watchmaker laughs, or a stranger does not believe it | how sure | smallest fix |
|---|---|---|---|---|---|
| 1 | Nothing holds the dial | fixings.screw_dial_1, screw_dial_2, motion.dial_foot. `fixings plate motion --view=50,0 --at=9.9,-12,-1 --span 5 --cut "y<-12.2775"` | The screw heads pass beside the feet with 0.013 mm of air. Slid 2.2 mm straight off the plate, neither foot ever meets its screw. Turn the watch over and the dial drops off with its feet | sure, measured | let the head or a cone bite 0.05 to 0.10 mm into the side of the foot, and cut that bite in the foot |
| 2 | Ratchet and crown wheel have square teeth | winding.ratchet_wheel, winding.crown_wheel. `winding barrel_bridge fixings --view=top --at=-2,12,0 --span 9` | The tips are flat, 0.23 mm wide on both, 0.02 below the tip. The real ones come to a point (photos 1M6_click_pawl_measurements and 1M6_Crown_Wheel). These are the two biggest wheels on the back | sure, measured on ours, seen on the photos | new tooth outline, same pitch, same root, pointed flanks |
| 3 | The yoke can climb out of the sliding pinion | keyless.yoke, keyless.setting_lever_jumper. `keyless plate --view=0,0 --at=13.2,-4,-1.2 --span 5 --cut "y<-4"` | The plate that should cover it is 0.50 mm away and the yoke is 0.35 thick. Nothing else stops it: it leaves the groove and the hands no longer set | sure, measured by moving it | a collar on the yoke or its post, or a step in the jumper plate, leaving 0.03 to 0.05 |
| 4 | The yoke spring is loose and does not push | keyless.yoke_spring. Same command, the small square left of the yoke | It misses the yoke by 0.011 mm, has no other neighbour within 0.06, and can lift 0.56 mm, twice its own height | sure, measured | draw it bent, touching yoke and wall; the cover of row 3 keeps it down |
| 5 | A case tube without a case | keyless.crown_tube, keyless.crown_gasket. `keyless plate barrel_bridge --view=0,0 --at=16,0,-0.3 --span 16 --cut "y<0"` | The tube is "pressed in the case". There is no case. It hangs 0.70 mm from the plate, on a rubber ring inside the crown | sure, measured | leave both out, or draw the piece of case they sit in |
| 6 | Case clamps that clamp nothing | plate.case_clamp_1 and 2, plate.case_screw. `fixings plate barrel_bridge --view=300,35 --at=-11.8,13.8,0 --span 8` | ETA has no clamps: the screw head, 2.5 mm across, laps the case by itself (IH p. 6). Ours had a 2.0 head and two invented clamps | sure | taken up already, see the note |
| 7 | Setting wheels and minute wheel jump on their posts | keyless.setting_wheel_1 and 2, motion.minute_wheel. `keyless plate motion --view=under --at=6,-3,0 --span 14 --hide dial,seconds_,hour_hand,minute_hand` | "Held under the jumper plate", with 0.20 mm of lift for the two setting wheels and 0.34 for the minute wheel | sure of the numbers; I found no printed play to hold them against | bring the plate down by its floor, or raise the hubs, to about 0.05 |
| 8 | The crown wheel screw holds by one turn | fixings.screw_crown_wheel in barrel_bridge. `winding fixings barrel_bridge keyless --view=0,0 --at=11.15,0,1 --span 5 --cut "y<0"` | Full thread stands in metal only from z 1.14 to 1.26; below that is the point of the screw, above it the hole is wider than the thread. This screw alone keeps the crown wheel down; ETA wants at least 1.1 Ncm to loosen it | sure of ours; the depth of the real one is not on file | tap the boss up to z 1.5, or carry the screw deeper |
| 9 | The setting lever does not reach the yoke | keyless.setting_lever, keyless.yoke. `keyless plate --view=under --at=11,-1,0 --span 18` | 0.34 mm of air between them. On the photo 1M6_setting_wheels the lever lies against the head of the yoke. Ours has to swing before anything happens | gap sure; that they must touch in this position is read from one photo | lengthen the nose of the lever to 0.02 from the yoke |
| 10 | The plate's own name is hidden | plate.plate_ink_back. `--view=top --at=-4,-10,0 --span 16` | "16 1/2''' OPEN 6497" runs under the balance rim and the centre wheel; from above one reads scraps. ETA puts the number on the open floor by the plate's edge (CT p. 16) | sure | move the words to the free floor beside the cock |
| 11 | Blue on every screw | fixings, all heads. `--view=top --span 46` | On the photographed 6497 with blued screws only the bridge screws are blue; the ratchet, click and setting lever screws are bright steel. All blue looks like a toy set | what I see is sure; it is a matter of finish | polished steel for ratchet, crown wheel, click and setting lever screws |
| 12 | Timing machine notes cut in the plate | plate.plate_ink_dial. `plate --view=under --span 40` | "LIFT 44, 17 JEWELS, 18000 A/H" on the dial side. None of the plates in the photographs or sheets has it, and the dial hides it | sure; harmless | drop it, or keep it as ours and say so |
| 13 | Rim one millimetre small | balance.balance_wheel. `balance --view=top --at=-4.3,-10.1,0 --span 16` | Rim 13.00 across, screws to 14.0. The real one is smooth and 14.05 on the photograph 1M6_Balance_Wheel, so the gap to the wall is wider here | sure, measured | none: the screws stay, for the look of the older watches; validation/FACTORY.md says it |

## Looked at and found sound

- Click: with the geometry of 06:17 the ratchet, let down, jams on the click after about half a degree. It holds.
- Threads: all fifteen screws of `fixings` and both case screws stand in metal. Only the crown wheel screw is short of it (row 8). Pitch and hand were not compared one by one.
- Hairspring: held at the collet and in the stud, 0.005 mm to each regulator pin; no coil is seen to touch another. The short stud is in validation/FACTORY.md already.
- Of all pieces but the inks and the bench, only the yoke spring has no neighbour within 0.004 mm. Touching is not holding: rows 1 and 3 passed that test.
- Cuts looked at: stem, centre arbor, barrel, balance axis, third arbor, fourth arbor, bridge screw, dial screw, and a flat cut at z -0.93.

## Notes

- Row 6: the plate built at 06:29 has no clamps and a 2.5 mm head. Not committed when I looked.
- Peek does not show stripes or perlage, so finish was not judged. No web search was made. The bench tools were not judged.

## What became of the rows, 07:20 UTC

| row | state | where |
|---|---|---|
| 1 | fixed: the screw heads bite 0.068 mm into the dial feet and have a flat to let go | 00a7b8c |
| 2 | fixed: pointed teeth, 0.71 mm high, nose radius 0.05, read off ETA's drawing and two photographs | a154441 |
| 3 | fixed: heights taken again from ETA's slanted view; the yoke can lift 0.047 mm | fa99c9d |
| 4 | fixed: the spring touches the yoke and leans on its wall | fa99c9d |
| 5, 6 | left out: crown tube, gasket and case clamps belong to a case | fa99c9d, be94766 |
| 7 | fixed: setting wheels 0.063 mm of lift, minute wheel 0.095, about 0.05 with the dial on. No printed play is on file | fa99c9d |
| 8 | fixed: the boss is tapped to the top, three turns bite | f488f76 |
| 9 | refused: with the nose 0.02 mm from the yoke the sliding pinion goes 0.25 mm past the root of the setting wheel and jams. ETA CT 2016 p. 10 draws a gap of 0.34 with everything fitted | crew/keyless_moves.py |
| 10, 12 | fixed: the name stands on the open land beside the cock, the words under the dial are gone | 2c378a2 |
| 11 | fixed: only the bridge screws are blue | f488f76 |
| 13 | stays, on purpose. What the screws cost the swing is in analysis/air/screws.md | faults.md, F23 |
