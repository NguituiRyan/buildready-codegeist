# BuildReady film: the spec (director: film-studio session)

GOAL: a Codegeist judge thinks "I want this on my next hardware build" and remembers the one glowing empty hole on the board.
OUTPUT: 1920x1080, 30 fps, 114.4 s = 3432 frames, one file. Repo `NguituiRyan/buildready-codegeist`, branch `film`, clone `film-studio/buildready-film`.
STORY: a real board is being built. One part is missing. BuildReady, inside Jira, already knew: which part, why, and by when it had to be ordered. The part arrives, the board lights up.

## LOOK: the film is made of a circuit board
- **World (Blender, Cycles):** a hardware bench in the evening. Warm key from upper left (3200 K feel, large soft window), cool rim from behind right, bench in dark oiled wood with a green-grey cutting mat, background out of focus with two warm practical lamps. Never an empty black void: there is always a bench, a surface, a background.
- **Board:** solder mask deep green `#0C3B2C` (satin, roughness 0.35, slight coat), traces one shade lighter under the mask, ENIG gold pads `#E0AE4F` (metallic, roughness 0.25), silkscreen warm white `#F2EFE4`. Parts are matte black epoxy with laser-etched light-grey marks, tin solder fillets, the ESP32 module has a brushed metal can.
- **Fault:** the empty site and every fault mark is `#FF3B2A`. Nothing else in the film is that red except Jira's own badges.
- **Ready:** `#3DDC84`, only for a passing build and the status LED.
- **Ink on screen:** silkscreen white `#F2EFE4`; gold `#E0AE4F` for callout lines and one highlighted word a shot.
- **Type:** Saira Semi Condensed 600/700 (display, 90 to 170 px, tracking -1%), Saira 500 for reading text (32 px or more), B612 Mono for part numbers and dates. Files in `film/hf/assets/fonts/` with `@font-face`. No Inter outside Jira's own screens.
- **Callouts are PCB traces:** a 4 px gold line that runs in 45-degree bends from a via ring (gold ring, dark centre) on the thing it names to a label. It draws on in 9 to 12 frames, `power3.inOut`; the label prints like silkscreen (mask reveal, no fade and slide-up).
- **Product screens stay flat and true.** Jira and Rovo are Ryan's real screenshots, never redrawn, never tilted by us in 2D. In 3D they sit on the laptop's screen.
- UI ground in 2D shots: a very soft, defocused plate of the board surface or bench (`film/hf/assets/plates/`), the Jira sheet on top with a real shadow (0 40px 120px rgba(4,16,12,.55)), corner radius 14 px.
- Finish in HyperFrames: fine film grain (about 4%), 6% vignette, no bloom beyond the fault glow, one grade over everything.

BANNED: dark navy void, purple or blue gradients, glass cards, floating particles, HUD brackets, neon grids, lens flares, click rings, pills with emoji, everything fading and sliding up, titles that drift after landing, three cards in a row, invented screens or numbers.

## Facts (nothing else may be claimed)
25 units, due 16 Feb 2027 = build date; 14 parts checked, 1 DNP line skipped; Blocked, 53/100; 5 critical, 2 high, 2 medium, 5 clear; longest lead 26 weeks; first order-by 2026-08-11; est. parts cost $759.10; 9 sub-tasks BUILD-3 to BUILD-11; re-run: "0 part sub-tasks created. Nothing new to create. 9 part(s) already tracked."; BUILD-2 LoRa gateway rev A, 10 units, Ready 100; 13 rules; 68 tests; scopes read:jira-work, write:jira-work, storage:app; egress none; Rovo agent with 4 actions and a skill.
SHT21: obsolete. BME280: 26 weeks, 0 in stock, need 27, order by 2026-08-11. 868 MHz spring antenna: no supplier listed.
On screen during line 03: "Sample BOM. Lead times and stock are illustrative."
Credits: **Ryan Nguitui and Gitahi Githinji**. Never an email address or phone number.

## Clock (seconds; the voice is the clock). Voice files: `film/audio/voice/<id>.wav`, text in `film/audio/lines.json`

