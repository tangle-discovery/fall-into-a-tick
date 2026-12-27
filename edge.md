# The edge: where does a hairspring's own weight stop mattering?

> **The question.** Hang a watch on the wall and its hairspring's own weight pulls it off time. Is there a swing at which that stops?
>
> **The answer.** Not with the spring ETA draws. The inner end of the spring has such a swing. The outer end, at the stud, has none. Computed; no watch was measured.
>
> **The number.** The inner end's share is nothing at 164 degrees. The stud's is 3.0 seconds a day at every swing, so it alone sets two opposite hanging positions up to 6.0 apart. A lifted outer curve of 455 degrees takes it under 0.1,
> and this watch then hangs **worse**: 10.5 seconds a day between directions at a swing of 250, where ETA's spring has 4.8. ETA's stud and collet pull against each other.
>
> **What is ours.** Gravity pulls on the wire while it bends; the stud's share is told apart from the collet's and followed through the index pins into a running watch; and the curve that silences the stud. Not ours: the 164 (Haag, 1930), the walk of the
> centre of gravity by finite elements (Patek Philippe, 2012), the inner curve as the cure (the Grossmanns).
>
> **What would settle it.** One 6497-1, nothing bent: the rate in eight hanging directions at swings of 270, 240, 210, 180 and 150 as it runs down, each reading good to half a second a day. Three known curves fitted to the differences between
> opposite positions give the stud's share: 3.0, give or take 0.5, if we are right, and 0 if the zero holds "in every hanging position", as the 2017 patent says. Then pin the same spring 48.5 degrees shorter at the collet and bring it back to time: the share must stay at 3.0 while the spread at 250 goes
> from 4.8 to 9.1. (`analysis/edge_bench.py`: tried on our own running watch with a heavy spot hidden in it, the fit gives back 3.0.)

This page holds the question, what others had already done, the predictions and what came out. Every prediction was committed before the run it
speaks of and stands word for word. Everything of ours is computed. No watch was measured.

## The question in one breath

Hang a watch on the wall and two weights pull it off time: the balance is never quite in poise, and the hairspring has a weight of
its own whose centre walks about as the coils open and close. For the first weight everybody agrees: at a swing of about 220 degrees
each way it does nothing (Phillips, 1866). For the second weight four serious authors give four different answers. Patek Philippe have let a computer
bend the spring and followed its centre of gravity since 2012, but they say themselves that they left out the sag. As far as we could find, nobody
has published a spring bent by its own weight while it works, with the stud's share told apart from the collet's.

**At what swing, if any, does the hairspring's own weight stop changing the rate? Is it the same swing in every hanging position? And
with the escapement pushing and a real poise error on the rim, do the lines for the hanging positions still cross at one point?**

## The four answers in print

| Who | Swing where the spring's weight does nothing | At 220 degrees | How they got it |
|---|---|---|---|
| J. and H. Grossmann, Horlogerie théorique II, 1912, sections 742 to 746, p. 208 to 211 | about 150 (they write "amplitude totale d'environ 300 degrés") | not zero | first coil of a cylindrical spring drawn step by step, weight taken to rest on the balance |
| J. Haag, Bull. Soc. math. France 58, 1930, section 48, p. 163, and the table on p. 172 | 164 for a plain flat spring, inner end only. He drops the stud end and warns that it is nearly as large | close to its largest | energy: the torque is the rate at which the weight falls as the balance turns |
| S. Komaki, Micromechatronics 46-1, 2002, p. 74, and 54-202, 2010, p. 4 and 9 | 138 | its largest | moment: weight times sideways offset of the centre of gravity, times a "for now" factor of one half |
| Patek Philippe patent EP 3 433 680 B1, 2017, paragraph 20, leaning on Vermot, Bovay, Prongué and Dordor, Traité de construction horlogère, 2011 | 163.5 and 330.5, in every hanging position | not zero | formula from the textbook, centre of gravity moved by finite elements |

A fifth source gives curves and no zero: Patek Philippe again, five years earlier. It comes next, because it had done much of what we set out to do.

We checked one thing by hand so that the table is fair. Haag's function U is (2/3) J0(x) + J1(x)/x (his formula 89, p. 163). Its zeros are 163.4 and
330.5 degrees, so the number in the 2017 patent is Haag's of 1930. But Haag put a warning next to it: the conclusion is "beaucoup moins nette" (much less
clear cut), because what he kept "a un ordre de grandeur qui n'est pas très éloigné de celui des termes négligés" (has a size not very far from that of
the terms left out). The number travelled. The warning did not: the patent says the zero holds "dans toute position verticale". Komaki's number is the
first zero of J0, 137.8 degrees.

Between about 138 and 163 degrees the two modern camps disagree about the **sign**: one says the watch gains, the other that it loses.

## What Patek Philippe had already done in 2012

The first version of this page did not name these two patents. WO 2014/072781 A2 (priority 7 November 2012) and its European grant EP 2917787 B1 (2020), inventor
Jean-Luc Bucaille, say how they go about it:

> Pour déterminer la variation de marche due à la gravité, dans une position verticale donnée, on peut calculer par éléments finis le déplacement du centre de gravité du
> spiral sous l'effet des oscillations du spiral (le centre de rotation du spiral étant fixe), puis utiliser des équations analytiques reliant ce déplacement et la position du
> spiral à la marche en fonction de l'amplitude.

In English: to find the change of rate due to gravity in a given hanging position, one can compute by finite elements how the spring's centre of gravity moves as the spring works,
with its centre of rotation held, then use equations that tie this movement and the spring's position to the rate at each swing.

What they print, at a swing of 250 degrees: with a collet of 0.565 mm radius the four hanging positions lie 3.2 s/day apart. With 0.300 mm, 1.1. With an inner Grossmann curve as
well, 0.6. They also shape the outer coil so that the spring gains 5.3 s/day at 150 degrees against 300, to pay for what the lever escapement loses there.

