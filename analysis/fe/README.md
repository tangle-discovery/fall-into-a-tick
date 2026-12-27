# How the parts ring, and what a blow does to them

**Stopped half way on 24 December 2026, because the parts were being drawn again. The page still plays the old ASSUMED modes. `page/src/sound.js`, `build/modes.json` and `check.sh` were not touched.**

## Done

Natural modes in Hz. Free: floating. Held: pivots kept from moving aside in their jewels, free to turn and slide.

| part | mode | three meshes, coarse to fine | mounting |
|---|---|---|---|
| pallet fork, stones, pin, arbor | lever bends across its plane | 6798, 6790, 6774 | held |
| | **lever bends in its plane, the way the blows push** | **16848, 16842, 16835** | held; free 17633, 17628, 17621 |
| escape wheel and pinion | wheel tilts on its arbor | 7973, 7960, 7905 | held; free 18270, 18246, 18111 |
| | rim and arms, out of plane | 12226, 12213, 12173 | either |
| balance, staff, roller, jewel | rim against staff, in plane | 4073, 4057, third not run | either |
| | rocks on its pivots | 1374, 1370, third not run | held |
| balance cock with 45 mg of shock setting (ASSUMED) | arm nods | 5936, 5618, 5543 | held at screw and pins |
| pallet bridge | first | 12139, 12124, 12061 | held at screws and pins; whole foot 26801, 26262, 25825 |
| train bridge; barrel bridge | first | 9474; 2996, one mesh each | free |
| hairspring, beam elements | lowest in plane | 60.1, 59.8, 59.7 | ends clamped; about 160 modes below 23 kHz |

A pivot spring ten times softer moves the fork's 16848 to 16021, ten times stiffer to 16867.

`out/blows.json`: where, how fast and with what energy the engine's blows fall, in a sound watch and six sick ones. In a galloping watch the jewel meets the back of the horn with 169 nJ at 0.008 m/s; the loudest blow of a sound tick, the landing, is 132 nJ at 0.24 m/s. Slow and heavy against quick and light.

## Begun, not to be quoted

- **Stress** (`stress.py`, CalculiX). One coarse mesh each, no convergence, results only here. Balance pivot, 1 N at the hand sum's arm of 0.12 mm: 1043 MPa against 930 by hand, 12 percent apart, not explained. On the hand's 3.03 N that is about 3160 against 2780. As the CAD draws it the arm is about 0.055 mm, not 0.12, which would halve both.
  A one mass sum in which the pivot first crosses its 0.005 mm of play gives a peak of 7.8 N where the hand takes a dead weight of 3.0. With the setting: 0.343 N, about 360 MPa; that sum has no stop, so it lets the setting move 1.2 mm, which it cannot. Tooth: 1905 MPa for each newton. Fork stem: 370 leaning on its wall, 921 with nothing there. No force of a blow was put on tooth or stem.
- **Plate** alone and **the whole movement** screwed together: a trial mesh put the free plate's first modes near 3040 and 3120 Hz. No result file.

## Not done

- `knock.py` (blow to crown, shares, decays) is written and has **never been run**. So there are no shares, no decays, no computed sound.
- No hand formula stands beside the modes, except one for the hairspring's outer coil taken as a ring: 1944 Hz.
- **No prediction of the tick's bands was written down, and no recording or spectrum was opened.** Search results had already shown two claims, a tick at 4 to 15 kHz and a filter of 3 to 12 kHz (chronolog.watch/timegrapher). Whoever writes the prediction must say so. Open these only after it: *Signature analysis of mechanical watch movements* (sciencedirect.com, S0888327007000660), which by its search excerpt compares spectra with finite element models; WO2014009563A1.
- Failure sounds: none computed. No step in `check.sh`.

## Run again before use

The solids were cut at 04:10 from a CAD that was being changed. The fork was cut back round the wheel at 04:16 (commit 9eed630), so **every fork figure is for the old fork**. Ours weighs 11.3 mg, the real one 14.2. `solids.py` leaves out bevels, countersinks and the collet, and glues the stones without shellac.
`run.sh` does it all in order. Brass and steel stiffness: [Irvine, table 1](https://www.vibrationdata.com/tutorials_alt/damping.pdf), after Cremer and Heckl; ruby ASSUMED.

## Who heard what (read in the scanned text, page numbers from its running heads)

- **Galloping**: "The ruby pin then strikes the lever horns and rebounds, causing a curious double beat when held to the ear." *Watch Cleaning and Repairing*, Cassell, [archive.org dli.ministry.07118](https://archive.org/details/dli.ministry.07118), dated 1926 there, p. 127.
- **Something rubbing, the hairspring too**: "a noise that is only heard in one position, being totally absent in another position, is caused by either the balance, the escape wheel, or the lever rubbing against something they should not touch." Same book, p. 84; it goes on to the balance arms touching the coils.
- **Against listening at all**: W. Schultz, [*Der Uhrmacher am Werktisch*, 1924](https://archive.org/details/der-uhrmacher-am-werktisch-wilhelm-schulz-1924_202211), sections 572 and 573, p. 235 and 236, hard of hearing since childhood, calls it "nicht nur für überflüssig, sondern geradezu für schädlich": the ear never says where the fault is. A dispute worth a row in `frontier.jsonl`.
- Dry stones, magnetised spring, loose jewel or stone, as a sound: not on file.
