// Finishes, film colours and ruby colours from the page's own modules, for Blender: node render/tables.mjs > build/finishes.json
import { build } from '../page/node_modules/esbuild/lib/main.js';
const root = new URL('..', import.meta.url).pathname, r = await build({ stdin: { contents: "export * from './materials.js'; export * from './ruby.js';", resolveDir: root + 'page/src' }, bundle: true, write: false, format: 'esm', nodePaths: [root + 'page/node_modules'] });
const m = await import('data:text/javascript;base64,' + Buffer.from(r.outputFiles[0].text).toString('base64')), ids = JSON.parse(await new Response(process.stdin).text() || '[]');
console.log(JSON.stringify({ finishes: m.FINISHES, parts: Object.fromEntries(ids.map(i => [i, m.finishFor(i)])), film: Array.from({ length: 33 }, (_, i) => m.filmReflect(i * 4, .9).map(v => Math.max(v, 0))), ruby: [.05, .1, .2, .3, .5, 1].map(d => [d, m.rubyColour(d)]) }));
