# Layout: what stands where, and which file makes it

mm, movement frame, z = 0 on the bridge side of the plate, z up out of the back, crown at +x, 12 o'clock at -y. Made by `python crew/layout.py` from the measured machine; do not edit by hand.

**The contract.** `ref(id)` in `crew/kit.py` gives each measured part as a closed solid, with every hole, seat, shoulder and clearance already right (100 parts, 4950 pairs cut, no clash). Your version may be denser and finer, but every face that touches or passes a neighbour stays where `ref(id)` has it, within 0.005 mm. New parts must fit in free air inside your own box or in a hole you own.

## Axes

| axis | x | y |
|---|---|---|
| centre | 0.000 | 0.000 |
| third | -6.287 | 2.374 |
| fourth | -10.249 | 0.000 |
| escape | -10.679 | -4.398 |
| barrel | 4.493 | 8.369 |
| crown_wheel | 11.150 | 0.000 |
| minute_wheel | 2.474 | -4.465 |
| setting_wheel_1 | 9.982 | 0.000 |
| setting_wheel_2 | 7.657 | -2.490 |
| click | -2.812 | 12.308 |
| pallet | -7.980 | -6.811 |
| balance | -4.290 | -10.110 |
| stem | runs along +x at y 0, z -0.400 | |

## Heights

| what | mm |
|---|---|
| plate thickness | 2.250 |
| flange height | 0.500 |
| band height | 1.250 |
| bridge thickness | 1.950 |
| train jewel low | -1.650 |
| train jewel high | 1.350 |
| centre jewel high | 1.300 |
| centre jewel low | -0.700 |
| ratchet floor | 1.350 |
| crown wheel floor | 0.910 |
| barrel floor | -1.800 |
| balance seat | -0.465 |
| pallet bridge seat | -0.916 |
| pallet bridge thickness | 0.700 |
| pallet bridge relief | 0.350 |
| balance rim height | 0.680 |
| balance arm thickness | 0.300 |
| balance rim width | 0.534 |
| staff length | 3.570 |
| collet height | 0.420 |
| collet bore | 0.680 |
| collet under spring | 0.180 |
| balance rim bottom | -0.150 |
| pallet low | -1.710 |
| pallet arbor shoulders | 1.200 |
| pallet high | -0.480 |
| roller floor | -1.360 |
| shock lower r | 1.250 |
| balance cap low | -1.800 |
| balance cap high | 1.800 |
| cock ring top | 1.040 |
| click spring turn | 0.000 |
| stem axis | -0.400 |
| jumper seat | -1.790 |
| jumper thickness | 0.380 |
| lever floor | -1.198 |
| setting wheel ring | -1.232 |
| minute wheel ring | -1.350 |
| yoke thickness | 0.550 |
| yoke spring height | 0.500 |

## Teeth

| gear | teeth | module | pitch radius | tip | root |
|---|---|---|---|---|---|
| barrel_teeth | 88 | 0.1900 | 8.359 | 8.669 | 8.061 |
| centre_pinion | 12 | 0.1900 | 1.140 | 1.259 | 0.754 |
| centre_wheel | 80 | 0.1493 | 5.974 | 6.203 | 5.739 |
| third_pinion | 10 | 0.1493 | 0.747 | 0.825 | 0.458 |
| third_wheel | 60 | 0.1358 | 4.075 | 4.267 | 3.862 |
| fourth_pinion | 8 | 0.1358 | 0.543 | 0.615 | 0.297 |
| fourth_wheel | 70 | 0.1148 | 4.017 | 4.172 | 3.837 |
| escape_pinion | 7 | 0.1148 | 0.402 | 0.462 | 0.201 |
| minute_wheel | 36 | 0.2127 | 3.828 | 4.073 | 3.456 |
| cannon_pinion | 12 | 0.2127 | 1.276 | 1.429 | 0.946 |
| hour_wheel | 40 | 0.2042 | 4.084 | 4.318 | 3.726 |
| minute_pinion | 10 | 0.2042 | 1.021 | 1.225 | 0.704 |
| crown_wheel | 35 | 0.2350 | 4.113 | 4.399 | 3.689 |
| ratchet_wheel | 56 | 0.2350 | 6.581 | 6.824 | 6.118 |
| setting_wheel_1 | 16 | 0.2129 | 1.703 | 1.944 | 1.395 |
| setting_wheel_2 | 16 | 0.2129 | 1.703 | 1.944 | 1.395 |