So four things are theirs and not ours: the walk of the centre of gravity by finite elements, a rate for each hanging position, the cure by a small collet and an inner curve, and
a spring set on purpose against the escapement.

They also say what they left out: "L'effet statique d'affaissement des spires dû à la gravité est négligé dans la présente invention, de même que l'effet du balourd du balancier"
(the static sag of the coils under gravity is neglected in this invention, and so is the balance's want of poise). The 2017 patent says the same of the "affaissement gravitationnel
élastique".

**What stays ours, as far as we could find:** gravity pulls on the wire while it bends; the stud's share is told apart from the collet's and has no swing where it vanishes; and
both are followed through the index pins. That is less than we first claimed.

## Each side at its strongest

**The energy side (Haag, then the textbook).** The spring is held at two places, collet and stud. The balance only feels what comes
through the collet. If the balance turns a little and the spring's centre of gravity drops, the weight has done work and that work went
into the balance. So the torque is the slope of the height of the centre of gravity against the angle, and nothing else is needed.
Haag proves the step that worries people: sag changes the bending energy only to second order (Bull. SMF 58, 1930, p. 72 and 73, the
theorem in the footnote). What the energy side has to admit: it is a first-order result. It counts the
pull of the two clamps on the shape, but only to first order, it leaves out the index pins, and Haag wrote a separate paper on sag, so he did not think it
was nothing.

**The moment side (Komaki, after a centre of gravity formula he credits to Goudsmit and Wang, 1940, and a 1970 Seiko report).** What a
bench sees is a position error at 220 degrees that no amount of poising removes. The balance's own error is zero there, so what is left
is the spring, and it is the metal next to the collet that does it: think of the spring as a beam held at two ends, and the load near one
end is carried by that end. He made ten springs with inner curves of different quality and the error left at 220 degrees followed the
misplacement of the inner centre of gravity nearly in a straight line, down to 1.3 seconds a day (2010, figures 9 and 10). What the
moment side has to admit: he says himself that the size comes out too large, that the factor of one half is put in by hand, and in 2010 that
"no exact formula exists yet".

**Why the bench has not settled it.** Komaki measured at 220 degrees, and there both camps say the error is near its largest. The swing
that separates them is 140 to 160 degrees, where a watch is nearly run down and everything else is going wrong too.

**A second quarrel inside the first.** Komaki says the walk of the centre of gravity at the outer end "has no effect at all" on position error, because the
outer end is fixed (2010, p. 4). Haag keeps a stud part. For a spring with an outer curve and no inner one (formula 98, p. 168) it does not depend on the
swing, it is at least a third of the collet part between 130 and 300 degrees, and so "la direction du vecteur Z dépend de l'amplitude". For the plain flat
spring he only says that what he dropped is not much smaller than what he kept. If the stud part matters, the hanging positions have no common crossing. If
Komaki is right, they do.

## What the lead first asked, and what is already answered

The first form of the question was where the 220 degree crossing falls in a real watch and whether the balance can cancel the spring at more than one
swing. Two parts of it have earlier answers, so we do not call them new:

- **Can a heavy spot on the balance cancel the spring's weight?** Patek Philippe patented exactly this (EP 3 433 680 B1, filed 2017).
  Their answer: not with a plain spiral, because the two curves pass zero at different swings. Stiffen part of the inner coil until the
  spring's curves pass zero near 218 degrees, then leave a heavy spot of 0.6 microgram centimetre at the right angle on purpose.
- **Does a real, running watch cross near 220?** Yes when the inner end is nearly ideal (Komaki 2010, figure 9, four hanging positions of
  one watch, 1.3 seconds a day apart at 220). In his other nine springs the lines were up to about 12 seconds a day apart there.
- **Phillips tested it in 1866**, five chronometers, table on p. 331. At a total arc of 440 degrees the hanging positions still differed by
  3.0, 12.0, 42.0, 6.3 and 3.3 seconds a day. He read that as success. It also means something other than poise was left over.

- **Is a small collet, or an inner curve, the cure?** Yes, and it is old. The Grossmanns gave the inner curve its name, Komaki measured ten of them in 2010, Patek Philippe computed it in 2012.

What we found no answer to: how much of the spring's weight is felt through the stud, whether that part ever vanishes, and how far the index pins and the
escapement's push move the crossing of the hanging positions.

## Outside numbers to test against, none of them ours

1. **Phillips 1866, p. 331**: largest difference of daily rate between hanging positions, by total arc. I: 270 deg 234.0 s, 440 3.0, 480 32.2.
   II: 270 361.0, 440 12.0, 455 73.0. III: 260 532.8, 440 42.0, 470 165.0, 360 185.0. IV: 360 138.1, 440 6.3, 475 57.3. V: 195 122.7, 440 3.3,
   530 122.4. Read from the page image. He calls them chronometers with a fusee and does not give the spring's shape or the escapement there, so use them for shape, not size.
   Scaled from its first row, the poise curve J1(x)/x gives 33.5 for row I at 480 (he measured 32.2), but about 20 for row V at 530 (he measured 122.4).
   Above 440 degrees three of the five clocks miss the poise curve by a factor of about three or more.
   He does speak of the swing. His next sentence, p. 331 to 332, is "Et encore faut-il tenir compte de ce que, la fusée étant ordinairement construite pour produire un angle
   constant très-inférieur à 440 degrés, dans la position verticale, cette dernière amplitude ne laisse pas que de s'écarter de cet angle d'une manière sensible, pendant le
   cours des observations, malgré le soin qu'on prend de remonter souvent l'armure du ressort." (And one must also bear in mind that, the fusee being ordinarily cut to give a steady angle far below
   440 degrees, in the hanging position, this last swing does stray from that angle noticeably during the observations, however often one takes care to rewind the spring.)
   That can excuse the 3 to 42 seconds left at 440, and with a slip in the first row too it can excuse four of the clocks: 47 degrees of arc in each row for clock III, less for I, II and IV. It cannot excuse clock V:
   122 seconds, where a heavy spot is worth at most 24 at any arc past 440. That would take 184 degrees of arc, half a turn (`build/frontier_runs.json`, job phillips). The memoir ends half a page later and does not come back
   to these rows. An earlier version of this page said he did not remark on the misfit at all, and that no arc could save clock III. Both were wrong.
