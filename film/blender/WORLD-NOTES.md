# World kit notes (set and product artist)
- `kit.py` modelling, shading, camera, colour. 1 unit = 1 cm; `camera(fstop=8)` is a real f-stop; `unseen("reel", ...)` drops what a shot cannot see. `world.py`: `build_world()`, `build_laptop(png)`, `set_screen(root, bright, reflect, frame)`, `fill_pose(root)`, `build_gauge()`, `set_needle`, `set_lamp`, `build_enclosure()`. No phone.
- Colour: Standard view transform + soft shoulder (`photo_look`); the display shader applies the exact inverse for the camera, so a screenshot keeps its sRGB values.
- reveal: render [1,58] and [85,138] = 112. Hold 58 for 59-84, 138 (the exact screenshot, `film/shots/f01-2560.png`) for 139-144. Frame 1 = END of shot_open. Track: U3.
- gauge: APPROVED and frozen (13:06 version). Render [3,36] = 34. Hold 3 before, 36 after. Track: needle tip, lamp.
- stack: static camera. Render [19,31] [75,86] [150,161] [200,211] [265,276] [315,354] = 101; each ends on a held pose; hold 19 for 1-18. Open stack x 0.08-0.50, y 0.07-0.79; right 45% free. Track: layer 1..5 (right edges), lid. U3 stays empty and red.
- plate: `plates.py` frame 1, final 1920x1080, 64 samples.
- Checked by projection or reading only, NOT seen as pictures: new stack framing and materials, new plate, closed box in the new framing, reveal 138 with the 2560 screenshot.
- No Blender on the laptop. No push and no GitHub run by this artist: the director starts them. `film/world.blender.json` holds the preview (5 jobs, 7 stills).
