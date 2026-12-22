# World kit notes (set and product artist)
- `kit.py` modelling, shading, camera, colour. 1 unit = 1 cm; `camera(fstop=8)` is a real f-stop. `world.py`: `build_world()`, `build_laptop(png)`, `set_screen(root, bright, reflect, frame)`, `fill_pose(root)`, `build_gauge()`, `set_needle`, `set_lamp`, `build_enclosure()`. No phone yet.
- Colour: Standard view transform + soft shoulder (`photo_look`); the display shader applies the exact inverse for the camera, so a screenshot keeps its sRGB values (white 255 at bright=1; 0.80 in the wide).
- reveal: render [1,58] and [85,138] = 112. Hold 58 for 59-84, 138 for 139-144. Track: U3.
- gauge: static camera, render [3,36] = 34. Hold 3 for 1-3, 36 to 138. Track: needle tip, lamp.
- stack: static camera, render [19,31] [75,86] [150,161] [200,211] [265,276] [315,354] = 101. Each range ends on a held pose; hold 19 for 1-18. Track: layer 1..5 (right edges), lid. U3 stays empty and red (it is fitted in shot_end).
- plates: `plates.py`, still 1 (board macro); still 2 (bench) is optional.
- Looked at so far (24 samples, 50%): reveal and gauge at an earlier camera/colour pass. NOT rendered yet: stack, plates, and the edits after 12:38 (calmer drawers, no red props, deeper lamp red, static gauge camera). Poses were checked by projection only.
- `preview.py`: tiny local look, only with 1.6 GB free and no other Blender. No GitHub run without the director's word. Next: preview stack 276, 354, gauge 36, plate 1; fix; then finals.
