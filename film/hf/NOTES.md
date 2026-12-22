# film/hf: how it is made
- Edit `src/<id>.html` (style, markup, script), `src/kit.css`, `src/kit.js`, `src/film.json` (clock), then `node film/hf/build.mjs`. `compositions/` and `index.html` are output.
- `python film/hf/prep.py [fonts|plates|finish|shots]` makes the pictures (uses `assets/shots4x/` when it is there). Fonts need the ttf files again.
- Scene scripts use film time: `T(23.5)` = second 23.5 of the film. `V(cx,cy,zoom,ax,ay)` puts a screenshot point on a frame point.
- Helpers: cam (camera), smear (shutter blur), light (soft hole), trace + via (PCB callout), print/chip (silkscreen), cursor.
- No GitHub runs until the director says so. Check with `npx hyperframes lint` and a few snapshots.
- 3D clips: put rendered frames (00001.png ... named by render frame) in one folder, then `python film/hf/clips.py <shot> <folder>`; it places the moving ranges on the film clock, repeats the held poses and writes `assets/3d/<shot>.mp4` at 1080p. `clips.py placeholders` makes rough ones from the previews in dl/.
- Track json: `{"<render frame>": {"<label>": [x, y, depth]}}` next to the frames. Used keys: risks 1 SHT21, 27 BME280, 53 ANT1; two 1 NODE, GATEWAY; stack 276 "layer 1".."layer 5".
| shot | render frames | starts in the film at |
| --- | --- | --- |
| open | 1-95, stills 96 (glow off), 120 (glow on) | 0.00; glow 3.17 |
| reveal | 1-58, 85-138 | 5.00; 7.80 |
| gauge | 3-36 | 29.37 |
| risks | 1-27, 27-53 | 38.80; 45.80 (holds 1, 27, 53) |
| two | 1 | 85.00 |
| stack | 19-31, 75-86, 150-161, 200-211, 265-276, 315-354 | 94.63, 95.97, 98.80, 99.93, 102.07, 104.10 |
| end | 1-70 | 106.40, holds 70 |
## Done
- U1 to U9, S1 to S7 overlays on placeholder clips, thumbnail.html, cues.json (`python film/audio/cues.py`)
## Next
- final frames through clips.py, then check callout ends on the real tracks (S4, S5, S6); second pass on the weakest scenes
