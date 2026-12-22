# film/hf: how it is made
- Edit `src/<id>.html` (style, markup, script), `src/kit.css`, `src/kit.js`, `src/film.json` (clock), then `node film/hf/build.mjs`. `compositions/` and `index.html` are output.
- `python film/hf/prep.py [fonts|plates|finish|shots]` makes the pictures (uses `assets/shots4x/` when it is there). Fonts need the ttf files again.
- Scene scripts use film time: `T(23.5)` = second 23.5 of the film. `V(cx,cy,zoom,ax,ay)` puts a screenshot point on a frame point.
- Helpers: cam (camera), smear (shutter blur), light (soft hole), trace + via (PCB callout), print/chip (silkscreen), cursor.
- No GitHub runs until the director says so. Check with `npx hyperframes lint` and a few snapshots.
## Done
- kit, plates, stitched panels, U1 U2 U3
## Next
- U4 to U9, 3D overlays (S1 to S7), thumbnail.html, second pass
