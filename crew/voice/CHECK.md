# What the parts say, checked

24 December 2026. One reader, 344 lines and ten moments. Each line was held against the file or the page it names.

## How many

| tag | lines | checked at the source | in part | not |
|---|---|---|---|---|
| published | 173 | 157 | 5 | 11 |
| calculated | 147 | 147, against files, not by running them again | 0 | 0 |
| measured | 8 | 8 | 0 | 0 |
| guess | 16 | wording only: they say they are guesses | | |
| moments | 10 | 10, against `moments_check.json` | | |

`sums.py` was run again and gave the same `sums.json`. Heavy runs (frontier, efficiency, failures, fe, tolerances) were read, not repeated.
All lines were counted by a script: none over 22 words, no long dashes, every voice has a part in `build/crew/`.

## What was wrong

33 lines reworded, 1 more only retagged and given a new source, 1 more only retagged, 4 deleted, 1 moved to another part. 340 lines are left. 6 moments changed.

**Numbers that did not match our own files**
- `timing_washer` 42 s, is 41. `shellac_exit` 22 millionths of a gram, is 25. `impulse_shellac` half a milligram, is 0.446.
- `balance_wheel`: 35 km a day is the path of the screw heads. The rim makes 32.
- `timing_screw_4`: twenty minutes a day counted the heavy spot and forgot the lost weight. Now the lying case, ten minutes, a new sum in `sums.py`.
- `barrel`: "one tooth at a time". Contact ratio 1.54, so one or two.
- `hairspring_stud`: "between positions" was half the truth. It is 3 s either way, so up to 6 between two positions (`edge.md`). "Completely" silenced was under 0.1 s.
- `regulator_key`: a minute a day holds at 200 degrees of swing, 40 s at 300. Now "up to".
- Moments: the 2012 spring is nine percent weaker, not ten. 328 degrees after a minute, not 329. Four fields were over 22 words.

**Lines the source does not carry**
- `timing_screw_2`: Phillips does not say that English makers lightened the wrong side. He names their chronometers as watches that swing that wide.
- `impulse_jewel`: the timing machine also needs the third noise, for the swing. "Softest" is not in Witschi.
- `oil_exit_impulse`: Ahrens patented a channel. Nobody shows that he drilled one.
- `collet`: Grossmann recommends the trick, and says most observatories, not all.
- `hairspring`, heat: longer alone would lose, not gain. The line had it backwards.
- `stud_glue`: the glass spring was all but forgotten after twenty years, not soon.
- `regulator_pin_1`: Drexler says nothing of a hard knock.
- `jewel_centre_lower`: the old watch was bought after the bill had fallen, not before.
- `shock_block_upper`: the 10 to 15 minutes were said of shockproof settings, not of this one.
- `screw_setting_lever`: "where you cannot reach it" was ours.
- `main_plate`: the third of all fine watches is Schultz's own estimate. The line says so now.
- `click_spring`: early 1880s, not about 1880.
- `dial_copper`: "about twice" could not be opened again. Now a source that says only that the two shrink differently.
- `dial_enamel`: "yellow" is not in the source.
- `hour_hand`: "a moment later" is now "a moment too long".

**Claims too large for what we know**
- `balance_staff`, `oil_upper`: wear in ten years is known to a factor of 100. Both say guess now.
- `escape_pinion`: "the bench wins". There was no bench, only what watchmakers report.
- `train_bridge`: 9,500 hertz comes from a run that stopped half way, on an older shape. Now "a first rough sum".
- `cannon_pinion` "the only part", `third_wheel` "no hand was ever", `fourth_wheel` "the only ones on the dial": narrowed to what is true here.
- `mean_time_screw_3`: the reason for three pairs is ours. Now a guess.
- `screw_dial_1`: that the head bites is drawn, not measured. Now calculated.

**The machine had changed**
- `ratchet_wheel`: the new pointed teeth have straight flanks, so "mine lean back" was false. The rule stays, the wheel says it is an exception.
- No such part any more: `crown_gasket`, `crown_tube`, `case_clamp_1`, `case_clamp_2`, `plate_ink_dial`. The first clamp's line went to `case_screw`. `plate_ink_back` is now `plate_ink`.
- No line calls a screw blue that is now bright. The dial screw line is true of the new shape.

## Not checked at the source

- Ten lines from the school book Théorie d'horlogerie (stem, both pinions, setting lever and pin, yoke and its spring, jumper, cannon pinion twice). We know it only from a copy without permission and did not open it.
- `pallet_stone_exit`, brown dust: Tomlinson 1927 did not open. It agrees with our notes in `frontier.jsonl`.
- In part: `barrel_bridge` twice (Omega 861) and `impulse_shellac` (roller jewels), only as search excerpts. `hour_hand`, oxide: one caption, the PDF is broken. `regulator_pin_1`, 160, 86 and 0.2: the 160 was read in Grossmann, the other two not.

## Seen, not ours to change

- A fall of one metre is 5000 g in `balance_staff` (Incabloc) and 3100 g in `shock_block_upper` (our wear study). Both name their source.
- `collet` says 163 for our spring. The headline of `edge.md` says 164, Haag's round figure.
- `balance_cock`, 5,500 a second, leans on the same unfinished run in `analysis/fe`.
- `build/crew/plate.json` still calls the case screw blued.
- `crew/order.py` and `page/tools/pack_crew.mjs` still name `crown_gasket`, and look for `plate_ink_` with a tail the part has lost.