2. **Komaki 2002, p. 73 and 74, figure 9**: his worked example. Spring 4.65 mm across, inner radius 0.725 mm, 8 beats a second, spring mass
   5 mg, balance 715 mg mm2. His curve peaks at about 4.4 s/day near 220 with the factor one half. Put the same spring in the rod model.
3. **Komaki 2010, p. 7, figures 9 and 10**: four hanging positions from about 130 to 260 degrees, and ten springs at 220.
4. **Patek, EP 3 433 680, paragraphs 22 to 26 and figure 4**: 14 coils, blade 28.1 micrometres, pitch 86.8 micrometres, inner radius 0.545 mm, crossing at
   about 218 degrees with the stiffened inner coil. A plain spiral of the same size is their 163.5 and 330.5 case.
5. **Haag's formula 43** (Bull. SMF 58, 1930, p. 76): one integral along the unbent spring. It is the second code. It needs no time stepping. Mind the letter j
   in it: it is a ratio of two moments of the spring (formulas 29 and 32), near 1/3 for a flat spiral, not a 1. Check: his flat spring of section 45 must give
   2.85 s/day at 240 degrees.
6. **Rolex, WO 2014/001341 A1**: rate against swing in hanging positions with the pallet fork taken out, 100 to 300 degrees.
7. **A running lever watch with a known heavy spot**: Hamilton 747 wristwatch, big timing washer below the staff, crown up, one position, wound step by step
   (adjustingvintagewatches.com, "Dynamic Poising, 5", 11 April 2016, timing machine readings given in the text): 124 deg +328 s/day, 182 +125, "as we approach 220" +41,
   "around 220" about +10, 246 -38, 285 -79. The escapement is pushing in this one. The rate in the same position without the washer is not given, so test the slope and the sign change.

**Corrected on 24 December 2026, after the prediction was written.** The first version of this page said Haag gives no common swing for the plain spring, and
leaned on his formula 98. That formula is for a spring with an outer curve. For the plain one he gives 164 degrees and a warning. The prediction below was
written against the first version and is left exactly as it was: where it says "Haag's lost half", read "the part Haag dropped with a warning".

## The runs that would settle it

- **Run A, the spring alone.** Planar elastic rod, both ends clamped (collet on the staff, stud fixed), gravity in the plane from eight clock
  directions, balance turned slowly from -330 to +330 degrees. Record the torque at the collet, subtract the run without gravity, and
  average it over a swing: rate change = -1/(2 pi K A) times the integral over one cycle of torque(A sin u) sin(u) du. Times 86,400 gives seconds a day. Read off each zero.
  Checks: double the gravity and the answer doubles; halve the element size and no zero moves by more than one degree; the torque from the
  collet moment equals the slope of the total energy.
- **Run B, one end at a time.** Repeat with an outer curve that meets Phillips's condition, then with an inner curve that does. This separates the
  collet part from the stud part.
- **Run C, the running watch.** Escapement, drag and spring together, eight hanging positions, mainspring torque stepped so the swing goes from 130 to
  310 degrees. Do it with a perfectly poised balance, then with 0.4 and 4 microgram centimetre of heavy spot at two angles, then with the index pins and
  their play. For each pair of opposite positions read the swing where the two lines cross.

**What would settle it.** If the collet part passes zero within 3 degrees of 138, the moment side is right. Within 3 degrees of 163, the energy
side is right. If neither, both first-order pictures are missing something, and we say what. If opposite pairs cross at swings that differ by
more than the reading error, there is no such thing as "the" crossing for a plain spring, and Haag's warning was right. If they share one
swing to within the error, Komaki is right that the stud end does not count.

**What would make us throw the question away.** If the spring's whole effect in this 18,000 beat watch is under 0.3 seconds a day at every swing, it is true but
nobody could see it, and we say so.

## Where we looked for an earlier answer

**Read, in full or in the part that matters.** Phillips 1860 and 1866, Grossmann II 1912, Haag 1930 (both parts), Goudsmit and Wang 1940 (first pages), Hasunuma and Kaneko 1947,
Defossez, Théorie générale de l'horlogerie II, 1952 (p. 329 to 382: he draws the walk of the centre of gravity for a cylindrical spring, says the flat one is "analogue, mais [...] moins grand",
and computes nothing), Komaki 2002 and 2010, chapters 10 and 11 of Vermot and others 2011 (they say the pinning point matters more with a large collet and few coils, no numbers), a 2024 NAWCC thread that quotes Fell
1957.

**Patents, second search, 24 December 2026.** Words used: centre de gravité, spiral, isochronisme, positions verticales, affaissement, éléments finis, and the same in English, German and Chinese.

| Patent | What it does with the spring's weight |
|---|---|
| Patek Philippe WO 2014/072781, EP 2917787 (2012); WO 2017/163148, EP 3 433 680 (2016) | centre of gravity by finite elements, rate by position, sag neglected in so many words |
| Rolex EP 2299336 (2009) | simulated rate against swing in six positions, 1.87 and 1.99 s/day apart at 250 degrees with a stiffened spring. How gravity went in is not said |
| ETA EP 1445670, WO 2004/070476, EP 1655642 (2003 to 2005) | largest spread between positions 4.7 s/day for a plain spring, 1.8 to 2.8 for thickened ones. Whether measured or computed is not said, sag is not named |
| Patek Philippe EP 1473604, EP 2224293, EP 2753985 | stiffer outer or inner coil to keep the spring centred. Gravity only as the reason the centre matters |
| Roger Dubuis WO 2013/104982 (2012) | pinning points of four balances set so that their gravity errors cancel. No calculation |
| DE 1915711 (1969) | round wire "hängt weniger durch" (sags less) in the hanging position. No numbers |

