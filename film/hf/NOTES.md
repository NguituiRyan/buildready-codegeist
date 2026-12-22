# film/hf: how it is made
- Edit `src/<id>.html` (style, markup, script), `src/kit.css`, `src/kit.js`, `src/film.json` (clock), then `node film/hf/build.mjs`. `compositions/` and `index.html` are output.
- `python film/hf/prep.py [fonts|plates|finish|shots]` makes the pictures (uses `assets/shots4x/` when it is there). Fonts need the ttf files again.
- Scene scripts use film time: `T(23.5)` = second 23.5 of the film. `V(cx,cy,zoom,ax,ay)` puts a screenshot point on a frame point.
- Helpers: cam (camera), smear (shutter blur), light (soft hole), trace + via (PCB callout), print/chip (silkscreen), cursor.
- No GitHub runs until the director says so. Check with `npx hyperframes lint` and a few snapshots.
- Board plate behind the sheets: every scene reads **`assets/plates/board.jpg`** (one file, 2112x1188 or any 16:9; drawn 5% oversize). Overwrite it with the rendered one.
- 3D files expected in `assets/3d/src/`, 1440x810, 30 fps, silent; then `python film/hf/clips.py finals` puts them on the film clock, repeats the held poses, scales to 1080p and writes `assets/3d/<shot>.mp4` (the scenes read only those). `clips.py placeholders` makes rough ones from the previews in dl/.

| shot | exact files in assets/3d/src/ | moves in the film at |
| --- | --- | --- |
| open | open-1-95.mp4, open-96.png (glow off), open-120.png (glow on) | 0.00 to 3.17, glow 3.17 to 3.40 |
| reveal | reveal-1-58.mp4, reveal-85-138.mp4 | 5.00 to 6.93, 7.80 to 9.60 |
| gauge | gauge-3-36.mp4 | 29.37 to 30.50 |
| risks | risks-1-27.mp4, risks-27-53.mp4, risks-1.png, risks-27.png, risks-53.png, risks-track.json | 38.80 to 39.67, 45.80 to 46.67 |
| two | two-1.png, two-track.json | still |
| stack | stack-19-31.mp4, stack-75-86.mp4, stack-150-161.mp4, stack-200-211.mp4, stack-265-276.mp4, stack-315-354.mp4, stack-track.json | end at 95.03, 96.33, 99.20, 100.33, 102.47; lid 104.10 to 105.40 |
| end | end-1-70.mp4, end-70.png | 106.40 to 108.73 (part 107.47, LED 108.07) |

- Track json: `{"<render frame>": {"<label>": [x at 1920, y at 1080, depth]}}`. Keys read: risks 1 SHT21, 27 BME280, 53 ANT1; two 1 NODE and GATEWAY; stack 276 "layer 1" to "layer 5". Missing keys fall back to positions measured on the previews.
## The seven notes of 13:12
1 count on the clean board, 2 crisp trace frame and 33% dim only while pointing, 3 vignette under the sheets and half the grain, 4 whole lines in held frames, 5 slow push on holds, weight on entries, three kinds of cut, 6 one plate file, 7 names above.
## 17:10
Overlays S1 to S7 sit on the final poses (risks, two, end from dl/board; stack, gauge, reveal from dl/w3). After any new `assets/3d/*-track.json` or plate, run `node film/hf/build.mjs` (the tracks are written into the scenes) and commit compositions/. U2 and U8 show the plate mirrored, so its bright spot is never behind their type. `thumbnail.html` is a plain 1280x720 page (no composition id): screenshot it with Chrome.
Not seen in Chrome yet: everything since 13:12. Checked with a sketch made from the timelines (no shadows, gradients, blur).
