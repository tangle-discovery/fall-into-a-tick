# Pictures from Blender Cycles

**Run.** Needs `build/movement.glb`, `build/geometry.json`, `build/params.json` (from `python make.py`) and `npm install` in `page/`. Then, from the repository root:

    node render/poses.mjs > build/poses.json            # one tick on the entry stone and one landing, from the engine
    node render/lights.mjs > build/studio.json          # the lamps of page/src/studio.js as numbers
    python render/glb.py | awk 'NF>5{print $1}' | python -c "import sys,json;print(json.dumps(sys.stdin.read().split()))" | node render/tables.mjs > build/finishes.json
    blender -b --factory-startup -P render/landing.py -- out.png W=1600 H=900 n=36 ev=1.3        # the tooth coming down on the ruby
    blender -b --factory-startup -P render/open.py -- out.png W=1100 H=466 n=24                  # the first picture

On four busy cores the first takes hours at that size; W=480 H=270 n=24 is enough to judge light.

**What each file makes.** `scene.py`: the watch as Blender objects on their own axes, `pose()`, the lamps, and two places to stand: `stand()` on the impulse face, `lockground()` with `lie()` on the locking face. `finish.osl` with `finish.py`: every metal of `page/src/materials.js`, same numbers, blued steel from the page's film model; needs Cycles OSL on the CPU. `landing.py`: the tooth coming down on the ruby. `open.py`: the first picture; with `layers=1` the clean plate and the moving parts as loose pictures, not yet packed into the sheets that `page/src/plate/` wants. `stone.py`: the older view from the impulse face, with oil, dust and a fibre. `sky.py`: a fisheye of what stands over the stone, with part names and shares. `contact12.py`: twelve cameras in quick grey. Every setting is `key=value`.

**The cameras** are in `page/src/cameras.json`, for the page and for Blender alike. `stone` lies on the locking face of the entry stone and does not move any more. `open` is the first picture; page and Blender both draw it from 250 mm away with a longer lens. `bottom` is the older place on the impulse face, kept for `stone.py`.

**The moment.** `poses.json` holds `landing`, in thousandths of a second from the first touch, out of the engine: the drop starts at -0.81 with the tooth 0.12 mm up, it touches 0.06 mm from the corner at 0.23 m/s, bounces 0.008 mm for half a thousandth, and rests. All computed.

**What is staging, not watch.** The lamp stands in the hollow of the microphone stand and shines up through the two round openings that ETA drills in the main plate under the pallet stones. The openings are measured on ETA's drawing; the lamp is ours. A strip of light 2 mm long hangs over the escape wheel, out of the picture, so that the flat sides of the teeth have something to mirror. The bead of oil has an assumed size, and its edge an assumed 25 degrees. The flash when the tooth lands is sound made visible: no light comes from a real landing.

**Normals.** `movement.glb` carries the true direction of every face. Use them as they come (`normals()` in `glb.py`). An earlier loader joined corners and smoothed them again, and the bridges looked like melted silver.

**The page has its own ray tracer.** Below a tenth of a millimetre `page/src/fathom.js` draws the same place in one shader: the tooth, the stone and the oil as exact shapes, the wheels behind them simplified. It was matched by eye to `landing.py`, side by side.

**Known to be rough.** The spring in `breathe()` is a winding for the eye, not the solved curve: take `engine/hairspring.js` for that. The stem beyond the crown is uncut in the model: hide it. `open.py` is still darker than the page.

**The stand.** `node render/stand.mjs > build/stand.json`, then `from stand import add_stand; add_stand()` after `finish.dress(obs)`: the microphone stand that the page puts under the watch, so both share it.
