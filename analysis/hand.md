# The governing numbers, by hand

Written by `analysis/second_code/hand.py` from `movement.yaml`, so the sums follow the file. Run it again after any change.
Every input carries its label: published, measured, computed or assumed. SI units inside, bench units in the results.
The author had not read `engine/` when this was written.

## Inputs that are not in movement.yaml

| input | value | why |
|---|---|---|
| mu_pivot | 0.12  | assumed, balance pivots, steel on ruby with 9010; same as the stones |
| pivot_end_radius | 0.15 mm | assumed, dome on the end of a balance pivot |
| pivot_flat_radius | 0.035 mm | assumed, polished flat most watchmakers leave on the end, about 2/3 of the pivot |
| brass_density | 8500.0 kg/m3 | handbook value, for the rim |
| rim_share | 0.93  | assumed, share of the inertia that sits in the rim, the rest in arms, staff and roller |
| barrel_tooth_width | 0.4 mm | assumed, thickness of the barrel's toothed edge |
| ogive_factor | 2.0  | assumed, radius of the wheel tooth's rounded flank in modules, as in BS 978 type teeth |
| E_brass | 105.0 GPa | handbook value |
| E_steel | 210.0 GPa | handbook value |
| E_ruby | 400.0 GPa | handbook value for corundum, 380 to 420 |
| air_density | 1.2 kg/m3 | dry air, 20 C, 1013 hPa |
| air_viscosity | 1.81e-05 Pa s | air at 20 C |

## 1. Train and beat

| quantity | sum | result |
|---|---|---|
| hours for one barrel turn | 88/12 (centre wheel turns once an hour) | **7.333** h |
| centre to fourth | 80/10 x 60/8 | **60** (60 = seconds hand) |
| barrel to escape wheel | 7.333 x 8 x 7.5 x 10 | **4400**  |
| beats an hour | 60 x 10 x 2 x 15 | **18000** 1/h |
| angular frequency of the balance | 2 pi x 2.5 Hz | **15.71** rad/s |

## 2. Barrel to escape wheel

| quantity | sum | result |
|---|---|---|
| turns the spring can give | coils wound 21.78 minus coils against the wall 13.91, from length x thickness = 89.1 mm2 | **7.86** turns |
| so it runs at most | 7.86 x 7.333 h | **57.7** h (published minimum 46) |
| bending stress in the mainspring at that torque | 6 M / (b h^2), elastic | **2.81e+03** MPa (a plastic section reads 2/3 of this) |
| fall of torque per barrel turn | (19.13 - 15.40) / (3.27 - 0.5) turns | **1.35** N mm/turn |
| energy given in the published reserve | 2 pi x 6.27 turns x mean of 19.8 and 11.4 N mm (straight line, assumed) | **0.614** J |
| mean power leaving the barrel | energy / reserve | **3.71** uW |
| train efficiency | each mesh loses mu pi (1/z1 + 1/z2) at the teeth (mu 0.2) and mu r_pivot/r_pinion at the pivots (mu 0.11, radii from train_pivots and the arbor positions): 0.893 x 0.911 x 0.884 x 0.881 | **0.634**  |
| the lever pushing the train back, over the train pushing on | same friction, turned round: product of (1 + loss) / (1 - loss) over the meshes. Added on 2026-12-24 after the comparison with the live engine asked for it | **2.37**  |
| escape torque, half a turn down, no loss | 19.13 N mm / 4400 | **4.348e-06** N m |
| escape torque with that train | x 0.634 | **2.756e-06** N m |
| work per beat at the escape wheel, no loss | x 12 deg | **0.9106** uJ |
| work per beat with that train |  | **0.5771** uJ |

## 3. What the balance needs

| quantity | sum | result |
|---|---|---|
| hairspring stiffness k | I w^2 = 63 mg cm2 [published] x 15.708^2 | **1.554e-06** N m/rad |
| the same in CGS | k x 1e7 | **15.54** dyn cm/rad |
| balance energy at 300 deg | k A^2 / 2 | **21.31** uJ |
| Q x lever efficiency at 300 deg | pi E300 / (work per beat with train loss) | **116**  |
| Q if the lever passes 25% | 116.0 / 0.25 | **464**  |
| Q if the lever passes 30% | 116.0 / 0.3 | **387**  |
| Q if the lever passes 35% | 116.0 / 0.35 | **331**  |
| Q if the lever passes 40% | 116.0 / 0.4 | **290**  |
| Q x efficiency at ETA's upper limit, 320 deg | same sum at 320 deg | **132**  |