**Dead ends.** Annales françaises de chronométrie: two searches, nothing on a flat spring's weight; we did not page through the volumes. Horological Journal: nothing found by search, the
run is not open in full. Swiss Society of Chronometry: the congress papers are not online; one is quoted second hand, by R. Robert, that in a 23 mm movement the spring's elastic side push matters about three times as much as its
weight. J-STAGE, Numdam, EPFL Infoscience, TU Dresden and Surrey theses: nothing. Chinese search: one patent on a stiffened spring, no calculation. Haag's book Les mouvements vibratoires (1952 and 1955): did not open.

**Not seen, and they could hold the answer.** Haag's own paper on sag ("L'influence de l'affaissement du spiral sur la marche d'une montre en position verticale", Journal suisse d'horlogerie, after 1946,
p. 286 to 295, known to us only from the catalogue of the Antiquarian Horological Society). The chapter "Théorie avancée de l'oscillateur" by P. Bovay in the 2011 textbook, which the patents lean on. Fell, British Horological Journal,
June 1957. Anyone with those on a shelf can close this faster than we can.

## Prediction

Written by the lead at 2026-12-24 01:56 UTC, before run A. At that moment the elastica solver existed (engine/hairspring.js, v0) and nobody had
asked it this question. The numbers come from a first order pencil sum, `analysis/edge_prediction_hand.py`, committed with this page.
Spring as in movement.yaml at that time: 13.5 turns, 0.65 to 3.4 mm, 48 micrometres thick by the beat, 9.95 mg, both ends clamped, no pins.

1. **The energy side is right about the inner end.** Take the stud part away and the crossing falls at **164 degrees, give or take 3**, and
   again near 331. Komaki's 138 is wrong because it keeps only the part of the walk that comes from the reaction at the collet.
   Haag's 2/3 is the value for a spring that starts at the staff itself. With our collet it is 0.655, which moves the crossing by half a degree.
2. **But the plain flat spring as fitted does not cross there.** The stud end leaves a push that does not fade with the swing, about
   **2.5 s/day** in its worst direction, against 1.8 s/day for the inner end at 220 degrees. So the crossing depends on which way the watch
   hangs: opposite positions share one, other pairs do not. I expect the crossings of the eight directions to be spread over **more than 60
   degrees of swing**, and in at least one opposite pair **no crossing at all** between 100 and 320 degrees. Haag's lost half is back.
3. An outer curve that meets Phillips's condition takes the constant part down by **at least five times**, and then all directions cross
   between 160 and 168.
4. With the escapement pushing, the lines of an *opposite pair* still cross within **5 degrees** of where the spring and the poise error alone
   put them, because both feel the same push at nearly the same swing. For pairs that are not opposite I expect more, and cannot say how much.
5. In this watch the spring's own weight matters more than a careful poiser's leftovers: 0.4 microgram centimetre on the rim is worth 1.1 s/day at
   most, the spring up to 7.7 at small swings.

What I am least sure of: the constant part. It is second order in how much the coils breathe, and my sum treats the reaction at the clamps
roughly. If it comes out under 0.5 s/day, point 2 is wrong and the textbook may drop it with a clear conscience.

## What came out

Runs A and B, 2026-12-24, after the prediction above was committed (d6851b1). `node analysis/edge_run.mjs`, about half a minute, writes
`build/edge.json`. Second code: `python analysis/haag43.py`, writes `build/haag43.json`. The spring is frozen at the numbers of the prediction.
Run C, the running watch: `node analysis/edge_run_c.mjs`, writes `build/edge_c.json`. Everything here is computed. No watch was measured.

