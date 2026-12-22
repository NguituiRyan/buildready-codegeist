# Board artist notes
- `board_layout.py` data (footprints, placement, nets) -> `python film/blender/board_tex.py node gateway` (normal Python, 3 min) bakes `tex/*.png` (R copper, G silk, B mask opening).
- `board.py`: `SITES`, `build_board()` (root empty NODE), `build_gateway()` (root GATEWAY, parts GW.*), `set_fault(frame, 0..1)`, `set_led(frame, 0..1, prefix)`. Solder is separate: `<ref>.solder`. U3 is hidden until shot_end. "pad card" is a light only metal sees.
- `board_fx.py`: `drop()`, `frame_on()` (puts a point at a place in the frame), `path()`.
- Render only what moves (track points are in the clip's `*-track.json`):
  - open: frames 1-95, stills 96 (glow off) and 120 (glow on), same camera. Match cut: ends on U3 + (-1.5, -4.6, 3.0), lens 80, f/14; shot_reveal frame 1 must use the same f-stop and lights.
  - risks: stills 1 (SHT21), 27 (BME280 hole), 53 (antenna hole); travels 1-27 and 27-53. ANT1 is not fitted here only.
  - two: still 1.   end: frames 1-70, frame 70 is the hold (BME280 lands 32, red out by 42, LED green 50).
- First look (run 51022765234, dl/board1) is good; second pass changed glow, mask sheen, falls, framing. Next: check small previews, then ask for budget.
