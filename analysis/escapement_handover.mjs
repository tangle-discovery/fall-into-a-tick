// node analysis/escapement_handover.mjs geometry.json : the knocks of two beats, as JSON. Helper of escapement_handover.py.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
const P = JSON.parse(fs.readFileSync(new URL('../build/params.json', import.meta.url))), G = JSON.parse(fs.readFileSync(process.argv[2]));
const s = createEngine(P, G, { amplitude: 312, set: { trainRipple: false } }); s.settle({ seconds: 2 });
console.log(JSON.stringify({ amplitude_deg: s.readout().amplitude_deg, machine_deg: s.readout().machine.amplitude_deg, beats: s.noises() }));