**The answer, for the spring that is in the watch** (13.3 turns, ETA's dogleg, 0.20 mm high, between its index pins). The collet's part of the spring's weight stops mattering at **163.4 and
330.3 degrees**, where Haag's formula had it in 1930. In between it is worth up to 5.2 s/day. The stud's part never stops: **3.0 s/day**, small swing or large. So there is no swing at which this
spring's weight does nothing in every hanging position. The split comes from moving the inner end round the collet in eight steps with the pins in (`build/frontier_runs.json`, job split). The play at the pins, 0.011 or
0.030 mm, makes no difference to it. The reviewer did the same split on his own and got 163.4, 330.5 and 3.0 to 3.4 (`faults.md`, F11). Without the pins the stud's part is 3.6.

Spring alone, without pins, by direction of gravity 0, 45, 90, 135 from the line staff to stud: zero at 187 and 294; never; 104; 169 and 319. Largest effect 24 s/day at a swing of 20 degrees, 5.1 at 150,
3.7 at 220, 3.1 at 270.

**In the running watch** (run C, with the escapement and 0.011 mm of play at the pins) opposite positions cross where the spring alone would have them cross, to 4.3 degrees. At a swing of 190 the eight directions lie within
1.2 s/day of each other, at 220 within 4.6, at 160 within 6.7. With the 0.030 mm the watch had before, the same three are 1.0, 4.4 and 6.8: the play changes the rate a great deal, and the crossings hardly.

**The frozen early spring**, the one the prediction was written for (13.5 turns, a plain spiral 0.15 mm high, no pins). It is not the spring in the watch. The collet's part vanishes at 163.8 degrees and again at 330,
the stud's part is 1.9 to 2.0 s/day. Komaki's 138 is not found with either spring, and the sentence "in every hanging position" is wrong for both. The table and the scores below are for this one.

Rate in seconds a day from the spring's weight alone. The direction is the pull of gravity, anticlockwise from the line staff to stud:

| Swing | 0 | 45 | 90 | 135 |
|---|---|---|---|---|
| 20 | +3.45 | -8.09 | -14.81 | -12.86 |
| 100 | +2.70 | -3.36 | -7.45 | -7.18 |
| 150 | +2.12 | +0.64 | -1.23 | -2.39 |
| 220 | +1.59 | +3.76 | +3.73 | +1.50 |
| 270 | +1.54 | +3.42 | +3.30 | +1.23 |
| 300 | +1.65 | +2.52 | +1.90 | +0.17 |
| **crosses zero at** | **never** | **141.3** | **161.5** | **182.3 and 303.9** |

The opposite direction gives the same with the sign turned, to 0.15 s/day at 20 degrees and 0.05 from 100 up. The two parts were separated by turning the pinning point round the collet in
eight steps: what turns with it is the collet's, what stays is the stud's. No curve was assumed for that.

**Against the prediction, point by point**

1. *Inner end crosses at 164, give or take 3, and near 331.* **The number came out, and it earns no credit as a prediction.** 163.8 and 330.1; with the outer curve 163.9 and 331.1. But 163.4 and 330.5 are the
   zeros of Haag's formula 89, in print since 1930, and we had them on this page before the run. What it shows is that a spring bent step by step and his first-order sum agree. That is a check of the solver.
2. *The plain spring has no common crossing.* **The idea is right, three of its numbers are not.**
   - One opposite pair with no crossing between 100 and 320: **hit**, the pair along the stud.
   - Constant part 2.5 s/day: we get 1.9 to 2.0. **About a fifth too high.**
   - Inner end 1.8 s/day at 220: we get 3.5. **Miss, by a factor of two.**
   - Crossings spread over more than 60 degrees: the first crossings run from 141 to 182, **41 degrees. Miss.** (It is 163 degrees if
     the second crossing at 304 is counted, but that is not what the sentence meant.)
3. *A Phillips outer curve cuts the constant part at least five times, and all directions then cross between 160 and 168.* **Miss, and the wrong way
   round.** The constant part goes **up**, from 1.9 to 2.5 s/day. The directions cross at 129, 150, 168 and never.
4. *With the escapement, opposite pairs cross within 5 degrees of this.* **Hit**, in run C. The largest move is 2.6 degrees without pins, 4.3 with them, 2.7 with a heavy spot as well. It was run on the watch's own spring.
   The reason given there is only half of it. Most of the 4.3 is not the push but the **weight of the pallet fork**, which is out of poise, so its own weight turns it one way or the other as the watch is turned. With a fork that weighs nothing
   the pair that moved by 4.1 (run with 0.030 mm of play) does not move at all, and its difference in rate changes by 0.01 s/day in place of 0.53. `FORK_MG=0 node analysis/edge_run_c.mjs` shows it.
5. *Poise error worth 1.1 s/day at most, the spring up to 7.7.* **Miss.** The spring gives 15 at 20 degrees, twice the number. And the conclusion, that the spring outweighs the poise error, rested on 0.4 microgram
   centimetre, which is a very finely poised balance. The watch now carries 8.0, the middle of three that Rolex measured (`movement.yaml`, assumed). At 20 degrees that is worth 21 s/day against the 15 of this spring
   and the 24 of the one in the watch. At 150 it is 7.8 against 5.1. Only near 220, where a heavy spot does nothing, does the spring have the last word.

**Where the factor of two comes from.** `analysis/edge_prediction_hand.py` multiplies both parts by one half. For the stud's part that is right. For the
collet's part Haag's U already holds it: his formula 42 has no half. We checked by integrating the motion in time, with no averaging
formula, and got U to four figures. The same slip explains most of the spread in point 2: the pencil sum with its half gives crossings at 111, 157 and
none, without it 135, 160 and 187. The prediction stands above as it was written.

**Why the outer curve does not help.** Haag warned of this first. On p. 158 of the 1930 paper, for a cylindrical spring with a Phillips curve at each end: "On voit que l'amélioration apportée par les courbes
terminales est beaucoup moins importante en ce qui concerne l'influence de la pesanteur qu'en ce qui concerne l'isochronisme." (One sees that the improvement brought by the end curves is much smaller for the influence of gravity than for
isochronism.) In his example the curves take the difference between opposite positions from 124 to 16.6 s/day, and he ends, p. 159: "le spiral cylindrique ne doit jamais être utilisé en position verticale". The reason, in our words:
Phillips's condition removes the side push at the stud. It does not remove the weight of the outer coil and of the curve itself, which still turn a little as the spring winds. His formula 98 has such a leftover for a flat spring with one outer curve, and his
formula 43 gives our 2.5 without knowing about the solver. What we add is a number for a flat spring, and its sign: with an outer curve alone the stud's part goes up, from 1.9 to 2.5.

**An inner curve is what helps**, as the Grossmanns, Komaki and Patek Philippe said before us. With a Phillips curve at the collet the largest effect at 20 degrees drops from 15 to about 5 s/day, and
at 220 from 3.8 to 1.2. What we add is what is left: mostly the stud's part, which no inner curve touches.

**Checks**

| Check | Asked | Got |
|---|---|---|
| Double gravity doubles the answer | yes | to 0.5 percent |
| Halve the elements, 200 to 400 | no zero moves more than 1 degree | 0.10 degrees |
| Torque at the collet is the slope of the total energy | equal | to 1 part in 100 million of the weight's torque |
| Averaging formula against the exact free period | not asked | 0.02 s/day |
| Haag's U table, p. 172 | his values | worst gap 0.004 |
| Haag's example, p. 162 and 163 | 60 pi mm, 2.85 s/day | 188.52 mm, 2.89 s/day |
| Haag 43 against the bent spring, plain | not asked | 0.6 to 0.7 s/day at every swing; zeros 134, 158, 185 and 300 against 141, 162, 182 and 304 |
| Haag 43 against the bent spring, outer curve | not asked | 0.1 s/day from 150 up, 0.35 at 20; zeros within 2.2 degrees |

The element check failed at first: 200 elements moved a zero by 2.5 degrees, and a badly drawn inner curve gave a false 36 s/day. Each arc missed the end point of
the true spiral by a little, which pushed the whole spring sideways. The solver now carries that miss along. The table is from after the repair.

