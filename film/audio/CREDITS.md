# Audio credits

## Music bed
| | |
|---|---|
| Track | "Waiting TTTT", track 5 of *MINIMAL AMBIENT BOUNCE* |
| Author | Loyalty Freak Music |
| Licence | CC0 1.0 (public domain dedication), http://creativecommons.org/publicdomain/zero/1.0/ |
| Source page | https://archive.org/details/MINIMALAMBIENTBOUNCE |
| File | `music/waiting-tttt.mp3` (unchanged download) |
| Changes in the mix | used from 23.38 s of the track, evened out in level, high-pass, ducked under the narration with a 1-4 kHz dip, near silence at the 3.1 s hook, up in the gaps between lines, +3 dB at the end, stopped on a downbeat at 112.15 s |

Used by BuildReady (no other film should use this track).

Runner-up, not used and not in the repo: "Once more with you", same album, same licence.

The warm chord under the end card, the final ringing chord and the electric hum on the fault are synthesized by `mix.py` (no third-party material); the needle sweep also has a synthesized rising tone.

**Line for the YouTube description** (CC0 asks for none; this is a courtesy):
`Music: "Waiting TTTT" by Loyalty Freak Music (CC0 1.0), https://archive.org/details/MINIMALAMBIENTBOUNCE`

## Narration
`voice/*.wav`: synthesized locally with Kokoro-82M (Apache 2.0), voice `af_heart`. In the mix: 80 Hz high-pass, light compression, +2 dB at 3.6 kHz.

## Sound effects
Pixabay sound effects (https://pixabay.com/sound-effects/) under the Pixabay Content License (https://pixabay.com/service/license-summary/), from the local media-use set; authors are not recorded in that set. The raw files are **not** in this repo; `mix.py` reads them from the local folder, and they appear only inside the finished mix.

| File | Used for | Changes |
|---|---|---|
| `click.mp3`, `click-soft.mp3`, `key-press.mp3` | parts landing, UI clicks, printing and lit rows, gauge ticks, relay, layer and lid clicks, LED | trimmed, re-pitched, filtered, short reverb |
| `impact-bass-1.mp3` | fault glow, soft hits, lid thud | pitched down, low-passed, shortened (also in the relay clack and the final hit) |
| `whoosh-short.mp3` | layers separating | re-pitched, filtered |
| `whoosh-cinematic.mp3` | camera air, screen moves, needle sweep | cut around its peak, filtered, windowed, pitched up for the sweep |

## Outputs
`mix.flac` / `mix.wav` (48 kHz stereo, 114.4 s), `subtitles.srt`. Rebuild: `py -3.12 film/audio/mix.py` (timings in `clock.json`, picture events from `cues.json`).