**Is that Q believable? Only just.** At ETA's highest torque and highest amplitude the watch needs Q x efficiency = 132. With Q = 300 the lever must pass 44%,
with Q = 200 it must pass 66%. Published lever efficiencies (25% to 50%) allow the first and not the second; escapement2.py, which leaves out
the lever's own pivots, oil drag and worn corners, gives 44% (and gave 49% before it knew that the train pushes back harder than it pushes on). A train better than 63% asks for less of both.

Sources for Q. "The quality factor of classical balance spring oscillators barely surpasses 200" (Thalmann, Kahrobaiyan, Vardi, Henein, Flexure Pivot
Oscillator With Intrinsically Tuned Isochronism, J. Mech. Design 142, 075001, 2020, p. 1). Without air "it was increased from 300 to 450 for a balance and
hairspring in 99.8% vacuum" (Thalmann and Henein, Design of a Flexure Rotational Time Base With Varying Inertia, J. Mech. Design, 2021, footnote 3, which
quotes a Cartier press release of 2012). SJX, Quantifying Performance and Trade-Offs in Movement Design, 2020, takes 200 standing and 300 lying flat, and found
published lever efficiencies from 25% to 50%.

**What was predicted and what was not.** On 2026-12-24, with `balance.inertia` still 16 mg cm2, this sum gave Q = 50 and a wanted inertia of
45 to 63 mg cm2 (assumed: Q = 200, lever 25 to 35%, train 85%, 300 deg). It was sent before its author had read the 1981 Unitas sheet,
which prints 63. But it stood on two wrong inputs: a guessed barrel of 78 teeth, and a torque of 21.08 N mm that ETA corrected to 19.13 in 2012.
With both put right the same sum, same assumptions, gives 36 to 51, and 63 lies above that range. So the sum killed 16 fairly, but it did not find 63.
The guess that was off is the lever: escapement2.py gives a clean lever at friction 0.12 44%, not 25 to 35%, and with that Q = 200 asks for
48 mg cm2 with the train efficiency above. That was worked out after 63 was known, so it explains and does not predict.
Read the other way, the published 63 fixes only the product above: Q and lever efficiency together, not either alone.
A second watch makes 63 plausible: the Minerva 16.29 (18000, balance 14.5 mm) is listed at 59 mg cm2
(masterhorologer.com, 2021, seen in a search excerpt, not on the maker's page).

## 4. Hairspring

| quantity | sum | result |
|---|---|---|
| active length | 2 pi x 13.3 x mean radius 2.215 mm | **185.1** mm |
| thickness that gives k | (12 k L / (E h))^(1/3) | **0.04496** mm |
| one micron of thickness is worth | 86400 x 3/2 x (1 um / e) | **2.88e+03** s/day |
| one hundredth of a millimetre of active length | 86400 x 1/2 x (0.01 / L) | **2.33** s/day |
| spring mass | density x L x h x e | **13.3** mg |
| bending stress at 300 deg | E e A / (2 L) | **121** MPa |
| gap between coils at rest | pitch minus thickness | **0.183** mm |

## 5. One tick, and the speed of things

| quantity | sum | result |
|---|---|---|
| peak speed of the balance at 300 deg | A w | **82.25** rad/s |
| peak rim speed | x 7.00 mm | **0.576** m/s |
| time to cross the 44 deg lift at 300 deg | (2/w) asin(22/300) | **9.35** ms |
| the same at 270 deg |  | **10.4** ms |
| the same at 180 deg |  | **15.6** ms |

We had started from a tick of five thousandths of a second. For this watch the lift takes about nine: a 5 ms crossing would need 560 deg of amplitude.

## 6. Loads at the balance pivots

| quantity | sum | result |
|---|---|---|
| weight on the lower cap jewel | 199 mg [measured] x 9.81 | **1.95** mN |
| contact radius of a domed end | (3 W R / 4 E*)^(1/3) | **1.13** um |
| Hertz peak pressure, domed end | 3 W / (2 pi a^2) | **724** MPa |
| mean pressure on a polished flat instead | W / (pi r^2) | **0.507** MPa |
| friction torque lying, flat end | 2/3 mu W r | **5.47** nN m |
| friction torque lying, domed end | 3 pi/16 mu W a | **0.157** nN m |
| friction torque standing | mu W r_pivot | **12.9** nN m |

## 7. Air

| quantity | sum | result |
|---|---|---|
| radial width of the rim that gives the inertia | 0.93 I / (2 pi rho h r^3), h = 0.68 mm [measured] | **0.528** mm |
| Reynolds number on the rim height | U h / nu | **26**  |
| Reynolds number of the disc | A w R^2 / nu | **267**  |
| oscillating (Stokes) layer | sqrt(2 nu / w) | **1.39** mm |
| layer at full speed (rotating disc) | sqrt(nu / (A w)) | **0.428** mm |
| loss per beat, thin Stokes layer all round the rim | (mu/delta) U^2 x wetted area x half a beat | **0.041** uJ |
| loss per beat, von Karman disc layer | 0.616 rho r sqrt(nu Omega^3) x U x area x 0.458 beat | **0.0748** uJ |
| the same sum as a torque, turning steadily at 100 rad/s | 0.616 rho r^2 sqrt(nu 100^3) x area | **1.33e-08** N m |
| Q from air alone, the larger of the two | pi E300 / loss | **895**  |

Outside check: Q going from 300 to 450 when the air is pumped out means air alone is worth 1/(1/300 - 1/450) = 900 for that (different) watch.
The rim is thin beside the layer (1.4 mm), so the flat plate sum reads low, and the arms, the spring and the near plate are left out.

## 8. Where the energy goes at 300 degrees, per beat

| quantity | sum | result |
|---|---|---|
| supply, lever at 30% | 0.30 x work per beat | **0.173** uJ |
| air | above | **0.0748** uJ |
| pivot end, lying | flat end torque x 600 deg | **0.0572** uJ |
| pivot sides, standing | standing torque x 600 deg | **0.135** uJ |
| Q lying by this budget | pi E300 / (air + end) | **507**  |
| Q standing by this budget | pi E300 / (air + sides) | **319**  |
| amplitude lying, full wind | supply = air + friction, lever 25 to 35% | **315 to 375** deg (ETA: at most 320) |
| amplitude standing, after 24 h | supply = air + friction, lever 25 to 35% | **199 to 253** deg (ETA: at least 180) |

**This budget does not close.** The losses counted here are too small: they give more amplitude lying flat than ETA allows, and a Q above the published
values. At 300 deg a Q of 300 loses 0.223 uJ a beat, and air plus pivot end add to 0.132. Either the lever passes less than 25%,
or there is loss not counted: near walls, arms and spring in the air, pivot sides rubbing while lying flat, more friction than 0.12, oil, the spring metal.
A model that reaches 300 deg does so by choosing one of these. It must say which.

### The same budget with a measured balance

Opened on 2026-12-24 after the predictions in rate2.json had been committed (13b8424). Naperkoski (Virginia Tech, 2022, printed p. 69, Table 6) filmed the balance of a
real 6497-1 running down without its spring: `validation/outside/spin_down_6497.csv`. The balance lay with its dial side down (PDF p. 69 and 70).

| quantity | sum | result |
|---|---|---|
| slowing down per speed, and at rest | straight line through the rows: 0.0407 /s x speed + 0.392 rad/s2 | **0.0407** 1/s |
| friction torque that remains at rest | I x 0.392 | **2.47** nN m (flat pivot end above: 5.47) |
| loss that grows with speed, at 300 deg | I c1 (A w)^2 x half a beat | **0.173** uJ a beat (air sum above: 0.075) |
| Q lying flat at 300 deg from the measurement | pi E300 / (both losses) | **336**  |
| share of the barrel's work that may reach the balance at ETA's 320 deg | losses at 320 / work per beat without loss | **24.7** % |
| which leaves the lever | divided by the train's 0.634 | **38.9** % |

**Said in the open: the thin layer sum catches 43% of the loss that grows with speed, and misses 57%.** That balance turned without hairspring and without lever, so
the missing part is neither spring metal nor lever, and oil sheared in the pivots is a fiftieth of it. It is air.
**Found since, by calculation:** air2.py solves the air round the ring. At 100 rad/s the ring in the open takes 18.3, with the plate and cock beside it 22.9,
with the three arms 26.5e-9 N m, against 25.6 measured: 104%. At 60 and 20 rad/s it is 95% and 86%. I had predicted 70%, 55 to 90, and was too low.
What is still short below 60 rad/s does not fade with speed, about 3 nN m, so it is rubbing at the pivot end and not air.
A second solver by another worker (`analysis/air`) agrees within a few percent, both steady and swinging: 2.66e-10 N m s here for the watch at 270 deg, 2.67e-10 there.


| quantity | sum | result |
|---|---|---|
| what a timing machine prints, over the true swing | it takes 11.20 ms (first knock to the loudest, escapement2.py at 270 deg) for 44 deg | **0.927**  |
| true swing when it prints ETA's 320 deg | 320 / 0.927 | **345** deg |
| share the lever must then pass | losses at that swing / work per beat / train | **44.9** % |

So with the measured loss a lever that passes 39% to 45% reaches ETA's limit, near the 36, 40 and 43% others state (`validation/outside/losses.csv`).
escapement2.py gives 44% at friction 0.12. With a measured balance the budget closes, and no friction above 0.12 is needed for it.

## 9. Barrel tooth on centre pinion

| quantity | sum | result |
|---|---|---|
| module | 2 x 9.493 mm / 100 [centre distance measured, validation/outside/arbor_positions.csv] | **0.1899** mm |
| tooth force, half a turn down | torque / 8.353 mm | **2.29** N |
| Hertz line pressure | sqrt(F E* / (pi b R)), radial pinion flank | **613** MPa |

Hard brass begins to yield below the surface at about 1.7 times its yield strength, near 700 to 800 MPa. The width and the flank radius are assumed, so read this as: close to the limit, one tooth pair carrying everything.

## 10. What moves the rate

A small torque -P sin(theta - g) from gravity shifts the rate by 86400 (P/k) J1(A)/A x cos(g): the first harmonic of the disturbance over the first harmonic of the spring.

| quantity | sum | result |
|---|---|---|
| 1 ug cm of poise error at 180 deg | 86400 x 6.31e-05 x J1(3.142)/3.142 | **0.494** s/day, largest position |
| 1 ug cm of poise error at 220 deg | 86400 x 6.31e-05 x J1(3.840)/3.840 | **-0.00458** s/day, largest position |
| 1 ug cm of poise error at 270 deg | 86400 x 6.31e-05 x J1(4.712)/4.712 | **-0.326** s/day, largest position |
| 1 ug cm of poise error at 300 deg | 86400 x 6.31e-05 x J1(5.236)/5.236 | **-0.359** s/day, largest position |
| offset of the centre of mass that the file's poise error means | 8 ug cm / 199 mg | **402** nm |
| spring's own weight, ideal spiral, as a poise error | m_s r_i^2 / L (only the inner end turns) | **3.52** ug cm |
| which at 180 deg is worth | as above | **1.74** s/day, largest position |
| which at 300 deg is worth | as above | **-1.26** s/day, largest position |
| 1 C, per 1e-6/C left uncancelled in the alloy | 86400 x 1/2 x 1e-6, of (dE/E + 3 a_spring - 2 a_balance) | **0.0432** s/day/C |
| 1 C, plain steel spring on a brass balance | 43200 x (-240 + 3x11.5 - 2x19) e-6 | **-10.5** s/day/C |
| air dragged round with the balance | Stokes layer: (mu/delta) A r^2 / w | **0.0386** mg cm2 |
| 1 hPa more pressure | -86400 x 1/2 x dI/I x 1/2 x 1/1013 | **-0.0131** s/day/hPa |

Outside checks. Pressure: US patent 11347187 gives "0.01 to 0.02 seconds per day and per mm Hg", that is 0.0075 to 0.015 s/day per hPa, and adds that a larger
balance feels it less. Temperature: Nivarox grade 1 is said to stay within 0.5 s/day/C (forum and retail pages only); no figure for grade 2 was found.

## 11. Rows in movement.yaml that these sums turned down

First guesses of 2026-12-24 01:44, all since replaced: balance 16 mg cm2 (now 63); escape wheel 0.05 mg cm2, which is half a milligram of steel at the rim
(now 0.42; a quarter of a full disc of 32 mg gives 0.44); lever 0.10 (now 0.47); poise error 0.4 ug cm, a centre of mass 26 nm off the axis
(now 8.0, which is 0.402 um); hairspring 0.035 mm thick (the sum above asks 0.045, the drawing shows 0.044).

Still open: no row in movement.yaml says what the balance loses to air, oil and its pivots, though that number sets the amplitude (section 8).