**What this cannot say yet.** Nobody has held it against a watch. The outside curves of Komaki and Patek listed above have not been run, and Patek's 3.2, 1.1 and 0.6 s/day at 250 degrees are now the
nearest test we know of: same kind of spring, other people's solver, sag left out.

## Run D: is there an end curve that silences the stud?

The question came out of runs A and B: is there an outer end curve, or an angle between collet and stud, for which the stud's constant part
vanishes, so that all hanging positions share one crossing and a heavy spot on the balance can finish the job?

### Prediction for run D

Written by the physicist at 2026-12-24 02:38 UTC, before any search. What I had already seen: runs A and B above, and a first run C, in which the index pins
alone brought the eight directions within 1.1 s/day of each other at 190 degrees. The old hand holds an answer from the literature that I have not read.
The reasoning is pencil work on Haag's formula 43. Near the stud, a piece of wire counts in proportion to its distance from the stud, measured along the wire. The
stud's part is therefore the first moment of the outer wire about the staff, weighted by that distance. That is one vector, so it takes **two
conditions** to make it vanish, and a curve has more freedom than that. Phillips's condition is the same moment without the weight, so it cannot do the job except by luck.

1. **Yes, such curves exist.** An overcoil of two arcs can meet Phillips's two conditions and these two at once. It is long: the wire
   turns through **more than 400 degrees** between the last coil and the stud.
2. **It can even be done flat, without an overcoil.** For a body of radius R and an outer arc about the staff of radius R', the pencil sum vanishes when the arc is about
   **1.2 turns long and R' is about 1.07 R**. That is ETA's dogleg moved back by a whole turn. An arc that long at one radius would run into itself, so
   the real one has to climb a little, and the numbers will shift.
3. **The angle between collet and stud alone cannot do it.** It turns the collet's part against the stud's part and leaves the size of the stud's part alone, within
   a tenth.
4. In the bent rod the stud's part falls from 1.9 s/day to **under 0.2**, and the eight directions all cross within **3 degrees** of each other, at
   164 give or take 3.
5. **The heavy spot does not finish the job. It only moves the crossing.** At 219.6 degrees a heavy spot does nothing, so the collet's 3.5 s/day there cannot be
   touched. About **9.5 microgram centimetre** on the right side moves the shared crossing to 270 degrees. The eight directions are then about 2.4 s/day apart at 250
   and at 290.

It counts as a no if no curve brings the stud's part under 0.2 s/day, or if the only ones that do have coils that touch or cross in one plane within 300 degrees of swing.
What I am least sure of: point 2, because the pencil sum ignores the pitch of the coils, and point 4, because it is first order.

### Second prediction for run D: do not silence the stud, use it

Written by the physicist at 2026-12-24 02:40 UTC, still before any search, but **after** reading the old hand's answer. Haag had a neighbouring idea in 1930 (sections 54 and
55, p. 168 and 169, read by the old hand): turn the stud's part until it lies along the collet's. My point 3 above overlooked that. If the two lie on one line
they cancel at one swing for every direction at once, and the angle between the ends can arrange it. I leave point 3 as I wrote it. It will count as a miss.

The next step is ours as far as we know, and we have not searched for it yet. With the stud's part, the collet's part and the heavy spot all on one line, there are two sizes to
choose, so the lines can be made to touch instead of cross: no error at the working swing and no slope there either. From the same pencil sum:

- Angle alone, plain spiral with its 1.9 s/day: all eight directions cross together near **186 and 297 degrees**.
- To hold the lines together round **270 degrees**: a stud's part of **7.2 s/day**, almost four times what a plain spring has, and a spot of about **12 microgram centimetre**. The
  worst direction is then 0.5 s/day off at 250 and at 290, and about 2 at 230 and 310.
- To hold them together round **220 degrees**: a stud's part of **3.6 s/day** and a spot of about **2.4 microgram centimetre** against the collet's part. Worst direction 0.2 s/day off at 200 and 240, 0.9 at 180 and 260.
- An outer curve can be drawn that gives the stud's part any size and direction up to 7 s/day. That is the part I am least sure of.

### What came out of run D

Run 2026-12-24, after both predictions were committed (e31e81f, 88e4411). `node analysis/edge_run_d.mjs`, about nine minutes on a crowded machine, writes `build/edge_d.json` for the spring the predictions were written for.
With `own` behind it the same for the coils of the watch's own spring, 13.3 turns and 0.20 mm high, into `build/edge_d_own.json`. Everything is computed, spring alone: no pins, no escapement. Nobody has bent such a wire.

**The answer. Yes: an outer curve that silences the stud exists, and it can be drawn.** Two arcs, 1.074 / R over 3.36 R and then 1.506 / R over 2.88 R, lifted over the coils. It winds inward through **455 degrees** and ends at
0.60 of the coil's radius, where the stud would have to stand. It meets Phillips's two conditions as well. The stud's part falls from 1.9 s/day to **under 0.09** at every swing from 100 to 300, and all eight hanging directions cross
at **164.1 degrees**, within 0.2 degrees of each other. For the watch's own coils the same shape does it: from 2.9 to under 0.09, crossings from 163 to 166. The curve never comes nearer to itself than 0.68 mm up to 300 degrees of swing.

**But silencing the stud is not the best use of it.** With the stud silent the collet's part is left alone, and it is near its largest where a watch runs. Turning the two ends until they pull along one line does more, needs no
curve at all, and is Haag's idea of 1930. Worst hanging direction, s/day, balance in poise:

