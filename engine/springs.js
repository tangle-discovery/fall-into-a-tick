// Springs one can fit to this watch, by name: makeHairspring(params, SPRINGS.silent_stud.options). Each is cut to the beat of the same balance.
// The balance and everything else stay as they are. What each does in the running watch: edge.md, run E.
export const SPRINGS = {
  eta: { name: 'as ETA draws it', options: {} },
  whole_coils: { name: 'whole coils at the pins', options: { pinningShift_deg: -48.5, recut: true } },   // the regleurs' rule, analysis/hairspring_regleur.md
  // edge.md, run D: a lifted outer curve of two arcs, 455 deg, that stops the stud from pulling with the spring's weight. No index pins; the stud stands where the curve ends, 0.60 of the coils' radius from the staff.
  // k in 1/R, l in R. Its height over the flat coils is not in the model (the curve is solved as its plan view); lift_mm is what a drawing should give it: one wire and 0.10 mm of air, assumed
  silent_stud: { name: 'silent stud', options: { terminalCurve: { type: 'arcs', k: [1.07392, 1.50595], l: [3.35774, 2.87474] }, freeSprung: true }, lift_mm: 0.30 },
};