## plate

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| main_plate | -18.618 to +18.602 | -18.602 to +18.602 | -2.250 to +0.000 | fixed | the datum of the movement | two casing screws hold it in the case |
| minute_wheel_post | +2.079 to +2.869 | -4.860 to -4.070 | -2.240 to -0.700 | fixed | plate bore | pressed in the plate |
| yoke_post | +12.689 to +14.089 | -9.057 to -7.657 | -2.230 to -0.550 | fixed | plate bore | pressed in the plate |
| setting_wheel_post_1 | +9.280 to +10.684 | -0.702 to +0.702 | -2.240 to -0.950 | fixed | plate bore | pressed in the plate |
| setting_wheel_post_2 | +6.955 to +8.359 | -3.192 to -1.788 | -1.785 to -0.950 | fixed | plate bore | pressed in the plate |

## barrel_bridge

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| barrel_bridge | -9.780 to +18.151 | -10.458 to +18.151 | -0.000 to +1.950 | fixed | two steady pins | three screws |

## train_bridges

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| train_bridge | -18.148 to -3.599 | -12.126 to +12.097 | +0.000 to +1.950 | fixed | two steady pins | two screws |
| balance_cock | -6.689 to +11.883 | -18.154 to -7.711 | +0.000 to +1.950 | fixed | two steady pins | one screw |
| pallet_bridge | -9.743 to +1.206 | -15.611 to -4.617 | -0.916 to -0.216 | fixed | two steady pins | two screws |

## barrel

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| barrel | -4.176 to +13.162 | -0.300 to +17.038 | -1.790 to +0.487 | barrel | arbor | on the barrel arbor, between plate and barrel bridge |
| barrel_cover | -3.007 to +11.976 | +0.869 to +15.869 | +0.272 to +0.580 | barrel | recess in the drum | snap in the undercut of the drum |
| barrel_arbor | +2.343 to +6.643 | +6.219 to +10.519 | -2.220 to +1.698 | winding | bearings | between plate and barrel bridge |
| mainspring | -2.797 to +11.698 | +1.206 to +15.617 | -1.303 to +0.197 | mainspring | barrel bore | hooked on the arbor, slipping no: hooked in the drum |

## winding

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| ratchet_wheel | -2.325 to +11.310 | +1.552 to +15.187 | +1.380 to +1.880 | winding | square of the barrel arbor | ratchet screw |
| crown_wheel | +6.751 to +15.536 | -4.397 to +4.393 | +0.950 to +1.950 | crown_wheel | crown wheel core | crown wheel screw, left hand thread |
| crown_wheel_core | +9.960 to +12.340 | -1.190 to +1.190 | +0.920 to +1.720 | fixed | boss on the bridge | under the crown wheel screw |
| click | -5.312 to -0.489 | +10.764 to +14.747 | +1.380 to +1.800 | click | boss on the bridge | click screw |
| click_spring | -5.022 to -0.614 | +10.194 to +14.517 | +0.980 to +1.180 | click_spring | round the boss | one end in the bridge, one on the click |

## train

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| centre_wheel | -6.203 to +6.203 | -6.203 to +6.203 | +0.907 to +1.137 | centre |  | riveted on the centre pinion |
| third_wheel | -10.554 to -2.020 | -1.893 to +6.641 | -1.222 to -0.927 | third |  | riveted on the third pinion |
| fourth_wheel | -14.421 to -6.077 | -4.168 to +4.168 | -0.123 to +0.173 | fourth |  | riveted on the fourth pinion |
| centre_pinion | -1.234 to +1.234 | -1.234 to +1.234 | -3.333 to +1.957 | centre | pivots in jewels | runs between two jewels |
| third_pinion | -7.087 to -5.487 | +1.550 to +3.198 | -2.005 to +1.705 | third | pivots in jewels | runs between two jewels |
| fourth_pinion | -10.852 to -9.646 | -0.603 to +0.603 | -2.895 to +1.704 | fourth | pivots in jewels | runs between two jewels |