| swing | 180 | 220 | 250 | 270 | 290 | 310 |
|---|---|---|---|---|---|---|
| Early spring, stud silenced by the overcoil | 1.44 | 3.55 | 3.67 | 3.14 | 2.26 | 1.17 |
| Early spring, plain, ends 90 degrees apart (13.25 turns) | 0.49 | 1.57 | 1.66 | 1.12 | 0.26 | 0.84 |
| Early spring, plain, ends 271 degrees apart (13.75 turns) | 3.38 | 5.47 | 5.60 | 5.08 | 4.21 | 3.13 |
| Watch's own coils, stud silenced by the overcoil | 2.09 | 5.14 | 5.30 | 4.54 | 3.27 | 1.69 |
| Watch's own coils, plain, ends 90 degrees apart (13.25 turns) | 0.82 | 2.17 | 2.29 | 1.51 | 0.28 | 1.33 |

ETA draws the ends 108 degrees apart. That is close to the good place for a plain spiral. ETA's spring also has a dogleg and two pins, which this table leaves out, so we do not say that ETA chose it for this reason.

**Against the first prediction**

1. *An overcoil of two arcs can do it, and turns through more than 400 degrees.* **Hit.** 455.
2. *It can be done flat, with an arc of about 1.2 turns at 1.07 R.* **Miss.** The nearest flat shapes start at 1.28 to 1.29 R and run 1.57 to 1.59 turns. They silence the stud at one swing only and leave 0.25 to 0.5 s/day at the others,
   and their coils touch at a swing of 93, 200 or 300 degrees, depending on how fast the arc climbs. By the rule I set beforehand that is a no for flat springs. For the watch's own coils
   only one of the three climbs gave a shape at all, and it touches at 182.
3. *The angle alone cannot do it.* **Miss**, as I said in the second prediction. The size of the stud's part stays, that much is right. The conclusion was wrong.
4. *Under 0.2 s/day, and eight directions within 3 degrees of each other at 164 give or take 3.* **Hit.** Under 0.09, within 0.2 degrees, at 164.1.
5. *A heavy spot only moves the crossing: about 9.5 microgram centimetre for 270, and 2.4 s/day apart at 250 and 290.* **Hit.** 9.6, then 2.7 apart at 250 and 2.4 at 290.

**Against the second prediction**

- *Angle alone: all cross near 186 and 297.* **Hit for the first, half for the second.** 186.6 for all of them. The second crossings are spread from 292 to 310, though the worst direction is only 0.26 s/day off at 290.
- *Held together round 270: a stud's part of 7.2, a spot of about 12, worst direction 0.5 off at 250 and 290, about 2 at 230 and 310.* **The sum is a hit:** 7.0 to 7.5, a spot of 11.3 to 11.6, 0.44 to 0.54 off, then 2.1 and 1.6 to 1.7.
- *Held together round 220: 3.6, a spot of about 2.4 against the collet's part, 0.2 off at 200 and 240, 0.9 at 180 and 260.* **Close:** 3.5 to 3.6, a spot of 2.2 to 2.6, 0.2 to 0.5 off at 200, 0.2 at 240, 0.9 to 1.5 at 180.
- *An outer curve can be drawn that gives the stud's part any size up to 7.* **Miss.** The size can be had, the drawing cannot. For 270 all three curves we found cross themselves. For 220 three of four do. The fourth passes itself with
  0.02 mm to spare at rest and runs into itself before 200 degrees of swing. A wire that also climbs as it goes round could get past itself. We have not computed one.

So the lines can be made to touch and stay together on paper, and we know of no flat overcoil that does it. We tried about 150 random starts for each case, two arcs only. That is a search, not a proof.

**Checks.** Every shape was found with the wire unloaded, from the slope of its centre of gravity, then bent again under real gravity in four directions and timed exactly. The two agree to 0.04 s/day for the overcoils and the plain spirals of the
early spring, 0.08 for the watch's own, and 0.19 at worst for the flat shapes, whose coils touch. The first-order shape, whose four numbers are off by up to 1 percent, still leaves only 0.09 s/day (0.15 for the watch's own), so the overcoil does not have to be bent to a hair.
My first search for the last two cases started from one curve in four directions and found nothing. That was the search, not the spring.

**What is ours.** The angle is Haag's. Leaving a heavy spot on purpose is in EP 3 433 680. An outer curve that meets the stud's own condition we have not found in print: the old hand looked and found nobody, which is not proof that it is new. Haag himself warned
that end curves help far less against gravity than for isochronism (1930, p. 158, read by our reviewer, `faults.md`, F13). The table above says the same.

## Run E: the silent stud, fitted to the watch

Three springs in the running watch, same balance, each retimed: as ETA draws it (13.3 coils, index pins with 0.011 mm of play); the same with whole coils counted to the pins; and the overcoil of run D on the watch's own coils, stud where the curve ends, no
index pins. Escapement, air and pivots on, balance in poise, train without ripple. Each swing is held by the torque it needs, lying and in the eight hanging directions.

### Prediction for run E

Written by the physicist at 2026-12-24 04:34 UTC, before the silent stud was put in a watch with an escapement. **Already seen:** ETA's spring in run C at other swings, both parts of the weight in run D, the lying watch taken apart in
`analysis/hairspring_regleur.md`. So the first column of numbers is nearly a reading; the other two are sums by hand.

| s/day | swing | as ETA draws it | whole coils at the pins | silent stud |
|---|---|---|---|---|
| lying, against the same watch lying at 300 | 150 | -24 | -18 | -8 |
| | 200 | -10 | -5 | -4 |
| | 250 | -4 | -1.5 | -1.6 |
| mean of eight hanging, less lying at the same swing | 150 | -6 | -6 | -6 |
| | 200 | -4.4 | -4.4 | -4.4 |
| | 250 | -3 | -3 | -3 |
| | 300 | -2 | -2 | -2 |
| largest difference between two hanging directions | 150 | 10 | 10 | **4.5** |
| | 200 | 3 | 4 | **8** |
| | 250 | 4.8 | 6 | **10.6** |
| | 300 | 2.4 | 3 | **5** |

