# Board artist notes
- `board_layout.py` data (footprints, placement, nets) -> `python film/blender/board_tex.py node gateway` (normal Python, 3 min) bakes `tex/*.png` (R copper, G silk, B mask opening).
- `board.py`: `SITES`, `build_board()` (root empty NODE), `build_gateway()` (root GATEWAY, parts GW.*), `set_fault(frame, 0..1)`, `set_led(frame, 0..1, prefix)`. Solder is separate: `<ref>.solder`. U3 is hidden until shot_end.
- `board_fx.py`: `drop()`, `frame_on()` (puts a point at a place in the frame), `path()`.
- Shots: open, risks, two, end written; first stills next, then refine look, then flip-books (step 5).
- In risks ANT1 is not fitted (red light in its hole); everywhere else it is.
- Match cut: open ends on U3 + (-1.5, -4.6, 3.0), lens 80, f/14: shot_reveal frame 1 should use the same f-stop.
