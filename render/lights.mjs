// The page's studio as plain numbers for Blender: node render/lights.mjs > build/studio.json (three comes from page/node_modules)
import { build } from '../page/node_modules/esbuild/lib/main.js';
const root = new URL('..', import.meta.url).pathname, r = await build({ entryPoints: [root + 'page/src/studio.js'], bundle: true, write: false, format: 'esm', nodePaths: [root + 'page/node_modules'] });
const m = await import('data:text/javascript;base64,' + Buffer.from(r.outputFiles[0].text).toString('base64')); console.log(JSON.stringify({ reach: m.LIGHTS.reach, ...m.describeLights() }, null, 1));