## escapement

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| escape_wheel | -13.829 to -7.586 | -7.536 to -1.272 | -0.993 to -0.863 | escape | seat on the pinion | riveted on the escape pinion |
| escape_pinion | -11.138 to -10.238 | -4.836 to -3.938 | -1.847 to +1.543 | escape | pivots in jewels | runs between two jewels |
| pallet_fork | -10.104 to -4.537 | -9.965 to -5.130 | -1.038 to -0.818 | lever | arbor seat | pressed on the pallet arbor |
| pallet_stone_entry | -7.802 to -6.463 | -5.843 to -5.033 | -1.097 to -0.757 | lever | slot of the fork | shellac in its slot |
| pallet_stone_exit | -9.995 to -9.529 | -8.658 to -7.266 | -1.097 to -0.757 | lever | slot of the fork | shellac in its slot |
| guard_pin | -5.676 to -4.682 | -9.766 to -8.858 | -1.188 to -0.818 | lever | hole behind the notch | pressed in the fork |
| pallet_arbor | -8.280 to -7.680 | -7.111 to -6.511 | -1.970 to -0.220 | lever | pivots | between two jewels |

## balance

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| balance_wheel | -11.290 to +2.710 | -17.110 to -3.110 | -0.150 to +0.530 | balance | staff seat | riveted on the staff |
| balance_staff | -5.010 to -3.570 | -10.830 to -9.390 | -1.785 to +1.785 | balance | pivots in hole jewels | between two sprung jewel sets |
| roller_table | -5.921 to -2.660 | -11.741 to -8.480 | -1.200 to -0.200 | balance | staff seat | pressed on the staff |
| impulse_jewel | -5.314 to -4.856 | -9.630 to -9.160 | -1.058 to -0.210 | balance | D hole in the table | shellac in the roller table |

## hairspring

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| hairspring | -8.563 to -0.596 | -13.746 to -5.942 | +0.350 to +0.550 | hairspring | between the regulator pins | collet inside, stud outside |
| collet | -4.990 to -3.591 | -10.810 to -9.410 | +0.170 to +0.590 | balance | staff | friction on the staff |
| hairspring_stud | -8.490 to -7.886 | -12.148 to -11.462 | +0.300 to +1.380 | regulator | fork of the stud holder | clipped in the stud holder |
| stud_holder | -8.529 to -1.583 | -12.675 to -7.576 | +1.060 to +1.260 | regulator | groove of the block | spring grip on the Incabloc block |
| regulator_pin_holder | -8.679 to -1.730 | -12.677 to -6.705 | +1.280 to +1.480 | regulator | groove of the block | spring grip on the Incabloc block |
| regulator_index | -6.665 to +1.381 | -14.001 to -7.731 | +1.500 to +2.169 | regulator | groove of the block | spring grip on the Incabloc block |
| regulator_key | -8.029 to -7.429 | -7.912 to -7.312 | +1.160 to +1.580 | regulator | slot of the arm | spring fit in the regulator arm |
| regulator_pin_1 | -7.719 to -7.579 | -7.740 to -7.600 | +0.270 to +1.160 | regulator | the key | one piece with the key |
| regulator_pin_2 | -7.878 to -7.738 | -7.625 to -7.484 | +0.270 to +1.160 | regulator | the key | one piece with the key |