| Shot | Kind | From - to | Voice (starts) | What happens |
| --- | --- | --- | --- | --- |
| S1 open | 3D 150 f | 0.0 - 5.0 | 01 @0.70 (3.6) | Macro on the board. Parts are already raining onto gold pads in frame 1, each settling with a tiny bounce. By 3.2 s all have landed but one. The camera arrives on the empty BME280 site; at "stall" (3.1 s) its pads and hole glow fault red. |
| S2 reveal | 3D 144 f | 5.0 - 9.8 | 02 @5.10 (4.24) | From the glowing hole the camera pulls up and back: the board lies on the bench in front of an open laptop showing BUILD-1 in Jira. It then pushes into the screen until the screenshot fills the frame exactly (frame 138 on). Title "BuildReady" prints 5.4 - 8.3. |
| U1 issue | UI | 9.8 - 22.4 | 03 @9.90 (12.06) | f01 full frame = last frame of S2. Push to the title "pilot build of 25 units" (10.4), Due date 16 Feb 2027 (15.2 "due date"), the CSV attachment (17.8 "BOM is the CSV"), illustrative note (20.2). |
| U2 check | UI | 22.4 - 29.3 | 04 @22.50 (6.5) | f02 app menu opens, cursor picks BuildReady; the panel: 25 units, date, click Re-check BOM (25.6). "13 rules" beat: rules as silkscreen lines ticking past the BOM (26.3 - 29.2). |
| S3 gauge | 3D 138 f | 29.3 - 33.9 | 05 @29.60 (3.53) | A real analogue panel meter, face "READINESS" 0 to 100. The needle swings up, overshoots, settles on 53; the lamp under it turns red with "BLOCKED". HF adds "5 critical parts". |
| U3 risks | UI | 33.9 - 36.3 | 06a @34.00 (2.03) | The real Risks table (f10, f11, f12 stitched) scrolls once, fast, and lands on the reason and Order by columns. |
| S4 risks | 3D 381 f | 36.3 - 49.0 | 06b @36.50 (2.33), 06c @39.20 (6.67), 06d @46.20 (2.26) | One continuous macro move over the board: SHT21 (36.3-39.0), the empty BME280 hole (39.0-45.9), the antenna pad (45.9-49.0). Trace callouts track each site; the real Jira row for that part sits beside it. |
| U4 plan | UI | 49.0 - 57.1 | 07 @49.20 (7.65) | f13 next steps; each step is lit as it is spoken. |
| U5 subtasks | UI | 57.1 - 65.4 | 08a @57.30 (7.86) | Click Track risky parts (f13 to f20 "Creating..."), then f21: nine rows land one by one; push into BUILD-4 (f22, f23): order-by date, done when. |
| U6 no dup | UI | 65.4 - 68.2 | 08b @65.50 (2.35) | f24 green banner. |
| U7 comment | UI | 68.2 - 72.5 | 09 @68.40 (3.81) | f25 posted, f26 comment. |
| U8 rovo | UI | 72.5 - 85.0 | 10a @72.70 (5.96), 10b @79.10 (5.55) | f50 answer beside the panel verdict: a trace joins the two "53/100" (same engine). f52 "Shall I proceed?" holds. |
| S5 two | 3D 96 f | 85.0 - 88.2 | 11 @85.30 (7.53) | Two boards side by side on the bench: the sensor node with its red hole, the LoRa gateway complete with a green LED. |
| U9 project | UI | 88.2 - 93.1 | (11) | f40 project page: Blocked 53, Ready 100, first order-by 2026-08-11. |
| S6 stack | 3D 399 f | 93.1 - 106.4 | 12a @93.40 (10.42), 12b @104.20 (1.61) | The board lifts apart into five layers, one per spoken item: UI Kit panels, Jira REST API, Forge storage, Rovo agent (4 actions), tested engine. Tracked labels. On "No data leaves Atlassian" the layers close and the enclosure lid shuts over the board. |
| S7 end | 3D 150 f + hold | 106.4 - 114.4 | 13 @106.90 (3.54) | The missing BME280 comes down into the hole, the red goes out, the status LED turns green; the camera drifts back to leave the left half calm for the end card. From 111.4 the last frame holds under the card. |

## 3D contract
- 1 Blender unit = 1 cm. Board 9.0 x 6.0 x 0.16, centre at the origin, its **top face at z = 1.0**, on four brass standoffs; mat top at z = 0.36 or so, bench below. x right, y away from the camera.
- `film/blender/board.py` exports `SITES` (name to x, y, z), `build_board(node=True)`, `build_gateway()`; part objects are named by designator (`U1`, `U3`, `ANT1`...). `film/blender/world.py` exports `build_world()` (bench, lights, background), `build_laptop(screen_png)`, `build_gauge()`, `build_enclosure()`, `build_phone(screen_png)`.
- Every shot is its own script `film/blender/shot_<name>.py`, frame 1 = the shot's first frame, 30 fps, deterministic. It sets `scene.camera`, DOF, motion blur, and `scene["track"]` (json) for callout points.
- Sites (cm, board frame): U1 ESP32 module (-2.6, 1.2); U2 SX1262 (1.2, 1.7); U3 BME280 (3.2, 0.3); U7 SHT21 (1.3, -0.4); U4 AMS1117 (-3.3, -1.9); U5 TP4056 (-1.6, -1.9); U6 MAX17048 (-0.4, -1.0); J1 USB-C (-2.5, -2.75) on the front edge; U8 sensor header (2.9, -2.4); Y1 crystal (0.2, 0.5); ANT1 (3.8, 2.4); TP1 unfitted header holes (0.9, -2.5); LED1 (4.0, -1.2); R1-R8 and C1-C10 around U1, U2 and U6.
- Cost: the runner has 4 processors. 32 samples at 1080p took 49 s for a trivial scene, so: 1440x810 final (scaled up in HF), 32 to 48 samples with OIDN, no volumetrics, few glossy bounces (max_bounces 5), small textures, keep geometry under about 1.5 M triangles.
