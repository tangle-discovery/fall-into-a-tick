# How this repository fits together

One file holds the numbers, one package turns them into shapes, one engine moves them. Nothing else may type a dimension.

    movement.yaml ──> watch/ (python)  ──> build/params.json      numbers, plain values, same units as the yaml
                        │              ──> build/geometry.json    2D profiles and positions, mm
                        ├─> cad/       ──> STEP, STL, DXF, GLB
                        ├─> engine/    ──> the live model (plain JavaScript, no dependencies, runs in node and in the page)
                        ├─> analysis/  ──> the second code (python), hand calculations, sweeps
                        └─> page/src   ──> page/index.html, one file

`python make.py` rebuilds all of it. `python make.py --set beat.beats_per_hour=21600` makes another watch and runs its checks again.

## Frames and names

- Movement frame: origin at the centre of the main plate, on the plate's bridge side face. +z points out of the back of the watch, toward
  the balance cock and the eye of a watchmaker at the bench. Dial side is -z. Seen from +z, angles run anticlockwise.
- Seen from +z the crown is at +x (the stem lies along +x). 3 o'clock is +x, so 12 o'clock is at -y when seen from the bridge side
  (the dial is mirrored from here: small seconds at 9 o'clock is at -x).
- Gravity in the movement frame: dial up (CH) = -z*g because the dial faces the sky and the bridges the ground gives +z*g. Read that twice:
  dial up means -z points up, so gravity is (0,0,+g). Dial down (FH) = (0,0,-g). Crown up (3H) = (-g,0,0). Crown down (9H) = (+g,0,0).
  12H (12 o'clock up) = (0,+g,0). 6H (6 o'clock up) = (0,-g,0).
- Escapement frame (2D, mm): origin at the pallet arbor. The escape wheel centre is at (0,-C_ep). The balance staff is at (0,+C_pb).
  The real watch may bend the line of centres; watch/layout.py places and turns this frame in the movement.
- Rotors: `theta` balance (0 = spring at rest), `phi` lever (0 = on the line of centres), `psi` escape wheel. rad, anticlockwise positive from +z.
- Part ids are snake_case and the same everywhere: parts.csv, CAD file names, GLB node names, engine readouts, page labels.
  Example: main_plate, barrel_bridge, balance_wheel, balance_staff, roller_table, impulse_jewel, pallet_fork, pallet_stone_entry,
  pallet_stone_exit, escape_wheel, escape_pinion, hairspring, balance_cock, incabloc_spring_upper, screw_barrel_bridge_1.

## House rules worth keeping

- Every number is published, measured, computed or assumed, and says which. A guess that says "assumed" is fine. A guess that says nothing is a fault.
- A part that moves out of its place breaks its neighbours: `python crew/assemble.py` cuts every pair against each other and says where.
- When you change a dimension, change it in `movement.yaml` and nowhere else.