## shock

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| jewel_balance_hole_lower | -4.740 to -3.840 | -10.560 to -9.660 | -1.800 to -1.630 | fixed | setting | pressed in the setting |
| jewel_balance_cap_lower | -4.930 to -3.650 | -10.750 to -9.470 | -2.040 to -1.804 | fixed | setting | lyre spring |
| shock_setting_lower | -5.190 to -3.390 | -11.010 to -9.210 | -2.030 to -1.630 | fixed | cone in the block | lyre spring |
| shock_block_lower | -5.540 to -3.040 | -11.360 to -8.860 | -2.250 to -1.400 | fixed | plate bore | pressed in the plate |
| incabloc_spring_lower | -5.141 to -3.441 | -11.210 to -9.276 | -2.115 to -2.045 | fixed | slots of the block | hinged in the block |
| jewel_balance_hole_upper | -4.740 to -3.840 | -10.560 to -9.660 | +1.630 to +1.800 | fixed | setting | pressed in the setting |
| jewel_balance_cap_upper | -4.930 to -3.650 | -10.750 to -9.470 | +1.804 to +2.040 | fixed | setting | lyre spring |
| shock_setting_upper | -5.190 to -3.390 | -11.010 to -9.210 | +1.630 to +2.030 | fixed | cone in the block | lyre spring |
| shock_block_upper | -6.615 to -1.965 | -12.435 to -7.785 | +0.665 to +2.250 | fixed | cock bore | pressed in the cock |
| incabloc_spring_upper | -5.140 to -3.440 | -10.945 to -9.010 | +2.045 to +2.115 | fixed | slots of the block | hinged in the block |

## keyless

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| winding_stem | +8.583 to +22.650 | -0.700 to +0.700 | -1.100 to +0.300 | stem | bore in plate and bridge | setting lever in its groove |
| crown | +20.350 to +24.030 | -3.245 to +3.245 | -3.645 to +2.845 | stem | stem thread | screwed on the stem |
| winding_pinion | +14.750 to +15.989 | -1.700 to +1.688 | -2.071 to +1.306 | winding_pinion | round part of the stem | between plate and bridge |
| sliding_pinion | +12.292 to +15.001 | -1.190 to +1.190 | -1.590 to +0.790 | sliding_pinion | square of the stem | yoke in its groove |
| setting_lever | +13.309 to +17.836 | -0.395 to +5.820 | -2.193 to -0.840 | setting_lever | screw stud | setting lever screw |
| yoke | +11.939 to +14.839 | -9.806 to +3.093 | -1.772 to -1.222 | yoke | its post | under the jumper plate |
| yoke_spring | +8.285 to +12.425 | -10.243 to -2.106 | -1.746 to -1.246 | fixed | sink wall | its own tension in the sink |
| setting_lever_jumper | +2.841 to +15.754 | -10.549 to +6.303 | -2.175 to -1.795 | fixed | two posts | one screw |
| setting_wheel_1 | +8.053 to +11.911 | -1.929 to +1.929 | -1.764 to -1.264 | setting_wheel_1 | its post | under the jumper plate |
| setting_wheel_2 | +5.714 to +9.600 | -4.433 to -0.547 | -1.764 to -1.264 | setting_wheel_2 | its post | under the jumper plate |

## motion

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| cannon_pinion | -1.429 to +1.429 | -1.429 to +1.429 | -4.050 to -1.400 | motion_cannon | centre arbor | friction on the centre arbor |
| minute_wheel | -1.590 to +6.538 | -8.529 to -0.401 | -2.210 to -1.360 | motion_minute | its post | under the jumper plate |
| hour_wheel | -4.318 to +4.318 | -4.318 to +4.318 | -3.550 to -1.900 | motion_hour | cannon pinion pipe | dial washer and dial |

