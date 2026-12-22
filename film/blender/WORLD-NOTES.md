# World kit notes (set and product artist)
- `kit.py`: modelling, shading, camera and colour helpers. 1 unit = 1 cm. `camera(..., fstop=8)` takes a real f-stop.
- `world.py`: `build_world()` (bench, lights, colour look), `build_laptop(png)`, `set_screen`, `fill_pose`.
- Colour: Standard view transform + soft shoulder (`photo_look`); the display shader applies the exact inverse, so screenshots keep their sRGB values.
- Done: bench, lights, laptop, shot_reveal first pass. Next: look at stills, gauge, plates, stack + enclosure, phone.
