# Fall into a tick: the page

`index.html` is one file. It carries the watch, the engine, the type and the light, and asks the network for nothing.

    python ../crew/build.py                # the machine's 300 pieces, into build/crew/ (not committed)
    python tools/pack_crew.py              # packs them for the page, into build/page/
    npm install && node build.mjs          # in page/: writes index.html. OUT=/tmp/x.html writes elsewhere, STANDIN=1 uses a flat stand-in machine
    python plate.py                        # the first picture, a still of the page's own opening; then build again
    node tools/path_check.mjs -v           # walks the fall through the crew's pieces and measures the clearance
    node tools/frame_check.mjs             # what fills the frame on the way down
    python shoot.py OUT                    # repeatable stills, both screen sizes

## What a hand can do

One finger, told apart by what it does first (`src/touch.js`):

- **A short touch**: the part answers on the paper (`crew/voice/*.json`), the next touch brings its next sentence. A touch on the holder is a knock.
- **A drag**: the watch turns. Sideways it turns with its holder; up or down it is lifted out and rolls over to the dial. It settles into the six positions of the trade, and the engine gets the gravity of wherever it lies. On the crown a drag winds, and along the stem it pulls the crown out: then it sets the hands. The index, the spring, the pins and the stones answer to a drag once you are near them.
- **A longer press, then a drag**: the part comes out, and everything that must leave before it, in order. The watch is let down first, so it stands still. Let go and all goes home. Close up, the guard pin and the fork come out alone. If the mainspring was out, another one goes in: the one ETA printed in 2010, then a tired one, then the right one again.
- **A longer press that stays**: what a hand does by staying. On the big steel wheel over the mainspring, the push runs through the machine (`src/force.js`). On a bridge, the warmth of the hand. On the rim, a grain of weight. On the balance jewel, years on the oil; press again for fresh oil.
- **The blade** (`src/blade.js`) stands beside the watch. Drawn across, it cuts; the watch runs on, and you can turn it with the blade in it.
- **Two fingers, or the wheel**: nearer, and slower.

`src/moments.js` prints a sentence from `crew/voice/moments.json` only after the thing it is about has happened.

## The law

One number, depth, runs from 0 to 1. The eye goes from 250 mm (the near point, where you hold a thing to look at it) to 0.04 mm, evenly in the logarithm. Time runs at eye distance over 250 mm. That is the only rule for time, and it was not tuned: at 0.04 mm it gives 1/6250, and the hundredth of a second between the first noise of a tick and the last takes about a minute.

Between ticks nothing touches the entry stone for 190 ms, twenty minutes at that pace. There the page lets time run on and returns to the law before the next contact (`paceNow` in `src/fall.js`). The marks on the paper crowd together where it does.

The path keeps clear of every part, with no part cut or hidden.

## What is computed and what is not

- Wheel, lever, balance, stones and the noises come from `engine/engine.js`, running live. The hairspring's shape comes from `engine/hairspring.js`.
- After a touch, a second engine in a worker goes straight to the settled swing. The paper then prints what a **timing machine** would print. Its swing is worked out from the time between the noises and the lift angle it was told, 44 degrees. If those 44 end when the tooth lets go, the machine reads some 25 degrees below the true swing; if they end at the landing, it prints the truth. ETA does not say which. Slide the paper sideways to tell the machine another angle.
- The paper, the ear and the jolt under your feet use the same signal (`mic` in `src/sound.js`): each impact of the engine rings a few modes, as loud as the square root of its energy. See `sound.js` for which modes are computed and which are assumed.
- **Pitch has a floor.** Pitch falls with the pace of time only until the knocks reach the bottom of hearing. At the stone, true slowing would put them below 1 Hz. The page keeps them audible instead: `PITCH_FLOOR` in `src/fall.js`.
- The first beats on the paper are the same engine, run while the page was built.
- The hands start at your own time of day. They go with the watch, so they fall behind while you are down where a second is long.
- The first picture is a still of the page's own opening. The live watch takes its place when it is ready.
- The sentences on the paper are `src/lines.json`, each with its source. `src/lines.js` holds the moments. The record under the paper is `src/evidence.json`, misses included.

## Without a graphics card

The page draws in software: `tune` in `src/main.js` lowers the resolution until the motion holds. The last tenth of a millimetre is then shown from pictures the ray tracer made (`deep.py`).

## Addresses for stills

`#depth=1&land=-0.0003` stops the watch 0.3 ms before a tooth lands on the entry stone. `#depth=.5&t=0.004` stops it 4 ms after the jewel strikes. `&tilt=180&yaw=30` turns the watch, in degrees, `&set={"oilYears":30}` sets the engine, `&px=1` fixes the pixels, `&soft=1` forces the software path.

## The first picture, if another renderer makes it

`src/plate/plate.json`: for `portrait` and `landscape`, `plate` (file), `size` and `view` (pixels). The eye is `OPEN` in `src/fall.js`: turn and height in degrees, target and width in mm; it stands 250 mm away. A phone keeps the width, a wide screen the height.