## jewels

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| jewel_centre_lower | -1.000 to +1.000 | -1.000 to +1.000 | -1.150 to -0.700 | fixed | reamed bore | friction, 10 um press |
| jewel_centre_upper | -1.100 to +1.100 | -1.100 to +1.100 | +1.300 to +1.750 | fixed | reamed bore | friction, 10 um press |
| jewel_third_lower | -6.887 to -5.687 | +1.774 to +2.974 | -1.950 to -1.650 | fixed | reamed bore | friction, 10 um press |
| jewel_third_upper | -7.287 to -5.287 | +1.374 to +3.374 | +1.350 to +1.710 | fixed | reamed bore | friction, 10 um press |
| jewel_fourth_lower | -10.849 to -9.649 | -0.600 to +0.600 | -1.950 to -1.650 | fixed | reamed bore | friction, 10 um press |
| jewel_fourth_upper | -11.249 to -9.249 | -1.000 to +1.000 | +1.350 to +1.710 | fixed | reamed bore | friction, 10 um press |
| jewel_escape_lower | -11.179 to -10.179 | -4.898 to -3.898 | -1.900 to -1.650 | fixed | reamed bore | friction, 10 um press |
| jewel_escape_upper | -11.579 to -9.779 | -5.298 to -3.498 | +1.350 to +1.710 | fixed | reamed bore | friction, 10 um press |
| jewel_pallet_lower | -8.480 to -7.480 | -7.311 to -6.311 | -1.960 to -1.710 | fixed | reamed bore | friction, 10 um press |
| jewel_pallet_upper | -8.480 to -7.480 | -7.311 to -6.311 | -0.480 to -0.230 | fixed | reamed bore | friction, 10 um press |

## fixings

| part | x | y | z | turns with | sits on | held by |
|---|---|---|---|---|---|---|
| screw_barrel_bridge_1 | +13.547 to +15.447 | +5.899 to +7.799 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_barrel_bridge_2 | -8.751 to -6.851 | +10.750 to +12.650 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_barrel_bridge_3 | +10.546 to +12.446 | -8.947 to -7.047 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_train_bridge_1 | -13.798 to -11.898 | +7.269 to +9.169 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_train_bridge_2 | -15.468 to -13.568 | -8.149 to -6.249 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_balance_cock | +2.522 to +4.421 | -16.296 to -14.396 | -1.040 to +1.930 | fixed | its hole | thread S 1.10 |
| screw_pallet_bridge_1 | -2.731 to -1.131 | -7.677 to -6.077 | -1.606 to -0.226 | fixed | its hole | thread S 1.10 |
| screw_pallet_bridge_2 | -8.049 to -6.449 | -13.617 to -12.018 | -1.606 to -0.226 | fixed | its hole | thread S 1.10 |
| screw_crown_wheel | +9.550 to +12.750 | -1.600 to +1.600 | +0.872 to +2.072 | fixed | its hole | thread S 1.10 left |
| screw_ratchet_wheel | +2.893 to +6.093 | +6.769 to +9.969 | +0.322 to +2.112 | winding | its hole | thread S 1.00 |
| screw_click | -3.912 to -1.712 | +11.208 to +13.408 | +0.622 to +2.142 | fixed | its hole | thread 0.65 as drawn |
| screw_setting_lever | +16.198 to +17.797 | +1.401 to +3.001 | -2.082 to +1.797 | fixed | its hole | thread S 1.00 |
| screw_jumper | +7.623 to +9.203 | -6.399 to -4.799 | -2.206 to -0.207 | fixed | its hole | thread S 1.00 |
| screw_dial_1 | +9.824 to +11.024 | -11.884 to -10.684 | -1.430 to -0.250 | fixed | its hole | thread S 0.60 |
| screw_dial_2 | -11.403 to -10.203 | +10.569 to +11.769 | -1.430 to -0.250 | fixed | its hole | thread S 0.60 |
| pin_pallet_bridge_1 | -8.779 to -7.779 | -11.246 to -10.246 | -1.750 to -0.236 | fixed | plate bore | pressed in the plate |
| pin_pallet_bridge_2 | -4.608 to -3.608 | -6.582 to -5.582 | -1.750 to -0.236 | fixed | plate bore | pressed in the plate |
| pin_barrel_bridge_1 | -7.499 to -6.499 | +14.498 to +15.498 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
| pin_barrel_bridge_2 | +14.498 to +15.498 | -7.499 to -6.499 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
| pin_train_bridge_1 | -14.098 to -13.098 | -10.999 to -9.999 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
| pin_train_bridge_2 | -11.998 to -10.998 | +5.499 to +6.499 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
| pin_balance_cock_1 | +0.200 to +1.200 | -17.298 to -16.298 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
| pin_balance_cock_2 | +7.819 to +8.819 | -14.499 to -13.499 | -1.100 to +0.900 | fixed | bore of the bridge, slides in the plate | pressed in the bridge |