1. **The silent stud makes this watch worse where it runs.** From 200 degrees up its hanging directions lie about twice as far apart as with ETA's spring, because ETA's stud pulls against the collet and hides part of it. Only at 150 is it better.
2. It is the best of the three lying: no pins, and Phillips's conditions met, so what is left is the escapement.
3. Hanging against lying at one and the same swing does not depend on the spring, within 1 s/day. It is the escapement, which needs more torque to hold a swing when the pivots rub on their sides.
4. All opposite pairs with the silent stud cross within 5 degrees of 164.
5. With the poise error the watch carries (8 microgram centimetre) all three differ by 3 to 6 s/day more between 200 and 300, and by about 16 more at 150, so nobody would see the difference at 150 without poising in motion first.

What I am least sure of: the lying column of the silent stud, where I take the spring's own share as nothing, give or take 1.5.

**Patek's printed case** (WO 2014/072781, silicon, spread of the hanging positions at 250 degrees: 3.2 s/day with an inner radius of 0.565 mm, 1.1 with 0.300, 0.6 with 0.300 and an inner curve). The first two were **run before this was written**, so they
are not predictions: ours gives 1.7 to 2.4 and 0.4 to 0.6, by how the watch is turned. The third has not been run. I expect the inner curve to take away the collet's part and leave the stud's, **0.3 s/day, give or take 0.1**, against their 0.6. A miss by half,
like the other two. Their pitch is not printed (0.0868 mm assumed, from their other patent), and their stiffened outer coil is left out.

### What came out of run E

2026-12-24. `node analysis/edge_run_e.mjs`, five minutes, writes `build/edge_e.json`. The springs are in `engine/springs.js`. In s/day, all computed:

| | swing | as ETA draws it | whole coils at the pins | silent stud |
|---|---|---|---|---|
| lying, against the same watch lying at 300 | 150 | -22.6 | -12.3 | -6.0 |
| | 200 | -9.0 | -0.1 | -2.9 |
| | 250 | -3.3 | +1.0 | -1.1 |
| mean of eight hanging, less lying at the same swing | 150 | -8.5 | -8.5 | -8.9 |
| | 200 | -4.8 | -4.8 | -5.0 |
| | 250 | -3.1 | -3.1 | -3.2 |
| | 300 | -2.0 | -2.0 | -2.2 |
| largest difference between two hanging directions | 150 | 9.8 | 8.3 | **3.9** |
| | 200 | **2.7** | 6.8 | 8.1 |
| | 250 | **4.8** | 9.1 | 10.5 |
| | 300 | **1.7** | 5.7 | 5.0 |
| left to itself, fully wound: lying less four standing | | +6.4 | +3.9 | +3.6 |
| the same, four standing positions within | | 2.0 | 7.0 | 8.1 |
| left to itself after 24 h: lying less four standing | | +6.4 | +2.1 | +4.4 |
| the same, four standing positions within | | 4.5 | 9.0 | 10.5 |

1. *The silent stud makes this watch worse where it runs.* **Hit**, and the four numbers with it: said 4.5, 8, 10.6, 5, came 3.9, 8.1, 10.5, 5.0. It is worse than I said, two to three times ETA's spread and not "about twice".
2. *It is the best of the three lying.* **Half.** At 150 it is, by a factor of two. From 200 to 300 whole coils at the pins do better, 1.1 against 2.9: there the pins make the spring gain at small swings by about what the escapement loses. My numbers for the silent
   stud were within 2.0, for ETA's spring within 1.4. For whole coils they were **a miss**, 2.5 to 5.7 off, always on the losing side.
3. *Hanging against lying does not depend on the spring, within 1.* **Hit:** within 0.4. The size at 150 is a **miss**: 8.5 to 8.9, and I had said 6.
4. *All opposite pairs with the silent stud cross within 5 degrees of 164.* **Hit:** 165 to 166, on straight lines between four swings.
5. *With the poise error 3 to 6 more between 200 and 300, about 16 more at 150.* **Miss.** It is 9 to 16 more at 150, and between 200 and 300 anything from 4.9 less to 4.1 more. I had added two sizes where two directions add. What I drew from it holds:
   at 150 the three springs show 21, 19 and 18 with the spot at the jewel, and nobody could tell them apart.

**The miss worth keeping is the one in the last block, whole coils.** I had said 4, 6 and 3; it came out at 6.8, 9.1 and 5.7. The shares have the same size as in ETA's spring (`build/edge_bench.json`: stud 3.0, collet 5.4 and 5.5 at 250). What changes is the angle between
them. With ETA's 13.3 coils the two pull 169 degrees apart from a swing of 164 up, so nearly against each other. Take out 48.5 degrees of wire and it is 123. So the regleurs' rule, whole coils counted to the pins, buys the lying watch its even rate and pays
for it on the wall. ETA's page does not say why 13.3 was chosen, and we do not claim to know.

**So nobody should fit the silent stud to this watch as it is.** It is a clean experiment, not a cure. It would be a cure only together with a curve at the inner end that silences the collet too.

**Contact.** Out to 300 degrees the flat coils keep 127 um from each other and the lifted curve 755 um from itself. The solver sees the spring from above, so it takes the lifted curve and the coils under it for touching; the script looks at the two planes one by one.
What the lift does to the wire between them is not in the model.

**Is there room for it? No, 23 hundredths of a millimetre are missing.** The lifted wire needs 0.40 mm over the flat coils: 0.10 of air, 0.20 of wire, 0.10 of air (the airs are assumed). The underside of the balance cock leaves 0.17. Even with no air at all it would be 3 hundredths
short, as the wire alone is 0.20 high. The index pins, the shock setting and the stud holder are not in the way (0.49 mm and more), only the cock is. Outside a radius of 3.3 mm the cock is thick enough to sink those 0.23 into it. Inside 3.1 mm that would leave 0.09 mm to carry the shock setting, and the
curve has to go in to 2.22 mm. So the ring of the cock and all that stands on it would have to go up by a quarter of a millimetre. That is why there is no `variants/silent-stud.yaml`. The height of the cock's underside is our own choice, not a printed size, so a real cock may have more room or less.
